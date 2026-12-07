"""Licensed stand-in photography for the ten salon previews, one set per salon.

Two steps so a person picks what each salon shows:
  1. ``search``  : query Pexels per salon (results cached in .venv/salon-pexels.json)
                   and write numbered contact sheets for review.
  2. ``download``: fetch the photo ids chosen in client-sites/salon-media.json into
                   client-sites/public/assets/salons/ (640 and 1280 wide) with credits.

No photo may serve two salons, and none may repeat inside a salon.
The Pexels key is read from .venv/pexels.env and never printed.
"""

from __future__ import annotations

import concurrent.futures
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.venv/salon-pexels.json'
CHOICE = ROOT / 'client-sites/salon-media.json'
OUT = ROOT / 'client-sites/public/assets/salons'
WIDTHS = (640, 1280)
SCENES_PER_SALON = 5

# Each salon gets its own subject and light, so the previews never read as copies.
QUERIES: dict[str, list[str]] = {
    'sibel-la': ['hairdresser styling hair warm light', 'waxing beauty treatment'],
    'kozyatagi-guzellik': ['manicure nail salon', 'pedicure spa'],
    'asia-kadikoy': ['dark spa candle relaxation', 'facial massage spa'],
    'trend-beauty': ['eyelash extension beauty', 'makeup artist studio'],
    'blue-white': ['white towels spa bright', 'bright minimal beauty salon'],
    'lavinia-beauty': ['natural skincare products botanical', 'face mask beauty treatment'],
    'lune-acibadem': ['hair salon evening', 'hot stone massage spa'],
    'elisa-world': ['eyebrow shaping beauty', 'terracotta warm beauty interior'],
    'calista': ['beige beauty salon interior', 'hair washing salon basin'],
    'catmosfer': ['laser hair removal', 'skincare clinic facial device'],
}


def _key() -> str:
    text = (ROOT / '.venv/pexels.env').read_text(encoding='utf-8-sig')
    return next(line.partition('=')[2].strip().strip('"\'') for line in text.splitlines()
                if line.startswith('PEXELS_API_KEY='))


def _search(key: str, query: str) -> list[dict]:
    url = 'https://api.pexels.com/v1/search?' + urllib.parse.urlencode(
        {'query': query, 'per_page': 15, 'orientation': 'landscape'})
    req = urllib.request.Request(url, headers={'Authorization': key, 'User-Agent': 'butikai-media/1'})
    with urllib.request.urlopen(req, timeout=35) as r:
        return json.load(r)['photos']


def search() -> None:
    key = _key()
    cache: dict[str, list[dict]] = json.loads(CACHE.read_text(encoding='utf-8')) if CACHE.exists() else {}
    jobs = [(slug, q) for slug, qs in QUERIES.items() for q in qs if f'{slug}|{q}' not in cache]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for (slug, q), photos in zip(jobs, pool.map(lambda j: _search(key, j[1]), jobs)):
            cache[f'{slug}|{q}'] = photos
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf-8')
    total = sum(len(v) for v in cache.values())
    print(f'{len(cache)} queries cached, {total} candidates')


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
    choice: dict[str, list[int]] = json.loads(CHOICE.read_text(encoding='utf-8'))['salons']
    every = [i for ids in choice.values() for i in ids]
    if len(every) != len(set(every)):
        sys.exit('A photo is chosen twice; every salon needs its own photos.')
    for slug, ids in choice.items():
        if len(ids) != SCENES_PER_SALON:
            sys.exit(f'{slug}: needs {SCENES_PER_SALON} photos, has {len(ids)}')
    OUT.mkdir(parents=True, exist_ok=True)
    tasks, credits = [], []
    for slug, ids in choice.items():
        pool = {p['id']: p for p in candidates(slug)}
        for index, pid in enumerate(ids):
            if pid not in pool:
                sys.exit(f'{slug}: photo {pid} is not among its search candidates')
            p = pool[pid]
            for w in WIDTHS:
                tasks.append((p['src']['original'] + f'?auto=compress&cs=tinysrgb&w={w}', OUT / f'{slug}-{index}-{w}.jpg'))
            credits.append({'salon': slug, 'index': index, 'id': pid, 'photographer': p['photographer'],
                            'source': p['url'], 'alt': p['alt'], 'stand_in': True})
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(_download, tasks))
    (OUT / 'credits.json').write_text(json.dumps(credits, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(choice)} salons, {len(credits)} photos, {len(tasks)} files')


if __name__ == '__main__':
    {'search': search, 'download': download}[sys.argv[1]]()
