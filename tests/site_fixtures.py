"""Site analizi testleri için sabit HTML sayfaları (gerçek ağ yok)."""

GOOD = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<title>Güzel Berber Kadıköy | Saç ve Sakal</title>
<meta name="description" content="Kadıköy'de saç kesimi, sakal tıraşı ve bakım hizmetleri. Randevu için bizi arayın veya WhatsApp'tan yazın.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:title" content="Güzel Berber"><meta property="og:description" content="Saç ve sakal">
<meta property="og:image" content="/og.jpg"><meta property="og:site_name" content="Güzel Berber">
<link rel="canonical" href="https://guzelberber.example/"><link rel="icon" href="/favicon.ico">
<link rel="stylesheet" href="/s.css">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"BarberShop","name":"Güzel Berber",
"telephone":"+90 532 123 45 67","address":{"@type":"PostalAddress","streetAddress":"Moda Cad. No: 5","addressLocality":"Kadıköy"},
"openingHours":"Mo-Sa 09:00-20:00"}</script>
</head><body>
<header><img src="/logo.png" alt="Güzel Berber logosu"><h1>Güzel Berber</h1></header>
<main>
<h2>Saç Kesimi</h2><h2>Sakal Tıraşı</h2><h3>Cilt Bakımı</h3><h2>İletişim</h2>
<p>Çalışma saatleri: Pazartesi-Cumartesi 09:00 - 20:00</p>
<address>Moda Cad. No: 5, Kadıköy / İstanbul</address>
<a href="tel:+905321231234">Bizi arayın: 0532 123 12 34</a>
<a href="mailto:info@guzelberber.example">info@guzelberber.example</a>
<a href="https://wa.me/905321231234">WhatsApp</a>
<a href="/randevu">Randevu al</a>
<a href="https://www.instagram.com/guzelberber">Instagram</a>
<a href="https://www.facebook.com/sharer/sharer.php?u=x">Paylaş</a>
<iframe src="https://www.google.com/maps/embed?pb=abc"></iframe>
<img src="/a.jpg" alt="Salon">
</main></body></html>"""

POOR = """<html><head><title>Anasayfa</title></head>
<body bgcolor="#ffffff"><center><font face="Arial" size="3">Hoş geldiniz</font></center>
<table width="100%" cellpadding="0" cellspacing="0"><tr><td><table><tr><td>
<img src="resim1.jpg"><img src="resim2.jpg" alt="x"><img src="resim3.jpg">
<marquee>Kampanya!</marquee><h2>Hizmetlerimiz</h2><h2>Saç Boyama</h2>
</td></tr></table></td></tr></table></body></html>"""

JS_ONLY = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>Kafe Mavi - Sipariş ve Menü</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body><div id="root"></div><noscript>Bu uygulamayı çalıştırmak için JavaScript gereklidir.</noscript>
<script src="/static/bundle.js"></script></body></html>"""

MALICIOUS = """<!doctype html><html lang="tr"><head>
<title>Kötü &lt;script&gt;alert(1)&lt;/script&gt; Berber ‮terse‬</title>
<meta name="description" content="&quot;&gt;&lt;img src=x onerror=alert(2)&gt;">
<meta name="viewport" content="width=device-width"></head><body onload="alert(3)">
<h1 onclick="alert(4)"><script>alert(5)</script>Kötü Berber &lt;/h1&gt;&lt;script&gt;alert(6)&lt;/script&gt;</h1>
<h2>"><img src=x onerror=alert(7)></h2><h2>javascript:alert(8)</h2>
<a href="javascript:alert(9)">Ara</a><a href="tel:javascript:alert(10)">tel</a>
<a href="https://wa.me/905321231234">wa</a><a href="whatsapp://send?phone=905551112233&text=x">wa2</a>
<a href="mailto:a@b.com?subject=<script>">mail</a>
<a href="https://instagram.com/x&quot;onmouseover=&quot;alert(11)">ig</a>
<a href="data:text/html,<script>alert(12)</script>">d</a>
<img src="x" onerror="alert(13)">
<p>Tel: 0532 123 45 67 ‮ e-posta: bilgi@kotu.example</p>
</body></html>"""
