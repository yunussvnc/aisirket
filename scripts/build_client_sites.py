"""Build the review-only static customer site collection without network calls."""
from __future__ import annotations

import html
import json
from pathlib import Path
import re

from build_cine_sites import render_salon

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'client-sites'
PUBLIC = PACKAGE / 'public'


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def lines(text: str) -> str:
    return '<br>'.join(esc(line) for line in text.split('\n'))


def head(title: str, description: str, base: str, share: str) -> str:
    return f'''<!doctype html><html lang="tr" data-type="place" data-page-mode="short" data-motion="on">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}">
<meta name="robots" content="noindex,nofollow,noarchive"><meta name="page-type" content="place"><meta name="site-kind" content="other"><meta name="page-kind" content="place">
<meta name="theme-color" content="#f3f1ec"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:type" content="website"><meta property="og:image" content="{base}assets/{share}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ccircle cx='32' cy='32' r='29' fill='%23263f38'/%3E%3Cpath d='M23 18h10c16 0 16 16 1 16H23m0-16v30h12c15 0 15-14 0-14' stroke='%23f3f1ec' fill='none' stroke-width='4'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{base}assets/scrollcraft.css"><link rel="stylesheet" href="{base}assets/site.css"></head>'''


def main() -> None:
    document=json.loads((PACKAGE/'clients.json').read_text(encoding='utf-8'))
    clients=document['clients']
    credits=json.loads((PUBLIC/'assets/salons/credits.json').read_text(encoding='utf-8'))
    assert len(clients)==10 and len({c['slug'] for c in clients})==10
    cards=[]
    for c in clients:
        assert re.fullmatch(r'[a-z0-9-]+',c['slug'])
        assert re.fullmatch(r'\+905\d{9}',c['phone'])
        folder=PUBLIC/c['slug']
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'index.html').write_text(render_salon(c,credits),encoding='utf-8',newline='\n')
        cards.append(f'''<article class="collection-card" data-search="{esc((c['name']+' '+c['category']).lower().replace('i̇','i'))}"><a class="thumb" href="{c['slug']}/" aria-label="{esc(c['name'])} tasarımını incele"><img src="assets/salons/{c['slug']}-0-640.jpg" width="640" height="427" alt="{esc(c['brand'])} için temsili bakım fotoğrafı" loading="lazy"><span class="thumb-word">{esc(c['brand'])}</span></a><h2>{esc(c['name'])}</h2><p>Kadıköy · {esc(c['category'])} · Atlas taslağı #{c['draft']}</p><a class="inspect" href="{c['slug']}/">Tasarımı incele</a></article>''')
    gallery=head('ButikAI | Kadıköy tasarım önizlemeleri','10 işletme için hazırlanan, işletme onayı bekleyen özgün web tasarım önerileri.','','salons/sibel-la-0-1280.jpg')+f'''<body class="collection"><a class="skip" href="#icerik">İçeriğe geç</a><header class="wrap collection-nav"><a class="brand" href="./">ButikAI</a><span>Tasarım koleksiyonu</span></header><main id="icerik" class="wrap"><section class="collection-title"><h1>Her işletmenin<br>kendi ritmi var.</h1><p>Kadıköy’deki 10 işletme için hazırlanan web sayfası önerileri. Bir tasarımı aç, görüntüyü kaydırarak ilerlet ve randevu talebi örneğini dene.</p><p class="note">Bunlar resmî işletme siteleri değildir. İşletme onayı beklenir; fotoğraf ve videolar temsili materyaldir.</p></section><div class="collection-toolbar"><p id="client-count" role="status">10 tasarım önizlemesi</p><label class="field" for="search-clients"><span>İşletme ara</span><input type="search" id="search-clients" placeholder="İşletme adı yaz"></label></div><div class="collection-grid">{''.join(cards)}</div><p class="empty" id="no-results" hidden>Bu adla bir önizleme bulunamadı.</p></main><footer class="wrap collection-footer"><p>ButikAI · 5 Aralık 2026 · Yerel inceleme koleksiyonu</p><p>Kaynak: kullanıcının paylaştığı Atlas aday e-postası. Otomatik müşteri gönderimi yapılmaz.</p></footer><script src="assets/site.js" defer></script></body></html>'''
    (PUBLIC/'index.html').write_text(gallery,encoding='utf-8')
    print('Built 10 customer previews and collection; no network calls, no messages.')
    from build_sector_sites import build_all
    build_all()


if __name__=='__main__':
    main()
