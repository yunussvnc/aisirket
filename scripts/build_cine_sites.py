"""Render every preview page on the shared cinematic engine (assets/cine.css + cine.js).

Called by build_client_sites.py (10 salon previews) and build_sector_sites.py (6 sector demos).
Business facts come from clients.json / sectors.json; motion, palette and chapter copy from cine.json.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'client-sites'
SANS_DISPLAY = {'Gabarito', 'Schibsted Grotesk', 'Hanken Grotesk'}
SALON_LABELS = ['Başlangıç', 'Hizmetler', 'Atmosfer', 'Süreç', 'Talep']
SERVICE_NOTES = {
    'Ağda': 'Bölge ve yöntem görüşmede birlikte belirlenir.',
    'Kuaför': 'Kesim, renk ve şekillendirme için önce kısa bir konuşma.',
    'Bayan kuaförü': 'Kesim, renk ve şekillendirme için önce kısa bir konuşma.',
    'Güzellik': 'Cilt, kaş ve günlük bakım uygulamaları için sakin bir ön görüşme.',
    'Güzellik ve bakım': 'Cilt ve kişisel bakım ihtiyaçlarınız için size özel planlama.',
    'Güzellik görüşmesi': 'İhtiyacınıza uygun bakım adımlarını birlikte netleştirelim.',
    'Güzellik seçenekleri': 'Günlük bakım ve yenilenme uygulamaları hakkında bilgi alın.',
    'Bakım seçenekleri': 'Mevsime ve cilt tipinize uygun uygulamaları birlikte seçelim.',
    'Bakım görüşmesi': 'İlk ziyarette beklentilerinizi dinleyip sakin bir akış kuralım.',
    'Bakım bilgisi': 'Uygulama süreleri ve hazırlık adımları hakkında kısa bilgi.',
    'Randevu görüşmesi': 'Size en uygun gün ve saati acele etmeden planlayalım.',
    'Randevu planı': 'Tek seferlik ya da düzenli bakım saatlerinizi birlikte ayarlayalım.',
    'Randevu bilgisi': 'Müsait günler ve ziyaret hazırlığı için hızlı ön görüşme.',
    'Randevu talebi': 'Tercih ettiğiniz gün ve konuyu iletin, saati birlikte netleştirelim.',
    'İlk görüşme': 'Salonu tanımak ve ihtiyacınızı konuşmak için kısa bir başlangıç.',
    'Ön görüşme': 'Cilt analizi ve uygulama adımları için ilk değerlendirme.',
    'Manikür': 'El bakımı için size uygun gün birlikte seçilir.',
    'Pedikür': 'Ayak bakımı için sakin bir randevu.',
    'Spa': 'Dinlenmeye ayrılmış bir bakım saati.',
    'Cilt bakımı': 'Cildin ihtiyacı görüşmede birlikte değerlendirilir.',
    'Lazer epilasyon': 'Uygunluk ve seans planı ön görüşmede konuşulur.',
}
SALON_STEPS = [
    ('Talep', 'Konuyu seçin', 'Hizmeti ve size uygun günü seçin; talep notu hazırlanır.'),
    ('Teyit', 'Saat netleşir', 'Uygun saat işletmeyle birlikte belirlenir.'),
    ('Ziyaret', 'Size ayrılan zaman', 'Hazır bir oda ve acele etmeyen bir bakım.'),
]
STYLE_KEYS = ('transition', 'deep', 'ink', 'accent', 'display', 'body', 'align')
OPTIONAL_KEYS = ('dense', 'rail_safe')


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def rich(text: str) -> str:
    """Escape text, then turn *word* into an accent <em>."""
    return re.sub(r'\*([^*]+)\*', r'<em>\1</em>', esc(text))


def flat(text: str) -> str:
    return ' '.join(text.split('\n'))


def arrow(label: str, href: str, extra: str = '') -> str:
    return f'<a class="btn{extra}" href="{href}"><span class="label">{esc(label)}</span> <span class="ar" aria-hidden="true">→</span></a>'


def _index(labels: list[str]) -> str:
    out = []
    for i, label in enumerate(labels):
        current = ' aria-current="true"' if i == 0 else ''
        out.append(f'<button type="button" data-go="{i}"{current}>{i + 1:02d} <span>{esc(label)}</span></button>')
    return ''.join(out)


def _offers(s: dict) -> tuple[str, str]:
    rows = []
    for i, (h, p, subject) in enumerate(s['offers']):
        group = f' data-group="{i}"' if s.get('filters') else ''
        rows.append(f'<li{group}><span class="num">{i + 1:02d}</span><h3>{esc(h)}</h3><p>{esc(p)}</p>'
                    f'<button class="pick" type="button" data-subject="{esc(subject)}" data-detail="{esc(h)}" aria-label="{esc(h)} için taslak hazırla">↗</button></li>')
    filters = ''
    if s.get('filters'):
        buttons = ''.join(f'<button type="button" data-filter="{i}" aria-pressed="false">{esc(h)}</button>' for i, (h, _, _) in enumerate(s['offers']))
        filters = f'<div class="filters reveal" role="group" aria-label="Örnek menü kategorisi"><button type="button" data-filter="all" aria-pressed="true">Tümü</button>{buttons}</div>'
    return ''.join(rows), filters


def _steps(s: dict) -> str:
    out = []
    for i, (tag, h, p) in enumerate(s['steps']):
        delay = f' d{i}' if i else ''
        out.append(f'<div class="step reveal{delay}"><span class="num">{i + 1:02d} / {esc(tag)}</span><h3>{esc(h)}</h3><p>{esc(p)}</p></div>')
    return ''.join(out)


def _form_extra(s: dict) -> str:
    out = f'<div class="field"><label for="f-day">{esc(s["day_label"])} (isteğe bağlı)</label><input id="f-day" name="day" type="date"></div>'
    if s.get('departure'):
        out += '<div class="field"><label for="f-departure">Çıkış günü (isteğe bağlı)</label><input id="f-departure" name="departure" type="date"></div>'
    if s.get('guests'):
        people = ''.join(f'<option>{x}</option>' for x in ('1 kişi', '2 kişi', '3 kişi', '4 kişi', '5 veya daha fazla'))
        out += f'<div class="field"><label for="f-guests">Kişi sayısı</label><select id="f-guests" name="guests">{people}</select></div>'
    else:
        out += '<div class="field"><label for="f-name">Adınız (isteğe bağlı)</label><input id="f-name" name="name" autocomplete="given-name" maxlength="100"></div>'
    return out


def _contact(s: dict) -> tuple[str, str]:
    if not s.get('phone'):
        return '', ''
    wa = 'https://wa.me/' + esc(s['phone'].replace('+', ''))
    whatsapp = f'<a id="whatsapp-link" data-base="{wa}" href="{wa}" target="_blank" rel="noopener noreferrer">WhatsApp’ta aç</a>'
    contact = (f'<div class="contact reveal d3"><span class="num">{esc(s["place"])}</span><a class="phone" href="tel:{esc(s["phone"])}">{esc(s["phone_display"])}</a>'
               '<p class="note">Numara paylaşılan işletme kaydından alınmıştır. Aramadan önce doğrulayın.</p></div>')
    return contact, whatsapp


def page(s: dict) -> str:
    """Render one site from a normalised spec."""
    labels = s['labels']
    offers, filters = _offers(s)
    contact, whatsapp = _contact(s)
    options = ''.join(f'<option>{esc(o)}</option>' for o in s['options'])
    steps_lead = f'<p class="lead reveal d1">{esc(s["steps_lead"])}</p>' if s.get('steps_lead') else ''
    config = json.dumps({'scenes': s['scenes'], 'transition': s['transition'], 'draftTitle': s['draft_title'],
                         'subjectLabel': s['field_short'], 'draftFooter': s['draft_footer']}, ensure_ascii=False).replace('</', '<\\/')
    classes = (
        f'align-{s["align"]}'
        + (' sans-display' if s['display'] in SANS_DISPLAY else '')
        + (' dense' if s.get('dense') else '')
        + (' rail-safe' if s.get('rail_safe') else '')
    )
    style = f"--deep:{s['deep']};--ink:{s['ink']};--accent:{s['accent']};--display:'{s['display']}';--body:'{s['body']}'"
    robots_meta = '<meta name="robots" content="noindex,nofollow,noarchive">' if s.get('noindex', True) else ''
    emergency_html = f'<p class="emergency-note reveal d2" role="note">{esc(s["emergency_note"])}</p>' if s.get('emergency_note') else ''
    is_sector = bool(s.get('butikai_cta_href'))
    if is_sector:
        nav_extra = f'<a href="../">Örnekler</a><a href="{esc(s["butikai_cta_href"])}">Teklif al</a>'
        mobile_top = f'<nav class="top-mobile" aria-label="Hızlı menü"><a href="../">Örnekler</a><a href="{esc(s["butikai_cta_href"])}">Teklif al</a></nav>'
        butikai_box = (
            f'<div class="butikai-cta reveal d3">'
            f'<span class="num">ButikAI · İşletmeniz için</span>'
            f'<p>Bu tasarımı beğendiniz mi? Kendi markanız, fotoğraflarınız ve içeriklerinizle işletmenize özel hazırlayalım.</p>'
            f'{arrow("İşletmenize uyarlayalım", s["butikai_cta_href"], " light")}'
            f'</div>'
        )
        foot_link = f'<a href="{esc(s["butikai_cta_href"])}">Benzerini işletmem için iste →</a>'
        dock_cta = arrow('Teklif al', s['butikai_cta_href'], ' light')
    else:
        nav_extra = ''
        mobile_top = '<nav class="top-mobile" aria-label="Hızlı menü"><a href="#hizmetler">Hizmetler</a></nav>'
        butikai_box = ''
        foot_link = ''
        dock_cta = arrow(s['top_cta'], '#talep', ' light')
    return f'''<!doctype html>
<html lang="tr" style="{esc(style)}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(s['title'])}</title><meta name="description" content="{esc(s['description'])}">
{robots_meta}<meta name="theme-color" content="{esc(s['deep'])}">
<meta property="og:title" content="{esc(s['title'])}"><meta property="og:description" content="{esc(s['description'])}"><meta property="og:type" content="website"><meta property="og:image" content="{esc(s['og_image'])}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Ccircle cx='32' cy='32' r='29' fill='%23111'/%3E%3Cpath d='M32 14v36M14 32h36' stroke='%23fff' stroke-width='3'/%3E%3C/svg%3E">
<link rel="preload" as="image" href="{esc(s['scenes'][0])}">
<link rel="stylesheet" href="../assets/fonts.css"><link rel="stylesheet" href="../assets/sectors/fonts.css"><link rel="stylesheet" href="../assets/cine.css">
<script>document.documentElement.classList.add('js')</script>
<script type="application/json" id="cine-config">{config}</script>
</head>
<body class="{classes}" data-transition="{esc(s['transition'])}">
<!-- {esc(s['comment'])} -->
<a class="skip" href="#icerik">İçeriğe geç</a>
<canvas id="stage" aria-hidden="true"></canvas>
<div class="scrim" aria-hidden="true"></div><div class="grain" aria-hidden="true"></div>
<div class="frame" aria-hidden="true"><i class="rail l"></i><i class="rail r"></i><i class="hline"></i><i class="progress"></i><i class="spark s1"></i><i class="spark s2"></i></div>
<header class="top">
<a class="brand" href="#baslangic">{s['brand_html']}</a>
<nav class="top-links" aria-label="Ana menü"><a href="#hizmetler">{esc(labels[1])}</a><a href="#atmosfer">{esc(labels[2])}</a>{nav_extra}{arrow(s['top_cta'], '#talep')}</nav>
{mobile_top}
</header>
<nav class="index" aria-label="Bölümler">{_index(labels)}</nav>
<p class="preview-note">{esc(s['preview_note'])}</p>
<main id="icerik">
<section class="chapter hero" id="baslangic" data-scene="0"><div class="inner split">
<div><p class="tag reveal">{esc(s['kicker'])}</p><h1 data-words>{rich(s['h1'])}</h1></div>
<div><p class="lead reveal d2">{esc(s['lead'])}</p><p class="cta reveal d3">{arrow(s['hero_cta'], '#hizmetler', ' light')}{arrow(s['top_cta'], '#talep')}</p></div>
</div></section>
<section class="chapter" id="hizmetler" data-scene="1"><div class="inner split">
<div><p class="tag reveal">{esc(labels[1])}</p><h2 data-words>{rich(s['offer_title'])}</h2><p class="lead reveal d2">{esc(s['offer_lead'])}</p>{filters}</div>
<div><ol class="offers">{offers}</ol><p class="small-note reveal">{esc(s['offer_note'])}</p></div>
</div></section>
<section class="chapter" id="atmosfer" data-scene="2"><div class="inner">
<p class="tag reveal">{esc(labels[2])}</p><h2 data-words>{rich(s['mood_title'])}</h2><p class="lead reveal d2">{esc(s['mood_lead'])}</p>
</div></section>
<section class="chapter" id="surec" data-scene="3"><div class="inner">
<p class="tag reveal">{esc(labels[3])}</p><h2 data-words>{rich(s['steps_title'])}</h2>{steps_lead}
<div class="steps"><div class="track"><div class="fill"></div></div>{_steps(s)}</div>
</div></section>
<section class="chapter request" id="talep" data-scene="4"><div class="inner">
<div><p class="tag reveal">{esc(labels[4])}</p><h2 data-words>{rich(s['close'])}</h2><p class="lead reveal d2">Konuyu ve tercihlerinizi seçin. Göndermeden önce taslağı burada görün.</p>{emergency_html}{contact}{butikai_box}</div>
<form class="panel reveal d1" id="request-form" novalidate>
<div class="fields">
<div class="field full"><label for="f-subject">{esc(s['field'])}</label><select id="f-subject" name="subject">{options}</select></div>
{_form_extra(s)}
<div class="field full"><label for="f-note">{esc(s['note_label'])} (isteğe bağlı)</label><textarea id="f-note" name="note" maxlength="600" placeholder="Kısa bir not yazabilirsiniz"></textarea></div>
</div>
<div class="form-foot"><p class="note">{esc(s['form_note'])}</p><button class="btn light" type="submit"><span class="label">Taslak hazırla</span> <span class="ar" aria-hidden="true">→</span></button></div>
<div class="draft" id="draft" hidden><label class="draft-label" for="draft-out">Hazırlanan taslak</label><textarea id="draft-out" readonly></textarea>
<div class="draft-actions"><button class="btn" type="button" id="copy-draft"><span class="label">Metni kopyala</span> <span class="ar" aria-hidden="true">⧉</span></button>{whatsapp}</div></div>
<p class="note" role="status" aria-live="polite" id="form-status" style="margin-top:12px"></p>
</form>
</div></section>
</main>
<footer>
<a class="foot-word" href="#baslangic">{s['brand_html']}</a>
<div class="foot-row"><span>{esc(s['footer_left'])}</span><span>{esc(s['footer_right'])}</span>{foot_link}</div>
<details><summary>Görsel kaynakları ve lisans</summary><p>{s['credits_html']} <a href="https://www.pexels.com/license/" target="_blank" rel="noopener noreferrer">Pexels lisansı</a>.</p></details>
</footer>
<nav class="dock" aria-label="Hızlı işlem"><span>{s['brand_html']}</span>{dock_cta}</nav>
<script src="../assets/cine.js" defer></script>
</body>
</html>
'''


def _overlay(slug: str) -> dict:
    return json.loads((PACKAGE / 'cine.json').read_text(encoding='utf-8'))['sites'][slug]


def render_salon(c: dict, credits: list[dict]) -> str:
    o = _overlay(c['slug'])
    brand_html = 'Sibel’<i>la</i>' if c['slug'] == 'sibel-la' else esc(c['brand'])
    own = sorted((x for x in credits if x['salon'] == c['slug']), key=lambda x: x['index'])
    assert len(own) == 5, f"{c['slug']}: run scripts/fetch_salon_media.py download"
    credits_html = ' · '.join(
        f'<a href="{esc(x["source"])}" target="_blank" rel="noopener noreferrer">{esc(x["photographer"])}</a>' for x in own)
    phone = c['phone']
    return page({
        'title': f"{c['brand']} | Kadıköy {c['category']}", 'description': c['intro'],
        'noindex': True,
        'og_image': f"https://butikai.online/ornekler/assets/salons/{c['slug']}-0-1280.jpg",
        'comment': 'Original review concept. User-provided business facts; all media are licensed representative stock.',
        'brand_html': brand_html, 'kicker': f"Kadıköy · {c['category']}", 'h1': o['h1'], 'lead': c['intro'],
        'hero_cta': 'Hizmetler', 'top_cta': 'Talep hazırla', 'labels': SALON_LABELS,
        'scenes': [f"../assets/salons/{c['slug']}-{x['index']}-1280.jpg" for x in own],
        'offer_title': 'Bakım için bir *başlangıç.*',
        'offer_lead': 'Önce ne aradığınızı konuşalım. Bir başlık seçin, talep notu hazırlansın.',
        'offers': [(x, SERVICE_NOTES.get(x, 'Ayrıntılar işletmeyle görüşmede netleşir.'), x) for x in c['services']],
        'offer_note': 'Bu bir tasarım önerisidir. Hizmet kapsamı, fiyat ve uygunluk işletmeyle ayrıca teyit edilir.',
        'mood_title': o['mood_title'], 'mood_lead': o['mood_lead'],
        'steps_title': 'Üç adımda *randevu.*', 'steps': SALON_STEPS,
        'close': flat(c['closing']), 'field': 'Hangi konuda görüşmek istersiniz?', 'field_short': 'Konu', 'options': c['services'],
        'day_label': 'Tercih ettiğiniz gün', 'note_label': 'Eklemek istediğiniz not',
        'form_note': 'Bu önizleme bilgileri kaydetmez ve mesaj göndermez. Kesin randevu oluşturulmaz.',
        'draft_title': f"{c['brand']} için randevu talebi taslağı",
        'draft_footer': 'Bu bir önizleme taslağıdır. Gönderilmedi; randevu kesinleşmedi.',
        'phone': phone, 'phone_display': f'{phone[:3]} {phone[3:6]} {phone[6:9]} {phone[9:11]} {phone[11:]}', 'place': 'Kadıköy, İstanbul',
        'preview_note': 'ButikAI tasarım önizlemesi · İşletmenin resmî sitesi değildir',
        'footer_left': c['name'], 'footer_right': 'İşletme onayı bekleyen önizleme · Görseller temsilîdir',
        'credits_html': 'Pexels: ' + credits_html + '.', **{k: o[k] for k in STYLE_KEYS}, **{k: o[k] for k in OPTIONAL_KEYS if k in o},
    })


def render_sector(c: dict, credits: list[dict]) -> str:
    slug = c['slug']
    o = _overlay(slug)
    sources = ' · '.join(f'<a href="{esc(p["source"])}" target="_blank" rel="noopener noreferrer">{esc(p["photographer"])}</a>' for p in credits if p['sector'] == slug)
    options = c['options']
    brand = c.get('brand', c['category'])
    return page({
        'title': f"{brand} — {c['category']} | ButikAI Örnek Site", 'description': c['lead'],
        'noindex': False,
        'og_image': f"https://butikai.online/ornekler/assets/sectors/{slug}-0-1280.jpg",
        'butikai_cta_href': f'/contact?demo=sektor-{slug}',
        'comment': f"Fictional sector demo ({brand}). Transition {o['transition']}. No real business is represented.",
        'brand_html': esc(brand), 'kicker': f"{c['category']} · Örnek tasarım", 'h1': o['h1'], 'lead': c['lead'],
        'hero_cta': c['action'], 'top_cta': c.get('top_cta', 'Taslak hazırla'), 'labels': o['labels'],
        'scenes': [f'../assets/sectors/{slug}-{i}-1280.jpg' for i in (0, 1, 2, 3, 0)],
        'offer_title': flat(c['offer_title']), 'offer_lead': c['offer_lead'],
        'offers': [(h, p, h if h in options else options[0]) for h, p in c['offers']], 'filters': slug == 'restoran',
        'offer_note': 'Başlıklar örnektir; gerçek işletme bilgileriyle tamamlanır.',
        'mood_title': o['mood_title'], 'mood_lead': o['mood_lead'],
        'steps_title': c['story_title'], 'steps_lead': c['story_lead'],
        'steps': [(f'Sahne {i + 1}', h, p) for i, (h, p) in enumerate(c['chapters'])],
        'close': flat(c['close']), 'field': c['field'], 'field_short': c.get('field_short', 'Konu'), 'options': options,
        'emergency_note': c.get('emergency_note', ''),
        'day_label': 'Giriş günü' if slug == 'butik-otel' else 'Tercih ettiğiniz gün', 'departure': slug == 'butik-otel',
        'guests': c['kind'] == 'place' and slug != 'pilates',
        'note_label': 'Proje fikriniz' if slug == 'mimarlik' else 'Eklemek istediğiniz not',
        'form_note': c['note'],
        'draft_title': f"{brand} için görüşme taslağı",
        'draft_footer': 'Bu bir demo taslağıdır. Gönderilmedi; randevu veya rezervasyon kesinleşmedi.',
        'preview_note': 'ButikAI sektör demosu · Kurgu işletme',
        'footer_left': 'ButikAI tarafından hazırlanmış kurgu sektör demosu', 'footer_right': 'Görseller temsilîdir',
        'credits_html': 'Pexels: ' + sources + '. Bu fotoğraflar gerçek işletme veya portfolyo referansı değildir.',
        **{k: o[k] for k in STYLE_KEYS}, **{k: o[k] for k in OPTIONAL_KEYS if k in o},
    })
