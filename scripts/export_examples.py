"""Copy the built previews into the public website under /ornekler.

Run after scripts/build_client_sites.py. Pages are rewritten to absolute
/ornekler/... paths because Next.js drops trailing slashes, which would break
the previews' relative ../assets links.

Only what the pages load is copied: the engine, fonts with their licences and
the scene photos. The internal 16-card collection page is not exported; the
website renders its own public gallery of the six sector demos, and salon
previews stay unlisted (noindex, linked only when sent to that salon).
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'client-sites/public'
TARGET = ROOT / 'public-site/public/ornekler'
ASSET_FILES = ['cine.css', 'cine.js', 'fonts.css']
ASSET_GLOBS = ['font-*.woff2', 'licenses/*', 'sectors/fonts.css', 'sectors/sector-font-*.woff2', 'sectors/*-OFL.txt',
               'sectors/credits.json', 'sectors/*-1280.jpg', 'sectors/*-640.jpg', 'salons/*.jpg', 'salons/credits.json']


def _rewrite(html: str) -> str:
    html = html.replace('href="../"', 'href="/ornekler"')
    return html.replace('"../', '"/ornekler/')


def main() -> None:
    sites = [c['slug'] for c in json.loads((ROOT / 'client-sites/clients.json').read_text(encoding='utf-8'))['clients']]
    sites += ['sektor-' + c['slug'] for c in json.loads((ROOT / 'client-sites/sectors.json').read_text(encoding='utf-8'))['sectors']]
    if TARGET.exists():
        shutil.rmtree(TARGET)
    (TARGET / 'assets').mkdir(parents=True)
    copied = 0
    for name in ASSET_FILES:
        shutil.copy2(SOURCE / 'assets' / name, TARGET / 'assets' / name)
        copied += 1
    for pattern in ASSET_GLOBS:
        for f in (SOURCE / 'assets').glob(pattern):
            dest = TARGET / 'assets' / f.relative_to(SOURCE / 'assets')
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dest)
            copied += 1
    for slug in sites:
        html = _rewrite((SOURCE / slug / 'index.html').read_text(encoding='utf-8'))
        if re.search(r'["\'(]\.\./', html):
            raise SystemExit(f'{slug}: a relative ../ path survived the rewrite')
        (TARGET / slug).mkdir()
        (TARGET / slug / 'index.html').write_text(html, encoding='utf-8', newline='\n')
    print(f'{len(sites)} preview pages and {copied} asset files exported to {TARGET.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
