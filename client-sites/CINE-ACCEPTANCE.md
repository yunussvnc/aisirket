# Sinematik önizlemeler kabul raporu

6 Aralık 2026. Kapsam: koleksiyondaki 16 sayfa. Bunlar 10 Kadıköy salon önizlemesi
ve 6 kurgu sektör demosudur. Tüm sayfalar ortak sinematik motora taşındı. Bu rapor,
`ACCEPTANCE.md` ve `SECTOR-ACCEPTANCE.md` içindeki eski düzen kabullerinin yerine
geçer. O iki dosya geçmiş kaydı olarak kalır.

Patron isteği: "sitenin ayısını istemiyorum bu mantık olsun özgünlük anmasyon
hareket geçişleri". Örnek sayfa onaylandıktan sonra gelen talimat: "Tamam hoşuma
gitti uyarla". Pear (pear.no) kopyalanmadı. Referans alınan şey mantığıdır:
tek bir sahne, sahneler arası geçiş, odak çekme ve sabit ince çerçeve.

## Sonuç

Yerel kabul geçti. Yayın, Vercel dağıtımı ve müşteriye gönderim yapılmadı.
Fiziksel telefon testi yapılmadı, işletme onayı yok.

## Yapı

| Parça | Görev |
| --- | --- |
| `public/assets/cine.css` | Sabit sahne, çerçeve, bölüm göstergesi, bölümler, form, mobil alt çubuk, reduced-motion |
| `public/assets/cine.js` | Canvas sahneleri, 9 geçiş maskesi, odak çekme, kelime kelime başlık, okuma çizgisi, yerel form taslağı |
| `cine.json` | Site başına geçiş, palet, font, hizalama, sahne fotoğrafları ve atmosfer metni |
| `scripts/build_cine_sites.py` | Ortak şablon. `build_client_sites.py` ve `build_sector_sites.py` bunu çağırır |

İşletme bilgileri `clients.json` ve `sectors.json` dosyalarında kaldı. Sitelere
yeni hizmet, adres, saat veya fiyat eklenmedi. Hizmet açıklamaları tarafsız yazıldı;
ayrıntıların işletmeyle görüşmede netleşeceği belirtiliyor.

## Site başına geçiş

| Geçiş | Siteler |
| --- | --- |
| silk / silk-r: çapraz ipek bant | Sibel’la, Elisa World |
| rise: buhar gibi yükselen dalga | Kozyatağı, Calista, Kafe |
| pour: yukarıdan dökülen dalga | Blue white, Restoran |
| sweep: ışık süpürmesi | Catmosfer, Diş kliniği |
| iris: merkezden açılan daire | Lune, Pilates |
| blinds: sırayla açılan panjur | ASİA, Butik otel |
| tiles: ölçülü karo dizilimi | Trend beauty, Mimarlık |
| veil: köşeden kalkan peçe | Lavinia |

Her sitenin açılış fotoğrafı farklıdır.

## Gerçek doğrulamalar

| Kontrol | Sonuç |
| --- | --- |
| Statik üretim | `scripts/build_client_sites.py` 16 sayfa ve koleksiyonu üretti; Ruff temiz, `node --check` temiz |
| Tarayıcı koşusu | `node tests/cine-sites-browser.mjs`: 639 kontrol, 16 sayfa, JS hatası 0, dış istek 0 |
| Ekran boyutları | 1440×900, 1024×768, 768×1024, 390×844, 320×720. 80 ölçümde: canvas boyandı, tek h1, yatay taşma yok, başlık ilk ekranda, ana eylem görünür ve ≥44px |
| Sahne akışı | Her sayfada bölümler 1→4 sahneyi sırayla açtı. Bölüm göstergesi izledi, geçiş sırasında odak bulanıklığı uygulandı, adım çizgisi doldu |
| Formlar | 16 sayfada: seçilen başlık forma geçti, yerel taslak üretildi, `<script>` notu metin olarak kaldı. Salonlarda WhatsApp bağlantısı taslağı taşıdı |
| Otel tarih aralığı | Çıkış < giriş reddedildi; düzeltilen aralık "12 Ocak 2027" taslağını üretti |
| Restoran menü filtresi | Tek kategori ve "Tümü" çalıştı |
| Reduced-motion | 16 sayfada bulanıklık yok, metin görünür, kelime animasyonu yok, taşma yok |
| Klavye | İlk 10 Tab adımında odak görünür ve çerçeveli |
| Görsel kontrol | Masaüstü, geçiş anı ve mobil ekran görüntüleri incelendi (`review/shots/cine-*`) |

## Bu turda düzeltilenler

- Mobilde ikinci sahnenin geçişi ilk ekranda başlıyordu. Geçiş artık sonraki bölüm ekrana girince başlıyor.
- Kaydırma sırasında içerik üst menüyle çakışıyordu. Sayfa kaydırılınca üst menüye buzlu bir zemin geliyor.
- Açık renk fotoğraflarda okunurluk düşüktü. Altı sitede `dense` perde koyulaştırıldı.
- Bölüm göstergesi düğmelerinde odak çerçevesi kayboluyordu. Açık kural eklendi.
- Üç salonun açılış fotoğrafı aynıydı. Her siteye ayrı açılış sahnesi verildi.

## Kaldırılanlar

- `tests/sector-sites-browser.mjs` ve `tests/client-sites-browser.mjs` eski DOM'u
  (ScrollCraft videosu, eski moment bileşenleri) test ediyordu. Yerlerini
  `tests/cine-sites-browser.mjs` aldı.
- Salon sayfalarındaki kaydırmalı video kaldırıldı; sahneler fotoğraflardan oluşuyor.
  Koleksiyon sayfası hâlâ `site.css`, `site.js` ve `scrollcraft.css` kullanıyor.
  `sector-sites.*`, `sector-moments/` ve videolar artık hiçbir sayfada kullanılmıyor;
  sonraki temizlikte silinebilir.

## Açık kalanlar

- Fotoğraf havuzu sınırlı (16 salon fotoğrafı). İç sahnelerde aynı kareler farklı
  sitelerde tekrar ediyor. Gerçek kusursuzluk için her işletmeye tek ışıkta, tek tonda
  çekilmiş veya üretilmiş görseller gerekir.
- butikai.online (public-site/) bu turda güncellenmedi.
- Taste görünüm denetimi bu yeni düzen için koşulmadı.
