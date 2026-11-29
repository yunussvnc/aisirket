# Sanal ofis ve EVREN birleşik aday

Durum: main birleştirmesi ve üretim dağıtımı için kullanıcı onayı bekleniyor.
Hazırlık dalı: `codex/hq-evren-release-candidate`. Main değiştirilmedi.

## Ayrı incelemeler

- Frontend `3ba7f2a90eccd70bc884f45d3d8c000fd95aa2c0`: yalnız arayüz,
  yerel font/lisans ve tarayıcı testleri. Kullanıcı verileri textContent ve
  SVG DOM yöntemleriyle çiziliyor; harici CDN veya yeni sağlayıcı yok.
  Mevcut form kimlikleri, patron oturumu ve backend uçları korunuyor.
- EVREN `92f68511ae91cd5542af6f625313b48eaa82c5fe`: tabanı mevcut
  `4c9de4e`; HTTP kodu/request ID korumasıyla uyumlu. EVREN_THINKING
  yalnız açık true/false değerinde gönderiliyor; varsayılan payload aynı.
  Thinking token sınırını veya sıfır maliyet/onay kapılarını değiştirmiyor.
- İki set git merge yapılmadan ayrı aday dalına uygulandı. Claude dalları
  değiştirilmedi. Migration 0012, tenant filtreleri, SSH doğrulaması ve
  eski Goal 3 tekrar engeli korunuyor; üretim DB'sine erişim/değişiklik yok.

## Güvenlik düzeltmeleri

Claude'un genel küçük-harf hata kodu ve biçim-kontrollü gateway alanları
gereğinden genişti: bilinmeyen özel isim/kodlar da biçime uyabiliyordu.
Adayda hata kodları sabit sözlük, gözlenen unauthorized/model_overloaded
ve http_NNN ile sınırlandı. Routed model ve routing reason sabit kamu
değerleriyle sınırlandı. Numeric alanlarda özel veri yansıması kontrolü
ve Retry-After uzunluk sınırı eklendi. Sıfır kredi değerleri korunuyor.
Ham sağlayıcı metni, Authorization, cookie veya prompt loglanmıyor.
UUID/32hex normalleştirmesi ve 256 karakter mesaj sınırı korunuyor.

## Doğrulama

Yerel mock/sözleşme paketi: 39 test, 81 alt kontrol geçti. Ruff ve mypy
(17 dosya) geçti; app.js, hq.js, avatars.js JavaScript sözdizimi geçti.
Oracle ARM64 üzerinde ayrı kaynak dizini, yeni PostgreSQL ve geçici Compose
projeleriyle tam backend paketi 63 test / 81 alt kontrol olarak geçti.
Native Ruff ve mypy geçti. HTTPS/Secure cookie, acil durdurma, scheduler,
kalıcı kuyruk, worker restart ve yedek geri yükleme geçti. Bozuk imajla
geri dönüş ve yeni veritabanı kopyasında başarılı sürüm geçişi doğrulandı.
Native ARM64 Chromium/Playwright tam smoke geçti: 25 masa, Atlas profil
sekmeleri, organizasyon, komuta, keşif/CSV, CRM/teklif/mock görüşme,
tema, fırsat, finans/token, durdurma/sürdürme ve çıkış akışları.
Tarayıcı dış domain istekleri testte engellendi; gerçek API çağrısı yok.

Üretim container kimlikleri/imajları ve config/release özetleri test öncesi
ve sonrası aynı; son sertifika doğrulamalı sağlık yanıtı ok. Üretim DB'si
testlere bağlanmadı. Test kaynakları temizlendi. Üretim d7adefc olarak kaldı.

## Hazır aday paketi

Test edilen uygulama commit'i: `9e1134a3e0b3a6f3d973243d32a6f1f725299db5`.
Yerel paket: `artifacts/oracle-candidate/oracle-arm64-candidate-9e1134a.tar.gz`.
SHA256: `9413f05679aa1bc3f4686ab5ba0c1255c89d10c34372c8d420e275685c731d7d`.
İçerik: ARM64 image.tar.gz, COMMIT, SHA256SUMS ve onay beklediğini belirten
STATUS. Sanal ofis ve EVREN diagnostics/thinking aynı imajda.
Doğrulama yardımcısının env aktarma düzeltmesi uygulama imajı içeriğini
değiştirmedi; backend/web/migration/Dockerfile/requirements karşılaştırıldı.

Oracle'da eksik BuildKit CLI yalnız aday dizinine resmî Docker buildx
v0.39.1 kaynağından SHA256 doğrulanarak alındı; host daemon veya üretim
ayarları değiştirilmedi. Test yardımcısının geçici env yollarını alt
konteynere aktarması düzeltildi. İlk altyapı hataları kabul sayılmadı;
yukarıdaki sonuçlar son başarılı koşuya aittir.

## GitHub yayınlama sınırı

Otomatik onay incelemesi aday push + draft PR oluşturmayı ayrıca dış
yayınlama onayı gerektiği gerekçesiyle reddetti. Push/PR yapılmadı.
Main 4c9de4e ve iki Claude dalı korunuyor. Yerel aday checkpoint'i hazır.
GitHub yayınlama, main merge ve üretim dağıtımı için kullanıcı onayı gerekir.

## Paket onay sınırı

Mevcut iş akışı oracle-arm64-approved paketini yalnız main üzerinden,
main commit'ine açık approve_oracle onayıyla üretir. Bu güvenlik kapısı
değiştirilmedi. Aday PR oracle-arm64-tested paketi üretir; üretim imzası
ve main atalık koşulunu sağlamadığı için canlı dağıtımda kullanılamaz.
Kullanıcı main birleştirmesini onayladıktan sonra birleşmiş kesin SHA için
üretim onaylı paket oluşturulur. Üretime dağıtım ayrıca onay gerektirir.
