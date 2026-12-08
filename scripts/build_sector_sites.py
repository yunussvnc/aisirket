"""Render fictional, offline sector demos alongside the prospect previews."""
from __future__ import annotations

import html
import json
from pathlib import Path

from build_cine_sites import render_sector

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'client-sites'
PUBLIC = PACKAGE / 'public'


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def build_all() -> None:
    sectors = json.loads((PACKAGE/'sectors.json').read_text(encoding='utf-8'))['sectors']
    credits = json.loads((PUBLIC/'assets/sectors/credits.json').read_text(encoding='utf-8'))
    cards = []
    for c in sectors:
        slug = 'sektor-'+c['slug']
        folder = PUBLIC/slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'index.html').write_text(render_sector(c, credits),encoding='utf-8',newline='\n')
        cards.append(f'<article class="collection-card" data-search="{esc((c["category"]+" sektör kurgu demo").lower())}"><a class="thumb" href="{slug}/" aria-label="{esc(c["category"])} demosunu incele"><img src="assets/sectors/{c["slug"]}-0-640.jpg" width="640" height="450" alt="{esc(c["category"])} için temsili fotoğraf" loading="lazy"><span class="thumb-word">{esc(c["category"])}</span></a><h2>{esc(c["category"])}</h2><p>Sektör demosu · Kurgu marka · Uyarlamaya hazır</p><a class="inspect" href="{slug}/">Tasarımı incele</a></article>')
    gallery_path = PUBLIC/'index.html'
    gallery = gallery_path.read_text(encoding='utf-8')
    start, end = '<!-- sector-demos:start -->', '<!-- sector-demos:end -->'
    if start in gallery:
        before, tail = gallery.split(start,1)
        gallery = before + tail.split(end,1)[1]
    gallery = gallery.replace('<div class="collection-grid">','<div class="collection-grid">'+start+''.join(cards)+end)
    sector_count = len(sectors)
    total_count = 10 + sector_count
    gallery = gallery.replace('10 tasarım önizlemesi', f'{total_count} tasarım önizlemesi')
    gallery = gallery.replace(
        'Kadıköy’deki 10 işletme için hazırlanan web sayfası önerileri. Bir tasarımı aç, görüntüyü kaydırarak ilerlet ve randevu talebi örneğini dene.',
        f'{sector_count} sektör demosu ve Kadıköy’deki 10 işletme için özel önizleme. Bir tasarımı aç ve deneyimini incele.',
    )
    gallery = gallery.replace('Kaynak: kullanıcının paylaştığı Atlas aday e-postası.','İşletme önizlemelerinin kaynağı: paylaşılan Atlas e-postası. Yeni sektör demoları kurgu markalardır.')
    gallery = gallery.replace('5 Aralık 2026','6 Aralık 2026')
    gallery_path.write_text(gallery,encoding='utf-8',newline='\n')
    print(f'Built {sector_count} fictional sector demos; collection contains {total_count} designs. No messages sent.')


if __name__ == '__main__':
    build_all()
