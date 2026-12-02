import base64
import hashlib
from html import escape
from io import BytesIO
from typing import Literal
from zipfile import ZIP_DEFLATED, ZipFile

from backend.demo_interaction import SCRIPT
from backend.demo_ui import CSS, artwork

DemoTemplate = Literal["restaurant", "barber", "beauty", "dental", "veterinary", "wholesale", "clinic", "generic"]
TEMPLATES: dict[DemoTemplate, tuple[str, str, str]] = {
    "restaurant": ("Dijital menü", "Örnek menü başlıkları", "#173bb7"),
    "barber": ("Berber hizmetleri", "Örnek bakım seçenekleri", "#18323d"),
    "beauty": ("Güzellik hizmetleri", "Örnek uygulama seçenekleri", "#563249"),
    "dental": ("Diş kliniği", "Örnek randevu seçenekleri", "#14675e"),
    "veterinary": ("Veteriner kliniği", "Örnek talep seçenekleri", "#63541e"),
    "wholesale": ("Toptan ticaret", "Örnek görüşme seçenekleri", "#244080"),
    "clinic": ("Klinik", "Örnek görüşme seçenekleri", "#315980"),
    "generic": ("Hizmetler ve iletişim", "Örnek hizmet seçenekleri", "#1f4d5c"),
}
CONTENT = {
    "dental": ("İlk adım, size uygun bir zaman.", "Kliniğe ulaşın, görüşme talebinizi birkaç adımda bırakın.",
               ("Ön görüşme", "Kontrol talebi", "Bilgi danışma"),
               ("İhtiyacınızı kliniğe iletmek için örnek bir ilk görüşme talebi.", "Takip görüşmesi için uygun zaman seçimi.", "Hizmetler hakkında klinikten bilgi alma talebi."), "Görüşme talebi oluştur"),
    "veterinary": ("Küçük dostunuza ayrılan zaman.", "İhtiyacınızı kliniğe iletin; görüşmeniz için uygun zamanı birlikte belirleyin.",
                   ("Muayene talebi", "Kontrol talebi", "Bilgi alma"),
                   ("Kliniğe ulaşmak için örnek muayene talebi.", "Takip görüşmesi için planlama adımı.", "Hizmet ve uygunluk hakkında bilgi isteme."), "Görüşme talebi oluştur"),
    "wholesale": ("İşinizin akışını kolaylaştıralım.", "Ürün bilgisi, teklif görüşmesi ve sipariş takibi için tek bir iletişim akışı.",
                  ("Ürün bilgisi", "Teklif görüşmesi", "Sipariş takibi"),
                  ("Aradığınız ürün grubuyla ilgili bilgi talebinizi bırakın.", "Kapsamı birlikte netleştirmek için görüşme planlayın.", "Mevcut siparişinizle ilgili görüşme talebi oluşturun."), "Görüşme planla"),
    "clinic": ("Kolay iletişim. Size ayrılan zaman.", "Görüşme talebinizi oluşturun; uygun zamanı klinikle birlikte planlayın.",
               ("İlk görüşme", "Kontrol randevusu", "Bilgi talebi"),
               ("İlk görüşmeniz için örnek bir talep akışı.", "Takip görüşmesi için uygun zaman seçimi.", "Kliniğin hizmetlerini öğrenmek için bilgi talebi."), "Görüşme talebi oluştur"),
    "generic": ("İhtiyacınıza birlikte bir yol bulalım.", "Hizmetleri keşfedin, talebinizi iletin, görüşmenizi kolayca planlayın.",
                ("Tanışma görüşmesi", "Hizmet danışma", "Destek talebi"),
                ("İhtiyacınızı birlikte netleştirmek için ilk görüşme.", "Hizmetler hakkında örnek bilgi alma akışı.", "Konunuzu doğru kişiye ulaştıracak ilk adım."), "Görüşme planla"),
}
CONTENT.update({
    "restaurant": ("Güzel bir sofraya yer açın.", "Menüyü keşfedin, bir gün seçin, aynı masada buluşalım.",
                   ("Öğle buluşması", "Akşam yemeği", "Özel buluşma"),
                   ("Günün temposuna küçük bir ara. Mevsimin lezzetlerine ayrılan bir masa.",
                    "Birlikte geçirilen akşamlar için sakin, özenli bir sofra.",
                    "Kutlamalarınızı birlikte planlayalım. Önce talebinizi bırakın."), "Masa talebi oluştur"),
    "barber": ("İyi bir kesim. Kendinize ait bir stil.", "Size ayrılmış bir saat, özenle düşünülmüş bir bakım deneyimi.",
               ("Saç kesimi", "Sakal tasarımı", "Saç ve sakal bakımı"),
               ("Tarzınıza göre şekillenen bir kesim için randevu akışını deneyin.",
                "Yüz hatlarına uygun, temiz çizgiler için örnek hizmet seçimi.",
                "Kendinize biraz daha zaman ayırın; tek taleple bakım planlayın."), "Randevu talebi oluştur"),
    "beauty": ("Biraz yavaşlayın. Bu zaman sizin.", "Kendinize iyi gelen bakımı keşfedin, size uygun zamanı seçin.",
               ("Cilt bakımı", "El ve tırnak bakımı", "Bakım danışmanlığı"),
               ("Cildinizin ihtiyaçları üzerine bir görüşmeyle başlayan bakım deneyimi.",
                "Gündelik küçük ayrıntılara ayrılan özenli bir mola.",
                    "Size uygun bakımı birlikte belirlemek için ilk adım."), "Randevu talebi oluştur"),
})


def demo_csp() -> str:
    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    return ("sandbox allow-scripts; default-src 'none'; style-src 'unsafe-inline'; "
            f"script-src 'sha256-{digest}'; connect-src 'none'; form-action 'none'; base-uri 'none'")


def restaurant_menu() -> str:
    dishes = (("Başlangıç", "Mevsim tabağı", "Renkli sebzeler, taze otlar ve hafif bir sos."),
              ("Başlangıç", "Günün çorbası", "Mevsime göre değişen, sıcacık bir başlangıç."),
              ("Ana yemek", "Fırın sebze", "Fırından çıkan sebzeler ve aromatik otlar."),
              ("Ana yemek", "Şefin makarnası", "Özenli bir sosla tamamlanan örnek tabak."),
              ("Tatlı", "Limonlu tatlı", "Yemeğin sonuna ferah bir dokunuş."),
              ("Tatlı", "Kahve eşliği", "Küçük bir tatlı ve uzun bir sohbet."))
    filters = '<button type="button" class="slot" data-menu-filter="all" aria-pressed="true">Tümü</button>'
    filters += "".join(f'<button type="button" class="slot" data-menu-filter="{g}" aria-pressed="false">{g}</button>'
                       for g in ("Başlangıç", "Ana yemek", "Tatlı"))
    rows = "".join(f'<div class="service" data-menu-group="{g}"><small>{g}</small><h3>{n}</h3><p>{d}</p>'
                   '<small>Örnek içerik · Fiyat işletmeden alınır</small></div>' for g, n, d in dishes)
    return ('<section class="section" id="menu"><div class="section-head"><div><h2>Sofrada neler var?</h2>'
            '<p>Kategoriler arasında gezerek dijital menüyü deneyin.</p></div><p class="fine">Örnek menüdür; '
            'ürün, içerik ve alerjen bilgileri işletmeden teyit edilir.</p></div>'
            f'<div class="slots" role="group" aria-label="Menü kategorileri">{filters}</div>'
            f'<div class="services">{rows}</div></section>')


def render_demo(name: str, city: str, template: DemoTemplate) -> str:
    heading, intro, services, descriptions, action = CONTENT[template]
    safe_name, safe_city = escape(name[:160], quote=True), escape(city[:100], quote=True)
    cards = "".join(
        f'<div class="service"><small>Örnek hizmet</small><h3>{service}</h3><p>{description}</p>'
        f'<button class="btn alt" type="button" data-service="{service}">Saat seç</button></div>'
        for service, description in zip(services, descriptions, strict=True))
    options = "".join(f'<option>{service}</option>' for service in services)
    return f'''<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{safe_name} | {TEMPLATES[template][0]}</title><meta name="robots" content="noindex">
<meta name="description" content="{safe_name} için etkileşimli hizmet ve randevu taslağı.">
<meta http-equiv="Content-Security-Policy" content="{demo_csp().replace('sandbox allow-scripts; ', '')}"><style>{CSS}</style></head>
<body class="{template}"><a class="skip" href="#icerik">İçeriğe geç</a>
<p class="demo-note">Etkileşimli demo · Hizmetler örnektir. Gerçek randevu veya WhatsApp mesajı oluşturulmaz.</p>
<header class="shell"><div class="topbar"><a class="brand" href="#">{safe_name}<span>{safe_city}</span></a>
<div class="nav" role="navigation" aria-label="Ana gezinme"><a href="#hizmetler">Hizmetler</a><a href="#whatsapp">WhatsApp akışı</a><a class="nav-book" href="#booking">Randevu</a></div></div>
<div class="hero"><div class="hero-copy"><p class="location">{safe_city}</p><h1>{heading}</h1><p class="intro">{intro}</p>
<div class="cta"><a class="btn" href="#booking">{action}</a><a class="btn alt" href="#hizmetler">Hizmetleri keşfet</a></div>
<p class="fine">{safe_name} için hazırlanmış örnek tasarım. İçerik işletmeyle birlikte özelleştirilir.</p></div>{artwork(template)}</div></header>
<main id="icerik" class="shell">{restaurant_menu() if template == 'restaurant' else ''}<section class="section" id="hizmetler"><div class="section-head"><div><h2>Size ayrılan zaman.</h2><p>İhtiyacınıza uygun hizmeti seçin; sonraki adımı birlikte planlayalım.</p></div><p class="fine">Aşağıdaki hizmet ve açıklamalar örnektir; işletmenin gerçek hizmet listesi değildir.</p></div><div class="services">{cards}</div></section>
<section class="section" id="booking"><div class="booking-layout"><div><h2>Planınız birkaç adımda hazır.</h2><p>Hizmet, gün ve saat seçerek örnek bir talep oluşturun.</p><ol class="flow-list"><li><strong>Hizmetinizi seçin</strong><p>Talebiniz doğru hizmetle eşleşsin.</p></li><li><strong>Size uygun zamanı bulun</strong><p>Alınan saat bu demo oturumunda tekrar seçilemez.</p></li><li><strong>Talebinizi kontrol edin</strong><p>İşletme ekranından görün ve isterseniz iptal edin.</p></li></ol><p class="fine">Takvim örnek saatler içerir; gerçek işletmenin müsaitlik takvimi değildir. Örnek bilgi kullanın; sayfa yenilendiğinde kayıtlar silinir.</p></div>
<div class="booking-panel"><label class="field">Hizmet<select id="service">{options}</select></label><label class="field">Gün<input id="date" type="date" required></label><p class="field-label" id="slot-label">Uygun saatler</p><div class="slots" id="slots" role="group" aria-labelledby="slot-label"></div><div class="field-pair"><label class="field">Adınız<input id="client-name" maxlength="80" minlength="2" autocomplete="off" placeholder="Örnek: Deniz" required></label><label class="field">Telefon<input id="client-phone" type="tel" maxlength="22" autocomplete="off" placeholder="0555 000 00 00" required></label></div><button id="book" class="btn" type="button">Örnek talebi oluştur</button><p class="status" id="booking-status" role="status" aria-live="polite"></p></div></div></section>
<section class="section" id="whatsapp"><div class="booking-layout"><div><h2>WhatsApp'ta başlayan bir randevu.</h2><p>Müşterinin talebinden saat seçimine, iletişim bilgisinden onaya kadar konuşmanın tamamını deneyin.</p><p class="fine">Bu alan WhatsApp konuşmasını canlandırır. Gerçek mesaj almaz veya göndermez. Canlı kullanım, işletmenin WhatsApp Business API ve takvim bağlantısı yapılandırıldığında açılır.</p><button type="button" class="btn alt" id="chat-reset">Yeni konuşma</button></div><div class="chat-shell"><div class="chat-head"><strong>{safe_name}</strong><small>WhatsApp randevu asistanı · örnek konuşma</small></div><div id="messages" class="messages" role="log" aria-live="polite" aria-label="Örnek WhatsApp konuşması"></div><div id="chat-actions" class="chat-actions"></div><div id="chat-entry" class="chat-actions" hidden><label class="field">Yanıtınız<input id="chat-input" maxlength="80" autocomplete="off"></label><button id="chat-send" type="button">Yanıtı ekle</button></div></div></div></section>
<section class="section" id="isletme"><div class="section-head"><div><h2>İşletme ekranı</h2><p>Form ve konuşmadan gelen örnek talepler aynı listede.</p></div><p><span id="appointment-count">0</span> aktif örnek talep</p></div><div id="appointments" aria-live="polite"></div><button id="reset-demo" type="button" class="btn quiet">Demoyu sıfırla</button></section>
<section class="section"><div class="contact-strip"><div><h2>Sizin işletmenize uyarlayalım.</h2><p>Gerçek hizmetler, müsait saatler ve iletişim bilgileriyle bu deneyim size özel hale gelir.</p></div><a class="btn" href="#whatsapp">Akışı dene</a></div></section></main>
<footer class="footer shell"><div class="footer-inner"><strong>{safe_name}</strong><p>İşletme demo taslağı · {safe_city}. Görseller dekoratif çizimlerdir. Örnek bilgiler gerçek işletme beyanı değildir. Harici servis bağlantısı içermez.</p></div></footer>
<script type="text/javascript">{SCRIPT}</script></body></html>'''


def zip_demo(html: str) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("index.html", html)
    return buffer.getvalue()
