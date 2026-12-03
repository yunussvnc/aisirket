# SOCIAL-MEDIA-01 — ButikAI içerik stüdyosu ve otomatik DM

## Canlı kabul

447de34, CI47142896015 ile 776 test+155 alt kontrol, Ruff/mypy49,
standart/ARM64 panel ve tüm bileşen tarayıcıları, Nginx medya izolasyonu ve
üretim provası geçti. İmzalı paket Oracle'a yedekli kuruldu. DB0024, servis
restart0, eski DB/imaj ve root-only social-before-20261203T160009Z yedeği saklı.
Sosyal sekmesi özel panelde açık; yeni AI DM açık (limit25), onaylı içerik yayını
açık; satış e-postaları kapalı. İlk görselin gerçek yayını somut kullanıcı onayıyla
yapıldı: https://www.instagram.com/p/DgfhA2Ylu8e/ ; Meta caption eşleşmesi doğru.
Gerçek AI DM yanıtı ve gerçek Reels yayını henüz kabul edilmedi. Yeni DM testi
kullanıcıdan istendi. Ek dahili model probe'u kotayı/maliyeti etkileyebileceği için
otomatik onayda durdu;500çıktı/3000rezervasyon tekNIM onayı bekliyor, çalışmadı.

Patron kapsamı: Instagram test yanıtını gördüğünü doğruladı; sistemi, gönderi
paylaşımı/düzenleme/içerik yönetimini açmamızı istedi. Asenkron cevapları:
"Yapay zekâ otomatik yanıtlasın" ve "butikai.app; web sitesi, WhatsApp randevu
otomasyonu, işletmelere AI desteği" konuları. Genel satış e-postası gönderim
izni bu kapsamda değiştirilmez. Yayımlanmış açıklama düzenleme Meta API'sinde
yok; taslaklar düzenlenir, canlı içerik Instagram bağlantısıyla açılır.

## Kabul kriterleri

1. Ayrı Sosyal Medya sekmesi, görsel/Reels yüklemesi, özel önizleme, kalıcı
   taslak ve taslak düzenleme, ileri zamanlama, açık içerik onayı ve iptal.
2. Tekil create-container / işlem kontrolü / media-publish durum makinesi.
   Ağ çağrısından önce creating/publishing kalıcı; belirsizlikte tekrar yok.
3. Yalnız kullanıcıya ait medya. Görseller decoder'da doğrulanır, metadata
   temizlenip JPEG'e çevrilir. Video MP4, Meta kodlama kontrolü son otorite.
   8 MB görsel /50 MB video /250 MB şirket medya sınırı.
4. Medya yükleme özel. Paylaşım başlatılınca yalnız rastgele 64 hex token ile
   48 saat açık GET/HEAD/Range. Genel Nginx bu yol + webhook dışında404;
   yönetim API'si ve panel özel kalır.
5. Gelen yeni metin DM'ler tekil worker task'ına alınır; etkinleştirmeden
   önceki mesajlar ve eski testler tekrar işlenmez. Varsayılan günlük25,
   panelde en fazla100. Atlas çalışan limiti ve ortak şirket/provider bütçesi.
6. Gerçek JsonProvider; MOCK/bozuk/kesik çıktı gönderilmez. Araç yok; marka
   bağlamı dışında veri yok. İnsan gerektiğinde taslak/gelen kutusu incelemesi.
   AI kimliği mesajda açık; en fazla1000 bayt/24 saat ve kalıcı sending rezervasyonu.
7. Acil durdurma ve ayarların çağrı öncesi/sonrası kontrolü. Lease kaybında
   dış gönderim yok. Kullanıcı/şirket izolasyonu ve çıkışta UI verisi temizlenir.
8. Başlangıç içeriği önizlenir; gerçek paylaşımda Meta ID + hesapta görünme
   kontrolü gerekir. Otomatik AI için gerçek yeni test DM + gerçek model source
   + yanıt gönderimi kabulü gerekir; sahte API testleri bunun yerine geçmez.

## Şu ana kadarki kanıt (canlı değişiklik henüz yok)

- PostgreSQL sosyal paketi10/10, 35,80 sn. Instagram regresyonlarıyla ilk koşu
  30 geçti/1 test beklentisi hatası (oturumlu istemci ../ yolunu özel API'ye
  normalize eder); doğru invalid-token beklentisiyle sosyal10/10 tekrar geçti.
- Chromium3 genişlik390/768/1440: yükle/oluştur/düzenle, XSS güvenli metin,
  iptal/onay, AI ayarları, içerik planı ve history/çıkış geçti (API sahte).
- Ruff ve49 backend dosyasında mypy geçti. Tam CI/ARM64/canlı henüz yok.

## Yeni env ve dağıtım

`INSTAGRAM_PUBLISH_ENABLED=1`, `SOCIAL_PUBLIC_ORIGIN=https://aisirket.tail307546.ts.net:8443`.
Instagram sırları web ve worker'a aynı güvenli env kaynağından verilir.
DM için INSTAGRAM_SEND_ENABLED=1 ve social_settings.dm_auto=true gerekir.
Yeni enabled_at zamanı eski mesajları hariç bırakır. publishing ayrıca DB'de
açılır. Mevcut SALES_AUTO_SEND_ENABLED=0 ve provider bütçeleri korunur.
Migration0024, imzalı ARM64 paket, korumalı yedek/önceki DB ve geçit Nginx
yeniden yükleme gerekir. Sunucuya uygulama gerçek açık patron kapsamı içinde
yapılır; otomatik onay incelemesi ayrıca durdurursa gerekçesi açıklanır.

## Resmî kaynaklar (3 Aralık2026)

- https://developers.facebook.com/documentation/instagram-platform/content-publishing
- https://developers.facebook.com/documentation/instagram-platform/reference/instagram-media
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/permissions
- https://pypi.org/project/Pillow/13.0.0/
