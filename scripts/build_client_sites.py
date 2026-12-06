"""Build the review-only static customer site collection without network calls."""
from __future__ import annotations

import html
import json
from pathlib import Path
import re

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


def build_page(client: dict, credits: list[dict]) -> str:
    c = client
    source_name = esc(c['name'])
    video = c['video']
    p1,p2,p3=c['photos']
    movie = {29575894: ('Tutam tutam,\nyeni bir ton.', 'Detaylarda\nşekillenen görünüm.'),
             7754856: ('Fırçanın\nküçük izi.', 'Ellerinde\nsana ait bir renk.'),
             5308682: ('Göz çevresinde\nküçük bir dokunuş.', 'Bakımın\nküçük ritüeli.')}[video]
    credit_ids=set(c['photos']+[video])
    source_links=''.join(f'<li><a href="{esc(x["source"])}" target="_blank" rel="noopener noreferrer">{esc(x["photographer"])} / Pexels</a></li>' for x in credits if x['id'] in credit_ids)
    services=''.join(f'<article class="offer"><h3>{esc(service)}</h3><button class="offer-button" type="button" data-choose-service="{esc(service)}" aria-label="{esc(service)} için talep hazırla">↗</button></article>' for service in c['services'])
    options=''.join(f'<option>{esc(service)}</option>' for service in c['services'])
    # English catalogue descriptions stay in the source manifest; the page explains representative imagery in Turkish.
    photo_alt={3993320:'Salonda saç renklendirme işlemini gösteren temsili fotoğraf',20092122:'Saç bakımından bir ayrıntıyı gösteren temsili fotoğraf',6487888:'Saç kesiminden temsili bir ayrıntı',8834043:'Saç yıkama işlemini gösteren temsili fotoğraf',7446914:'Manikür uygulamasını gösteren temsili fotoğraf',2268404:'Bakımlı ellerin temsili yakın planı',10944916:'Renkli tırnakların temsili yakın planı',9146381:'Spa bakımından temsili bir ayrıntı'}
    def image(pid:int, eager=False):
        return f'<img src="../assets/photo-{pid}.jpg" width="1400" height="1000" alt="{esc(photo_alt.get(pid,"Cilt bakımını gösteren temsili fotoğraf"))}" loading="{"eager" if eager else "lazy"}" decoding="async">'
    return head(c['brand']+' | Kadıköy '+c['category'],c['intro'],'../',f'poster-{video}.jpg')+f'''
<body class="theme-{esc(c['theme'])} layout-{esc(c['layout'])}" data-brand="{esc(c['brand'])}" data-phone="{esc(c['phone'])}">
<!-- Original review concept. User-provided business facts; all media are licensed representative stock. -->
<a class="skip" href="#icerik">İçeriğe geç</a><div class="reading-progress" aria-hidden="true"></div>
<p class="preview-note">ButikAI tasarım önizlemesi. İşletmenin resmî sitesi değildir.</p>
<header class="site-nav"><a class="brand" href="#baslangic" aria-label="{source_name} başlangıç">{esc(c['brand'])}</a>
<button class="menu-toggle" type="button" aria-controls="menu" aria-expanded="false">Menü</button>
<nav class="nav-links" id="menu" aria-label="Ana menü"><a href="#bakim">Bakım</a><a href="#iletisim">İletişim</a><a class="btn" href="#randevu">Talep hazırla</a></nav></header>
<main id="icerik">
<section class="hero" id="baslangic" data-sc-act="pin" data-sc-span="2.8">
<div class="hero-stage" data-sc-stage>
<div class="hero-copy fade-enter" data-enter>
<div class="scene-stack">
<div class="scene" data-start="0" data-end="0.40"><h1>{lines(c['headline'])}</h1><small>{esc(c['brand'])} · Kadıköy</small></div>
<div class="scene" data-start="0.31" data-end="0.76" aria-hidden="true"><p>{lines(movie[0])}</p><small>{esc(c['category'])}</small></div>
<div class="scene" data-start="0.67" data-end="1" aria-hidden="true"><p>{lines(movie[1])}</p><small>İlk adım, bir görüşme.</small></div>
</div><p class="intro">{esc(c['intro'])}</p><a class="btn" href="#randevu">Talep hazırla</a>
</div>
<div class="hero-frame">
<img class="sc-stage__poster" src="../assets/poster-{video}.jpg" alt="Temsili güzellik bakımından bir kare" width="1280" height="720" fetchpriority="high">
<video data-scroll-video data-src="../assets/video-{video}.mp4" data-src-mobile="../assets/video-{video}-mobile.mp4" muted playsinline preload="none" poster="../assets/poster-{video}.jpg" aria-label="Kaydırmayla ilerleyen temsili bakım videosu"></video>
<p class="media-fallback" hidden>Video açılamadı. Tasarımı fotoğraflarla inceleyebilirsin.</p>
</div><div class="hero-footer"><span>{esc(c['category'])}</span><span>Kadıköy, İstanbul</span></div><p class="hero-caption">Görüntüler temsili Pexels materyalidir.</p>
</div></section>
<section class="section" id="bakim" data-sc-act="flow"><div class="wrap offers-grid">
<div><h2>Bakım için<br>bir başlangıç.</h2><p class="section-lead">Önce ne aradığını konuşalım. Aşağıdaki başlıklardan birini seç, görüşme talebini oluştur.</p>
<div class="offer-list">{services}</div><p class="note">Bu bir tasarım önerisidir. Hizmet kapsamı, fiyat ve uygunluk bilgisi işletmeyle ayrıca teyit edilir.</p></div>
<figure class="offer-photo" data-sc-reveal="up" data-sc-reveal-at="0.10 0.38">{image(p1)}</figure>
</div></section>
<section class="care-story" aria-labelledby="care-title" data-sc-act="flow"><div class="wrap">
<div class="care-top"><h2 id="care-title">Günün içinde<br>kendine bir yer.</h2><p>Bir bakım planı, sana uygun bir zamanla başlar. Görüşme talebini birkaç adımda hazırla.</p></div>
<div class="care-pictures"><figure>{image(p2)}</figure><figure>{image(p3)}</figure></div><p class="care-word" aria-hidden="true">{esc(c['brand'])}</p>
</div></section>
<section class="section appointment" id="randevu"><div class="wrap appointment-grid">
<div><h2>{lines(c['closing'])}</h2><p class="lead">İlgilendiğin konuyu ve sana uygun günü seç. Önce talep metnini göreceksin.</p><div class="contact-block" id="iletisim"><p>Kadıköy, İstanbul</p><a class="phone" href="tel:{esc(c['phone'])}">{esc(c['phone'])}</a><p class="note">Numara paylaşılan işletme kaydından alınmıştır. Aramadan veya mesaj göndermeden önce alıcıyı doğrula.</p></div></div>
<div><form class="form"><label class="field" for="service">Hangi konuda görüşmek istersin?<select id="service" name="service">{options}</select></label>
<label class="field" for="day">Tercih ettiğin gün (isteğe bağlı)<input id="day" name="day" type="date"></label>
<label class="field" for="name">Adın (isteğe bağlı)<input id="name" name="name" autocomplete="given-name" maxlength="100" placeholder="Adını yazabilirsin"></label>
<button class="btn" type="submit">Talep hazırla</button><p class="note">Bu önizleme bilgilerini kaydetmez ve mesaj göndermez. Belirttiğin gün için müsaitlik veya kesin randevu oluşturulmaz.</p></form>
<div class="form-result" hidden><label class="field" for="request-text">Hazırlanan mesaj<textarea id="request-text" readonly></textarea></label><div class="result-actions"><button class="btn" id="copy-request" type="button">Metni kopyala</button><a id="whatsapp-link" href="https://wa.me/{esc(c['phone'].replace('+',''))}" target="_blank" rel="noopener noreferrer">WhatsApp'ta aç</a></div><p class="status" id="request-status" role="status" aria-live="polite"></p></div></div>
</div></section>
</main><footer class="closing"><div class="wrap"><p class="giant-brand">{esc(c['brand'])}</p><div class="footer-bottom"><div><p>{source_name}</p><p>ButikAI tarafından hazırlanmış, işletme onayı bekleyen tasarım önizlemesi. Görseller gerçek işletmeye ait değildir.</p><details><summary>Görsel kaynakları ve lisans</summary><ul class="credits-list">{source_links}</ul><a href="https://www.pexels.com/license/" target="_blank" rel="noopener noreferrer">Pexels lisansını incele</a></details></div><div class="footer-brand"><p>ButikAI tasarım koleksiyonu</p><a href="../">Diğer önizlemeleri incele</a></div></div></div></footer>
<nav class="mobile-action" aria-label="Hızlı randevu"><span>{esc(c['brand'])}</span><a class="btn" href="#randevu">Talep hazırla</a></nav>
<script src="../assets/scrollcraft.js" defer></script><script src="../assets/site.js" defer></script></body></html>'''


def main() -> None:
    document=json.loads((PACKAGE/'clients.json').read_text(encoding='utf-8'))
    clients=document['clients']
    credits=json.loads((PUBLIC/'assets/credits.json').read_text(encoding='utf-8'))
    assert len(clients)==10 and len({c['slug'] for c in clients})==10
    cards=[]
    for c in clients:
        assert re.fullmatch(r'[a-z0-9-]+',c['slug'])
        assert re.fullmatch(r'\+905\d{9}',c['phone'])
        folder=PUBLIC/c['slug']
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'index.html').write_text(build_page(c,credits),encoding='utf-8')
        cards.append(f'''<article class="collection-card" data-search="{esc((c['name']+' '+c['category']).lower().replace('i̇','i'))}"><a class="thumb" href="{c['slug']}/" aria-label="{esc(c['name'])} tasarımını incele"><img src="assets/poster-{c['video']}.jpg" width="1280" height="720" alt="Temsili bakım görüntüsü" loading="lazy"><span class="thumb-word">{esc(c['brand'])}</span></a><h2>{esc(c['name'])}</h2><p>Kadıköy · {esc(c['category'])} · Atlas taslağı #{c['draft']}</p><a class="inspect" href="{c['slug']}/">Tasarımı incele</a></article>''')
    gallery=head('ButikAI | Kadıköy tasarım önizlemeleri','10 işletme için hazırlanan, işletme onayı bekleyen özgün web tasarım önerileri.','','poster-5308682.jpg')+f'''<body class="collection"><a class="skip" href="#icerik">İçeriğe geç</a><header class="wrap collection-nav"><a class="brand" href="./">ButikAI</a><span>Tasarım koleksiyonu</span></header><main id="icerik" class="wrap"><section class="collection-title"><h1>Her işletmenin<br>kendi ritmi var.</h1><p>Kadıköy’deki 10 işletme için hazırlanan web sayfası önerileri. Bir tasarımı aç, görüntüyü kaydırarak ilerlet ve randevu talebi örneğini dene.</p><p class="note">Bunlar resmî işletme siteleri değildir. İşletme onayı beklenir; fotoğraf ve videolar temsili materyaldir.</p></section><div class="collection-toolbar"><p id="client-count" role="status">10 tasarım önizlemesi</p><label class="field" for="search-clients"><span>İşletme ara</span><input type="search" id="search-clients" placeholder="İşletme adı yaz"></label></div><div class="collection-grid">{''.join(cards)}</div><p class="empty" id="no-results" hidden>Bu adla bir önizleme bulunamadı.</p></main><footer class="wrap collection-footer"><p>ButikAI · 5 Aralık 2026 · Yerel inceleme koleksiyonu</p><p>Kaynak: kullanıcının paylaştığı Atlas aday e-postası. Otomatik müşteri gönderimi yapılmaz.</p></footer><script src="assets/site.js" defer></script></body></html>'''
    (PUBLIC/'index.html').write_text(gallery,encoding='utf-8')
    print('Built 10 customer previews and collection; no network calls, no messages.')
    from build_sector_sites import build_all
    build_all()


if __name__=='__main__':
    main()
