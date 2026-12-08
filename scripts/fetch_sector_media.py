"""Licensed stand-in photography for new fictional sector demos (4 scenes per sector).

Two steps so a person reviews and picks each scene:
  1. ``search``  : query Pexels per new sector (cached in .venv/sector-pexels.json),
                   excluding all existing sector and salon photo IDs, and write
                   numbered HTML contact sheets under artifacts/sector-demos-2/contact-sheets/.
  2. ``download``: fetch the photo IDs chosen in client-sites/sector-media.json into
                   client-sites/public/assets/sectors/<slug>-<i>-<w>.jpg (640 & 1280 wide)
                   and merge credits into client-sites/public/assets/sectors/credits.json
                   without touching existing sector credit records.

The Pexels key is read from .venv/pexels.env and never printed or logged.
"""

from __future__ import annotations

import concurrent.futures
import html
import json
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.venv/sector-pexels.json'
CHOICE = ROOT / 'client-sites/sector-media.json'
OUT = ROOT / 'client-sites/public/assets/sectors'
SALON_CHOICE = ROOT / 'client-sites/salon-media.json'
SHEETS = ROOT / 'artifacts/sector-demos-2/contact-sheets'
WIDTHS = (640, 1280)
SCENES_PER_SECTOR = 4

QUERIES: dict[str, list[str]] = {
    'kuafor-guzellik': [
        'hair salon warm light editorial interior',
        'hairdresser styling woman hair salon',
        'facial skincare treatment spa calm',
        'manicure nail care beauty studio',
    ],
    'veteriner': [
        'veterinarian examining dog warm clinic',
        'vet checking cat gentle clinic',
        'veterinary clinic dog owner care',
        'dog grooming brush care calm',
    ],
    'klinik': [
        'modern medical clinic calm reception interior',
        'doctor consultation listening patient office',
        'physiotherapy rehabilitation calm studio',
        'bright clean medical examination room',
    ],
}


def _key() -> str:
    text = (ROOT / '.venv/pexels.env').read_text(encoding='utf-8-sig')
    return next(
        line.partition('=')[2].strip().strip('"\'')
        for line in text.splitlines()
        if line.startswith('PEXELS_API_KEY=')
    )


def _existing_ids() -> set[int]:
    used: set[int] = set()
    credits_path = OUT / 'credits.json'
    if credits_path.exists():
        for row in json.loads(credits_path.read_text(encoding='utf-8')):
            if row.get('sector') not in QUERIES:
                used.add(int(row['id']))
    if SALON_CHOICE.exists():
        for ids in json.loads(SALON_CHOICE.read_text(encoding='utf-8'))['salons'].values():
            used.update(int(i) for i in ids)
    return used


def _search(key: str, query: str) -> list[dict]:
    import httpx

    url = 'https://api.pexels.com/v1/search?' + urllib.parse.urlencode(
        {'query': query, 'per_page': 20, 'orientation': 'landscape'}
    )
    with httpx.Client(follow_redirects=True, timeout=35.0) as client:
        r = client.get(url, headers={'Authorization': key, 'User-Agent': 'butikai-media/1'})
        r.raise_for_status()
        return r.json()['photos']


def _write_sheet(slug: str, photos: list[dict]) -> Path:
    SHEETS.mkdir(parents=True, exist_ok=True)
    cards = []
    for p in photos:
        thumb = p['src'].get('medium') or p['src']['original'] + '?auto=compress&cs=tinysrgb&w=400'
        cards.append(
            f'<figure style="margin:0;border:1px solid #333;border-radius:8px;overflow:hidden;background:#161616">'
            f'<img src="{html.escape(thumb)}" alt="" loading="lazy" style="width:100%;aspect-ratio:16/10;object-fit:cover;display:block">'
            f'<figcaption style="padding:8px;font:12px/1.4 system-ui,sans-serif;color:#eee">'
            f'<strong>ID {p["id"]}</strong> · {html.escape(p["photographer"])}<br>'
            f'<span style="color:#aaa">{html.escape(p.get("alt") or "")}</span><br>'
            f'<a href="{html.escape(p["url"])}" target="_blank" style="color:#e0bf96">Pexels</a>'
            f'</figcaption></figure>'
        )
    doc = (
        f'<!doctype html><html lang="tr"><head><meta charset="utf-8">'
        f'<title>{html.escape(slug)} — Pexels Adayları</title></head>'
        f'<body style="background:#0d0b0a;color:#f4efe8;font-family:system-ui,sans-serif;padding:24px">'
        f'<h1>{html.escape(slug)} ({len(photos)} aday — 74 mevcut ID hariç)</h1>'
        f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:16px">'
        f'{"".join(cards)}</div></body></html>\n'
    )
    path = SHEETS / f'{slug}.html'
    path.write_text(doc, encoding='utf-8', newline='\n')
    return path


def search() -> None:
    key = _key()
    excluded = _existing_ids()
    cache: dict[str, list[dict]] = json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}
    jobs = [(slug, q) for slug, qs in QUERIES.items() for q in qs if f'{slug}|{q}' not in cache]
    if jobs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for (slug, q), photos in zip(jobs, pool.map(lambda j: _search(key, j[1]), jobs)):
                cache[f'{slug}|{q}'] = photos
        CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf-8')
    for slug in QUERIES:
        cands = [p for p in candidates(slug) if int(p['id']) not in excluded]
        sheet = _write_sheet(slug, cands)
        print(f'{slug}: {len(cands)} candidates -> {sheet.relative_to(ROOT)}')


def candidates(slug: str) -> list[dict]:
    cache = json.loads(CACHE.read_text(encoding='utf-8'))
    seen: set[int] = set()
    out = []
    for q in QUERIES[slug]:
        for p in cache.get(f'{slug}|{q}', []):
            if p['id'] not in seen:
                seen.add(p['id'])
                out.append(p)
    return out


def _download(item: tuple[str, Path]) -> None:
    url, target = item
    if target.exists() and target.stat().st_size > 1000:
        return
    import httpx

    with httpx.Client(follow_redirects=True, timeout=40.0) as client:
        r = client.get(url, headers={'User-Agent': 'butikai-media/1'})
        r.raise_for_status()
        target.write_bytes(r.content)


def download() -> None:
    choice: dict[str, list[int]] = json.loads(CHOICE.read_text(encoding='utf-8'))['sectors']
    excluded = _existing_ids()
    every = [int(i) for ids in choice.values() for i in ids]
    if len(every) != len(set(every)):
        sys.exit('A photo ID is chosen twice across the new sectors.')
    overlap = set(every) & excluded
    if overlap:
        sys.exit(f'Chosen photo IDs collide with existing 74 sector/salon IDs: {sorted(overlap)}')
    for slug, ids in choice.items():
        if len(ids) != SCENES_PER_SECTOR:
            sys.exit(f'{slug}: needs {SCENES_PER_SECTOR} photos, has {len(ids)}')

    OUT.mkdir(parents=True, exist_ok=True)
    tasks: list[tuple[str, Path]] = []
    new_credits: list[dict] = []
    for slug, ids in choice.items():
        pool = {int(p['id']): p for p in candidates(slug)}
        for index, pid in enumerate(ids):
            if pid not in pool:
                sys.exit(f'{slug}: photo {pid} is not among its search candidates')
            p = pool[pid]
            for w in WIDTHS:
                tasks.append(
                    (p['src']['original'] + f'?auto=compress&cs=tinysrgb&w={w}', OUT / f'{slug}-{index}-{w}.jpg')
                )
            new_credits.append(
                {
                    'sector': slug,
                    'index': index,
                    'id': pid,
                    'photographer': p['photographer'],
                    'source': p['url'],
                    'alt': p['alt'],
                    'stand_in': True,
                }
            )
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(_download, tasks))

    credits_path = OUT / 'credits.json'
    existing_credits = [
        row for row in json.loads(credits_path.read_text(encoding='utf-8'))
        if row.get('sector') not in choice
    ]
    merged = existing_credits + new_credits
    credits_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(choice)} new sectors, {len(new_credits)} new photos, {len(tasks)} files; credits.json total={len(merged)}')


if __name__ == '__main__':
    {'search': search, 'download': download}[sys.argv[1]]()
