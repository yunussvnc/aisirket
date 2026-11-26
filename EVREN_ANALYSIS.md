# EVREN API incelemesi

26 Kasım 2026 itibarıyla resmî adresler patron tarafından sağlandı.

| İşlem | Adres | Bu ortamda kanıt |
| --- | --- | --- |
| API tanımı | https://evren-llmapi.ssyz.org.tr/openapi.json | Bulut proxy tüneli HTTP 403 |
| Model ve fiyat | GET `/v1/models` | BLOCKED |
| Kota | GET `/v1/quota` | BLOCKED |
| Şartlar ve onay durumu | GET `/v1/terms/text` ve `/v1/terms/status` | BLOCKED |
| Yapılandırılmış plan | POST `/v1/chat/completions` | HTTP simülasyonu |

Yönetim paneli ve platform, verilen resmî adresler
[platform](https://evren.ssyz.org.tr) ve [yönetim paneli](https://evren.ssyz.org.tr/dashboard).
1 Aralık 2026 bitiş tarihi ve 15 milyon günlük token bilgisi sağlayıcıdan
doğrulanamadı. Model adı, fiyat, erişim, sözleşme durumu ve CR kesintisi
hakkında canlı sonuç yok. Şart kabulü veya çıkarım isteği gönderilmedi.

## Ücretsiz erişim doğrulama sırası

1. Ortam ayarlarında kaydedilmiş EVREN alan adı değişikliğini uygulayın.
   Paylaşılan anahtarı yenileyip yeni değeri yalnızca yerel, Git dışında kalan
   `.env` dosyasına girin.
2. `python -m backend.evren` dört salt okunur endpoint'i ayrı ayrı sorgular.
   Komutun çıktısı anahtar değerini maskeler. OpenAPI sözleşmesini fiyat,
   kota, şartlar ve yanıt alanlarıyla karşılaştırın.
3. Şart onayı eksikse metni gösterin ve patron kararı bekleyin. Bu uygulama
   şart kabulü isteği göndermez.
4. Seçilen model için giriş ve çıkışın ücretsiz olduğunu, hesabın CR bakiyesinin
   azalmayacağını ve doğrulamanın süresini teyit edin. Bu üç koşul canlı
   kanıtla karşılanmadan `EVREN_ZERO_CR_APPROVED` kapalı kalır.
5. Kontrollü bir Atlas planı deneyin. Çağrı öncesi ve sonrası ücretsiz kota
   ve kalan CR değerlerini karşılaştırın. Benchmark ve ücretli erişim ayrı
   patron onayı gerektirir.

İstek biçimi simülasyonda JSON nesnesi, `choices[0].message.content` ve
`usage` alanlarıyla test edildi. Resmî OpenAPI ve gerçek yanıtlar geldikten
sonra alanların uyumu tekrar doğrulanmalıdır. Birim ve PostgreSQL test
sonuçları gerçek hesap kullanımına ilişkin kanıt üretmez.

## Ortam değişikliği sonrası tekrar

Patron internet erişim ayarını güncellediğini bildirdi. Çalışan ortamın
gözlenen kısıtlı politikası hâlâ boş özel alan adı listesi gösterdi.
OpenAPI, model listesi ve kota yolları için proxy CONNECT yanıtı 403
ve upstream HTTP kodu 000 oldu. Bağlantı EVREN sunucusuna kurulmadı.
SerpAPI alan adı da aynı proxy yanıtını verdi. İki alan adı ortam taslağında
kayıtlı. Çalışan örneğe uygulandığı doğrulanmadı.

Sonraki ortam kontrolünde OpenAPI, model listesi ve kota için yine
CONNECT 403 ve upstream 000 görüldü. Uygulanan özel alan adı listesi
boş kaldı. Doğrulanmış ücretsiz model, günlük/dakikalık kota ve gerçek
Atlas veya departman çıktısı hâlâ BLOCKED.
