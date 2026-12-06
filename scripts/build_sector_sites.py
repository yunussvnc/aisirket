"""Render fictional, offline sector demos alongside the prospect previews."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'client-sites'
PUBLIC = PACKAGE / 'public'


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def photo(slug: str, index: int, eager: bool = False) -> str:
    labels = {
        'dis-klinigi': 'Diş kliniği ve muayene alanını gösteren temsili fotoğraf',
        'kafe': 'Kafede kahve hazırlanışını gösteren temsili fotoğraf',
        'restoran': 'Mutfakta tabak hazırlanışını gösteren temsili fotoğraf',
        'butik-otel': 'Otel odasının içini gösteren temsili fotoğraf',
        'pilates': 'Pilates ekipmanları bulunan temsili stüdyo fotoğrafı',
        'mimarlik': 'İç mekân tasarımını gösteren temsili fotoğraf',
    }
    base = f'../assets/sectors/{slug}-{index}'
    return f'<img src="{base}-1280.jpg" srcset="{base}-640.jpg 640w, {base}-1280.jpg 1280w" sizes="(max-width: 700px) 100vw, 70vw" width="1280" height="900" alt="{labels[slug]}" loading="{"eager" if eager else "lazy"}" decoding="async" {"fetchpriority=high" if eager else ""}>'


def story(c: dict) -> str:
    slug, moment = c['slug'], c['moment']
    title = esc(c['story_title'])
    lead = esc(c['story_lead'])
    if moment == 'word-highlight':
        return f'<section class="section statement" id="hikaye" data-moment="word-highlight"><div class="wrap"><h2>{title}</h2><p class="mo-wh__text">{lead}</p></div></section>'
    if moment == 'picture-develops':
        return f'<section class="section story-develop" id="hikaye"><div class="wrap"><div class="story-heading"><h2>{title}</h2><p>{lead}</p></div><figure data-moment="picture-develops">{photo(slug, 3)}</figure></div></section>'
    if moment == 'pinned-chapters':
        chapters = ''.join(f'<li class="mo-pc__step"><h3>{esc(h)}</h3><p>{esc(p)}</p><figure class="mo-pc__visual">{photo(slug,i+1)}</figure></li>' for i,(h,p) in enumerate(c['chapters']))
        return f'<section class="section" id="hikaye" data-moment="pinned-chapters" style="--h:2"><div class="wrap mo-pc__grid"><div class="mo-pc__text"><h2>{title}</h2><p>{lead}</p><ol class="mo-pc__steps">{chapters}</ol></div><div class="mo-pc__visuals frame"></div></div></section>'
    chapters = ''.join(f'<li class="mo-ph__ch"><figure class="mo-ph__pic">{photo(slug,i+1)}</figure><h3>{esc(h)}</h3><p>{esc(p)}</p></li>' for i,(h,p) in enumerate(c['chapters']))
    return f'<section class="section" id="hikaye" data-moment="photo-chapters"><div class="wrap mo-ph"><div class="mo-ph__head"><h2>{title}</h2><p>{lead}</p></div><ol class="mo-ph__list">{chapters}</ol></div></section>'


def build_page(c: dict, credits: list[dict]) -> str:
    slug, kind = c['slug'], c['kind']
    title = esc(c['category'])
    headline = '<br>'.join(esc(line) for line in c['headline'].split('\n'))
    close = '<br>'.join(esc(line) for line in c['close'].split('\n'))
    target = '#teklif' if slug in ('kafe','restoran','butik-otel','pilates') else '#talep'
    rows = ''.join(f'<article class="offer-row" data-menu-row="{i}"><div><h3>{esc(h)}</h3><p>{esc(p)}</p></div><button type="button" data-subject="{esc(h if h in c["options"] else c["options"][0])}" data-detail="{esc(h)}" aria-label="{esc(h)} için taslak hazırla">Seç</button></article>' for i,(h,p) in enumerate(c['offers']))
    filters = '<div class="menu-filters" role="group" aria-label="Örnek menü kategorisi"><button type="button" data-filter="all" aria-pressed="true">Tümü</button>' + ''.join(f'<button type="button" data-filter="{i}" aria-pressed="false">{esc(h)}</button>' for i,(h,_) in enumerate(c['offers']))+'</div>' if slug == 'restoran' else ''
    options = ''.join(f'<option>{esc(o)}</option>' for o in c['options'])
    arrival = 'Giriş günü' if slug == 'butik-otel' else 'Tercih ettiğiniz gün'
    dates = f'<label>{arrival} (isteğe bağlı)<input name="day" type="date"></label>'
    if slug == 'butik-otel':
        dates += '<label>Çıkış günü (isteğe bağlı)<input name="departure" type="date"></label>'
    if kind == 'place' and slug != 'pilates':
        dates += '<label>Kişi sayısı<select name="guests"><option>1 kişi</option><option>2 kişi</option><option>3 kişi</option><option>4 kişi</option><option>5 veya daha fazla</option></select></label>'
    notes_label = 'Proje fikriniz' if slug == 'mimarlik' else 'Eklemek istediğiniz not'
    sources = ' · '.join(f'<a href="{esc(p["source"])}" target="_blank" rel="noopener noreferrer">{esc(p["photographer"])}</a>' for p in credits if p['sector']==slug)
    gallery_pics = f'<div class="offer-pictures">{photo(slug,1)}{photo(slug,2)}</div>' if slug in ('kafe','restoran','pilates') else ''
    return f'''<!doctype html>
<html lang="tr" data-type="{kind}" data-radius="sharp" data-buttons="block" data-motion="on">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} | ButikAI sektör demosu</title><meta name="description" content="{esc(c['lead'])}"><meta name="robots" content="noindex,nofollow,noarchive">
<meta name="page-type" content="{kind}"><meta name="site-kind" content="other">{'<meta name="page-kind" content="place">' if kind=='place' else ''}
<meta name="theme-color" content="#ffffff"><meta property="og:title" content="{title} | ButikAI"><meta property="og:type" content="website"><meta property="og:description" content="Kurgu markayla hazırlanan sektör tasarım demosu."><meta property="og:image" content="../assets/sectors/{slug}-0-1280.jpg">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Crect width='48' height='48' fill='%2306525c'/%3E%3Cpath d='M15 12h10c12 0 12 12 0 12H15m0-12v24h11c12 0 12-12 0-12' stroke='white' fill='none' stroke-width='3'/%3E%3C/svg%3E">
<link rel="stylesheet" href="../assets/scrollcraft.css"><link rel="stylesheet" href="../assets/sector-sites.css">
</head><body class="sector-{slug} hero-{c['hero']}" data-sector="{slug}" data-category="{title}" style="--display:'{c['display']}';--text:'{c['body']}'">
<!-- Fictional sector demo. Original direction using {c['palette']}, {c['type']}, {c['moment']}. No real business is represented. -->
<a class="skip" href="#icerik">İçeriğe geç</a><header class="nav"><a class="brand" href="#baslangic">{title}</a><nav aria-label="Ana menü"><a href="#teklif">{'Menü' if slug in ('kafe','restoran') else 'Keşfet'}</a><a href="#hikaye">{'Süreç' if kind=='service' else 'Mekân'}</a><a class="button" href="#talep">Taslak hazırla</a></nav><button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu">Menü</button></header>
<div class="mobile-menu" id="mobile-menu" hidden><a href="#teklif">Keşfet</a><a href="#hikaye">Hikâye</a><a href="#talep">Taslak hazırla</a><a href="../">Koleksiyona dön</a></div>
<main id="icerik"><section class="hero" id="baslangic" data-enter><div class="wrap hero-inner"><div class="hero-copy"><h1>{headline}</h1><p>{esc(c['lead'])}</p><a class="button" href="{target}">{esc(c['action'])}</a></div><figure class="hero-photo" data-sc-visual data-sc-parallax="0.06">{photo(slug,0,True)}</figure><p class="demo-label">ButikAI sektör demosu. Kurgu işletme.</p></div></section>
<section class="section offer" id="teklif"><div class="wrap"><div class="offer-heading"><h2>{'<br>'.join(esc(x) for x in c['offer_title'].split(chr(10)))}</h2><p>{esc(c['offer_lead'])}</p></div>{filters}<div class="offer-body"><div class="offer-list">{rows}</div>{gallery_pics}</div></div></section>
{story(c)}
<section class="section request" id="talep"><div class="wrap request-grid"><div class="request-copy"><h2>{close}</h2><p>Konuyu ve tercihlerinizi seçin. Göndermeden önce taslağı burada görün.</p><p class="note">{esc(c['note'])}</p></div><div class="request-panel"><form id="sector-request"><label>{esc(c['field'])}<select name="subject">{options}</select></label><div class="date-fields">{dates}</div><label>{notes_label} (isteğe bağlı)<textarea name="note" maxlength="600" rows="3" placeholder="Kısa bir not yazabilirsiniz"></textarea></label><button type="submit" class="button">Taslak hazırla</button><p class="note">Bilgiler bu sayfada kalır. İşletmeye mesaj veya rezervasyon gönderilmez.</p><p class="form-status" role="status" aria-live="polite"></p></form><div class="request-result" hidden><label>Hazırlanan taslak<textarea id="draft-output" readonly rows="6"></textarea></label><button class="button" type="button" id="copy-draft">Metni kopyala</button><p role="status" aria-live="polite" id="copy-status"></p></div></div></div></section></main>
<footer class="footer"><div class="wrap"><a class="footer-word" href="#baslangic">{title}</a><div class="footer-links"><p>ButikAI tarafından hazırlanmış kurgu sektör demosu. Görseller temsilidir.</p><a href="../">Tüm tasarımlar</a><a href="mailto:iletisim@butikai.example">iletisim@butikai.example</a></div><details><summary>Görsel kaynakları</summary><p>Pexels: {sources}. <a href="https://www.pexels.com/license/" target="_blank" rel="noopener noreferrer">Lisans</a>. Bu fotoğraflar gerçek işletme veya portfolyo referansı değildir.</p></details></div></footer>
<nav class="phone-bar" aria-label="Hızlı işlem"><span>{title}</span><a class="button" href="#talep">Taslak hazırla</a></nav>
<script src="../assets/scrollcraft.js" defer></script><script src="../assets/sector-sites.js" defer></script><script type="module" src="../assets/sector-moments/moments.js"></script></body></html>'''


def build_all() -> None:
    sectors = json.loads((PACKAGE/'sectors.json').read_text(encoding='utf-8'))['sectors']
    credits = json.loads((PUBLIC/'assets/sectors/credits.json').read_text(encoding='utf-8'))
    cards = []
    for c in sectors:
        slug = 'sektor-'+c['slug']
        folder = PUBLIC/slug
        folder.mkdir(parents=True, exist_ok=True)
        (folder/'index.html').write_text(build_page(c, credits),encoding='utf-8',newline='\n')
        cards.append(f'<article class="collection-card" data-search="{esc((c["category"]+" sektör kurgu demo").lower())}"><a class="thumb" href="{slug}/" aria-label="{esc(c["category"])} demosunu incele"><img src="assets/sectors/{c["slug"]}-0-640.jpg" width="640" height="450" alt="{esc(c["category"])} için temsili fotoğraf" loading="lazy"><span class="thumb-word">{esc(c["category"])}</span></a><h2>{esc(c["category"])}</h2><p>Sektör demosu · Kurgu marka · Uyarlamaya hazır</p><a class="inspect" href="{slug}/">Tasarımı incele</a></article>')
    gallery_path = PUBLIC/'index.html'
    gallery = gallery_path.read_text(encoding='utf-8')
    start, end = '<!-- sector-demos:start -->', '<!-- sector-demos:end -->'
    if start in gallery:
        before, tail = gallery.split(start,1)
        gallery = before + tail.split(end,1)[1]
    gallery = gallery.replace('<div class="collection-grid">','<div class="collection-grid">'+start+''.join(cards)+end)
    gallery = gallery.replace('10 tasarım önizlemesi','16 tasarım önizlemesi')
    gallery = gallery.replace('Kadıköy’deki 10 işletme için hazırlanan web sayfası önerileri. Bir tasarımı aç, görüntüyü kaydırarak ilerlet ve randevu talebi örneğini dene.','Diş kliniği, kafe, restoran, butik otel, pilates ve mimarlık için 6 sektör demosu; Kadıköy’deki 10 işletme için özel önizleme. Bir tasarımı aç ve deneyimini incele.')
    gallery = gallery.replace('Kaynak: kullanıcının paylaştığı Atlas aday e-postası.','İşletme önizlemelerinin kaynağı: paylaşılan Atlas e-postası. Yeni sektör demoları kurgu markalardır.')
    gallery = gallery.replace('5 Aralık 2026','6 Aralık 2026')
    gallery_path.write_text(gallery,encoding='utf-8',newline='\n')
    print('Built 6 fictional sector demos; collection contains 16 designs. No messages sent.')


if __name__ == '__main__':
    build_all()
