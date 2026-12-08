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

---

## SECTOR-DEMOS-02 (8 Aralık 2026)

Kapsam: 3 yeni kurgu sektör demosu — `sektor-kuafor-guzellik` (*İpek & Dal*), `sektor-veteriner` (*Çayır Pati*) ve `sektor-klinik` (*Sakin İz*) — mevcut `sectors.json` / `cine.json` / `build_cine_sites.py` zinciri üzerinden üretildi, `public-site/public/ornekler/` altına aktarıldı; `/ornekler` galerisi 9 karta, `sitemap.xml` 9 indekslenebilir sektör demosuna güncellendi (10 salon `noindex` kaldı, ana sayfa vitrini 6 kart kaldı). `backend/` klasörüne dokunulmadı.

### Sonuç

**Yerel kabul geçti, dağıtım bekliyor.** Push, canlı dağıtım ve müşteriye gönderim yapılmadı.

### Gerçek doğrulamalar

| Kontrol | Sonuç |
| --- | --- |
| Statik üretim ve idempotentlik | `scripts/build_client_sites.py` iki kez koşuldu (10 salon + 9 sektör = 19 tasarım), `scripts/export_examples.py` 19 sayfa + 213 varlık aktardı; mevcut 6 sektör + 10 salon klasörü için `git diff --stat` tamamen boş |
| Medya ve telif | `scripts/fetch_sector_media.py` + `client-sites/sector-media.json`: 12 benzersiz Pexels görseli (Faz 2'de `3992875`, `9335961`, `6816836` ile 3 sahne güncellendi); 74 mevcut ID ile 0 çakışma; `credits.json` toplam 36 kayıt |
| 19 sayfa tarayıcı kabulü | `node tests/cine-sites-browser.mjs` (`scripts/serve_client_sites.py` üzerinde): **19 sayfa, 114 ekran ölçümü (6 boyut: 1440×900, 1024×768, 820×1180, 768×1024, 390×844, 320×720), 19 sahne akışı, 19 form + `<script>` metin testi, 19 reduced-motion, 10 klavye odak adımı, 882 kontrol, 0 JS hatası, 0 dış istek** |
| Ray / hero kesişim ölçümü | Yeni 3 sayfada kapsamlı `.rail-safe` sınıfıyla (mevcut 16 sayfa etkilenmeden) 1440×900, 1024×768 ve 820×1180'de kesişim **0**: `kuafor-guzellik` (53px / 42px / gizli), `veteriner` (53px / 42px / gizli), `klinik` (261px / 134px / gizli) |
| Yasak terim taraması | 3 yeni sayfada `₺`, `%`, `fiyat`, `ücret`, `indirim`, `kampanya`, `garanti`, `bedava`, `yüzde` görünür metinde 0 eşleşme |
| `public-site` E2E kabulü | `node public-site/tests/home-cine-browser.mjs` (standalone Next.js sunucu, `127.0.0.1:3099`): **82 kontrol, 0 hata, 0 dış istek**; `/ornekler` 9 kart + tüm görseller yüklü; sektörler indekslenebilir, salonlar `noindex` |
| Kod/derleme kontrolleri | `ruff check` (3 Python betiği) temiz; `node --check` (2 test betiği) temiz; `npm --prefix public-site run lint` 0 hata/uyarı; `npx tsc --noEmit` 0 hata; `npm --prefix public-site run build` EXIT 0 (25/25 statik sayfa); `git diff --check` temiz |
