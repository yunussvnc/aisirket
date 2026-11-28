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
Tam backend, x86 Chromium ve native ARM64 üretim/Chromium testleri mevcut
GitHub iş akışında ayrı aday PR üzerinden yürütülecek; sonuçları ayrıca
kaydedilecek. Gerçek LLM/ücretli API çağrısı yapılmaz.

## Paket onay sınırı

Mevcut iş akışı oracle-arm64-approved paketini yalnız main üzerinden,
main commit'ine açık approve_oracle onayıyla üretir. Bu güvenlik kapısı
değiştirilmedi. Aday PR oracle-arm64-tested paketi üretir; üretim imzası
ve main atalık koşulunu sağlamadığı için canlı dağıtımda kullanılamaz.
Kullanıcı main birleştirmesini onayladıktan sonra birleşmiş kesin SHA için
üretim onaylı paket oluşturulur. Üretime dağıtım ayrıca onay gerektirir.
