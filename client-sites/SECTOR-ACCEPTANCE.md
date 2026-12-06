# Sektör demoları kabul raporu

6 Aralık 2026. Kapsam: `client-sites/public/sektor-*` altındaki altı kurgu sektör
demosu (diş kliniği, kafe, restoran, butik otel, pilates, mimarlık) ve 16 tasarımlı
koleksiyon sayfası. Tasarım kararları: `design/SECTOR-BRIEF.md`.

## Sonuç

Yerel kabul geçti. Yayın, Vercel dağıtımı ve müşteriye gönderim yapılmadı.
Fiziksel telefon testi ve gerçek işletme onayı yok.

## Gerçek doğrulamalar

| Kontrol | Sonuç |
| --- | --- |
| Statik üretim | `scripts/build_client_sites.py` 10 salon + 6 sektör + koleksiyon üretti; ikinci koşuda izlenen dosyalarda fark yok |
| Tam tarayıcı koşusu | `node tests/sector-sites-browser.mjs`: 285 kontrol, 6 sayfa, JS hatası 0, dış istek 0 |
| Ekran boyutları | 1440×900, 1024×768, 820×1180, 768×1024, 390×844, 320×720; 36 ölçüm: tek h1, yatay taşma yok, görünür görseller yüklü, moment bağlandı, ana eylem görünür ve ≥44px |
| Formlar | 6 sayfada seçilen konu forma geçti, yerel taslak üretildi, `<script>` notu metin olarak kaldı |
| Otel tarih aralığı | Çıkış < giriş reddedildi; düzeltilen aralık "12 Ocak 2027" taslağı üretti |
| Hareket / reduced-motion | 6 sayfada moment çalıştı; reduced-motion'da animasyon kapalı, içerik görünür |
| Statik kontroller | Ruff (iki build betiği), `node --check`, `git diff --check` temiz |

## Bu turda düzeltilen hata

Otel formunda ilk hatalı denemede `setCustomValidity` hatası kalıyor ve hiç
temizlenmiyordu. Tarayıcı submit olayından önce yerel doğrulama yaptığı için,
kullanıcı çıkış tarihini düzeltse bile form bir daha gönderilemiyordu. Aralık
kontrolü `checkRange()` içine alındı, alanlar değişince yeniden hesaplanıyor ve
doğrulama `noValidate` ile submit işleyicisindeki `reportValidity()` üzerinden
yapılıyor.

## Test altyapısı notu

Testler `scripts/serve_client_sites.py` sunucusuyla koşulmalıdır. Python
`http.server` ile koşuda ilk yüklemede büyük hero fotoğrafı ara sıra bozuk geldi
(`naturalWidth 0`); proje sunucusunda bu görülmedi. Test artık görünür görsellerin
yüklenmesini en fazla 8 saniye bekliyor ve eksik dosya adlarını hata mesajında
gösteriyor.

## Açık kalanlar

- Taste görünüm denetimi sektör demoları için ayrıca koşulmadı.
- Gerçek işletme geldiğinde `sectors.json` içindeki `needs` alanındaki materyaller gerekir.
- Atlas şirket hafızasına aktarım SSH anahtarı nedeniyle kuyrukta.
