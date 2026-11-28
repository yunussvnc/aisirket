# EVREN HTTP hatası: kanıt, değişiklik ve sınırlar

29 Kasım 2026. Bu çalışmada gerçek çıkarım, ücretli işlem veya üretim
dağıtımı yapılmadı. `feature/future-headquarters` dalına ve frontend
dosyalarına dokunulmadı.

## Kesin bulgular

28 Kasım 23:55 İstanbul'daki tek gerçek denemenin sağlayıcı tarafındaki
asıl nedeni mevcut kanıtlarla belirlenemiyor. Eski adaptör HTTP hata
yanıtını `http_error` durumuna indirgerken durum kodunu, hata ayrıntısını ve
request ID'yi atıyordu. Korunan `report.json` içinde bu üç alan yok.
Bu bilgi kaybı kod incelemesi ve eski kaydın salt okunur denetimiyle
doğrulandı; eski hata için 400, 422, 5xx veya timeout iddiası kurulmadı.

Resmî OpenAPI'de `GET /v1/requests/{request_id}` var; UUID gerektiriyor ve
tamamlanmış yanıt gövdesini tekrar sunmuyor. Yayımlanmış request listesi,
tarih filtresi veya hata geçmişi uç noktası bulunamadı. Kayıp ID olmadan
eski isteğin nedenini bu yüzeyden keşfedemiyoruz. Sağlayıcının kendi
sunucu kayıtları hakkında bir varsayım yapılmadı. Yeni bir gerçek isteğin
gönderilmesi de geçmiş isteğin nedenini kanıtlamayacağından bu çalışmada
gerçek çıkarım yapılmadı.

## Güncel sözleşme ve payload karşılaştırması

29 Kasım 00:09:13 İstanbul / 28 Kasım 21:09:13 UTC'de Oracle üzerinden
yalnız GET ile [OpenAPI](https://evren-llmapi.ssyz.org.tr/openapi.json) ve
[seçili model](https://evren-llmapi.ssyz.org.tr/v1/models/deepseek-v4.1-flash)
okundu. OpenAPI 3.1.0, API sürümü 0.1.0. Belge SHA256:
`bfa7694ccedb2d7b8398241bfe7ff4fa6a5e9d1e7ceeb53286b568a0129bbcae`.

Temel istek sözleşmesinin tarihli örneği
`tests/fixtures/evren_chat_contract.json` içinde. Aynı payload üretim kodu
bellek içi mock ile yakalandı; `Draft202012Validator` ile güncel şemaya
karşı doğrulama geçti. Hiçbir canlı POST gönderilmedi.

| Alan | Gönderilen | Resmî sözleşme / bulgu |
| --- | --- | --- |
| URL ve yöntem | `POST https://evren-llmapi.ssyz.org.tr/v1/chat/completions` | OpenAPI'de aynı yol ve yöntem yayımlanıyor |
| Authentication | `Authorization: Bearer <korumalı anahtar>` | OpenAPI security/securitySchemes bildirmiyor. Model GET'inde anahtarsız 401, Bearer ile 200 ölçüldü. Bu, metadata kimlik doğrulamasını doğrular; gerçek chat auth yeniden denenmedi |
| `model` | `deepseek-v4.1-flash` | Zorunlu string; güncel anahtar bu chat modelini görebiliyor |
| `messages` | İki nesne: system ve user, metin içerikleri | Zorunlu nesne dizisi; ayrıntılı mesaj doğrulaması OpenAPI'de genel bırakılmış |
| `max_tokens` | 800 | Integer/null; model context 1.048.576, varsayılan çıktı 65.536. OpenAPI ayrıca minimum/maksimum kabul aralığı bildirmiyor |
| `response_format` | `{"type":"json_object"}` | Temel şemada ayrıca tanımlanmıyor; `additionalProperties=true` ek parametreyi kabul ediyor. Güncel model `capabilities.response_format=true`; tam biçim model tarafında ayrıca doğrulanır |
| `stream` | false | Boolean, varsayılan false |
| Araçlar | Gönderilmiyor | `evren_tools` varsayılan false; model araç yeteneği olması araç kullanılacağı anlamına gelmez |

Model kaydı ayrıca thinking, reasoning_effort, tools, seed, top_k ve stop
yeteneklerini true gösterdi. `reasoning_effort_values=null`; alias'lar
medium→high ve minimal→low. Bunlar eski isteğin başarısızlık nedeni olduğuna
kanıt değildir. Mevcut payload'da desteklenmediği kanıtlanan bir alan yok;
temel şemayı geçmek, canlı model/back-end erişiminin başarılı olacağını
garantilemez.

## Hata bilgisinin güvenli korunması

`Diagnostic` HTTP kodu, filtrelenmiş hata kodu/mesajı ve sağlayıcı request
ID'sini taşır. `EvrenError` → `Outcome` → worker → `ProviderUsage` → yetkili
kullanım API'si ve test raporu boyunca bu alanlar korunur. `0012` migration
yalnız nullable sütunlar ekler; eski hatalar için bilgi uydurmaz veya
backfill yapmaz. Bu migration üretime uygulanmadı.

Serbest sağlayıcı hata metni doğrudan maskelenip saklanmaz. Yalnız sabit
hata kodu ve parametre sözlüğünden güvenli bir mesaj üretilir. Bilinmeyen
mesaj, HTML, stack trace, validation input/ctx, tüm header'lar, Authorization,
anahtarlar ve prompt/system metinleri kaydedilmez. Request ID yalnız
EVREN'in UUID biçimiyle uyumlu kimliklerden alınır; bilinen anahtar veya
özel metinle örtüşen değerler reddedilir. ID verilmezse veya güvenli değilse
null kalır; keyfi bir değer uydurulmaz.

Hata gövdesi en fazla 16.384, başarılı yanıt en fazla 256.000 byte okunur.
HTTP kodu alındıktan sonra gövde zaman aşımı/taşıma hatası olursa bilinen
HTTP kodu korunur. 402/429 kota; 401/403/451 erişim; diğer HTTP hataları
HTTP koduyla birlikte http_error; ağ zaman aşımı, taşıma hatası ve geçersiz
JSON ayrı kalır. Redirect takip edilmez. 8 saniye metadata / 120 saniye
mutlak POST sınırı ve 180 saniye görev lease'i korunur. Otomatik retry veya
uzak sağlayıcı fallback'i eklenmedi; MOCK kaynağı açık etiketli kalır.

## Alternatif sağlayıcı adaptörlerinin değerlendirilmesi

Yeni sağlayıcı hesabı açılmadı, anahtar eklenmedi ve canlı çağrı yapılmadı.
Aşağıdaki ücretsiz planlar bu hesaba verilmiş kota veya ücretsiz kullanım
onayı anlamına gelmez.

| Aday | Mimariye uyumu | Uygulamadan önce doğrulanacak sınır |
| --- | --- | --- |
| Gemini Developer API | OpenAI uyumluluk yüzeyi ve model bazlı yapılandırılmış çıktı; [uyumluluk](https://aistudio.google.com/docs/openai) | Ücretsiz plan ve gerçek proje limitleri ayrıca doğrulanmalı. Ücretsiz içeriklerin işlenmesi/ürün iyileştirmesi koşulları şirket verileri için değerlendirilir; [fiyat](https://aistudio.google.com/docs/pricing), [limitler](https://aistudio.google.com/docs/rate-limits), [şartlar](https://aistudio.google.com/docs/terms#unpaid-services) |
| GroqCloud Free | OpenAI uyumlu taşıma; yalnız destekleyen modellerde JSON Schema; [uyumluluk](https://console.groq.com/docs/openai), [yapılandırılmış çıktı](https://console.groq.com/docs/structured-outputs) | Organizasyon/model kotası, ücretsiz plan ve veri saklama tercihi ayrı doğrulanmalı. Ücretli harcama limiti anlık sıfır harcama garantisi sayılmaz; [limitler](https://console.groq.com/docs/rate-limits), [veriler](https://console.groq.com/docs/your-data), [harcama](https://console.groq.com/docs/spend-limits) |
| OpenRouter `:free` | OpenAI uyumlu ortak yüzey; sabit ücretsiz model kimliği gerekir; [auth](https://openrouter.ai/docs/api_reference/authentication) | Aynı anahtar ücretli modellere de erişebilir. Güncel `/api/v1/key`, model fiyatı ve kota kontrolü gerekir; otomatik fallback kapalı olmalı. Eğitim ve retention politikaları ayrıdır; [limitler](https://openrouter.ai/docs/api_reference/limits), [routing](https://openrouter.ai/docs/guides/routing/provider-selection), [veri politikası](https://openrouter.ai/docs/guides/privacy/provider-logging) |

`Gateway` çevresinde sağlayıcıya özel auth/metadata/payload ile ortak
`capabilities`, fiyat kanıtı, kota, sonuç ve güvenli teşhis sözleşmesi
ayrılmalı. EVREN'in `/quota` endpoint'inin başka sağlayıcılarda bulunduğu
varsayılmamalı. Ortak onay; sağlayıcı, sabit model, talimat özeti, son tarih
ve tek deneme hakkına bağlanmalı. Eski veya eksik fiyat/ücretsiz plan kanıtı
çağrıyı durdurmalı. Başarısız çağrıdan başka bir uzak sağlayıcıya veya
ücretli modele otomatik geçiş yapılmamalı. Alternatifler bu teslimde yalnız
tasarım olarak değerlendirildi.

## Gerçek test sonuçları

| Kontrol | Sonuç |
| --- | --- |
| Güncel OpenAPI karşılaştırması | Kamu belgesine karşı Draft202012Validator doğrulaması geçti; payload yalnız bellek içinde yakalandı |
| Windows Python 3.11 birim/sözleşme kontrolleri | `pytest -q tests/test_evren.py tests/test_evren_diagnostics.py tests/test_evren_contract.py tests/test_evren_smoke.py`: 30 test, 63 alt kontrol geçti |
| ARM64 Python 3.12 + PostgreSQL 17 tüm paket | 54 test, 63 alt kontrol geçti; 17,10 saniye. 29 Kasım 00:15:16–00:15:35 İstanbul |
| Migration ve kalıcılık | Ayrı test DB'lerinde upgrade/downgrade/upgrade geçti. 422 kodu ve UUID worker → DB → yetkili API/log boyunca korundu; anahtar/prompt yansımaları tanılama ve loglara taşınmadı |
| Statik kontroller | Ruff tüm kaynakta geçti; mypy 17 backend dosyasında hata bulmadı; diff kontrolü temiz |

HTTP simülasyonları 17 durum kodunu, JSON/HTML/bozuk ve aşırı büyük hata
gövdelerini, redirect reddini, timeout/transport ayrımını, hata gövdesi
zaman aşımında HTTP bilgisinin korunmasını, eksik/özel veri yansıtan ID'leri
ve başarılı yanıtların bozulmamasını kapsıyor. Yeni teşhis sınıfında 15
test metodu var. Eski belirsiz token rezervasyonu ve MOCK/EVREN ayrımı
entegrasyon testlerinde korunuyor.

Tam paket üretimden ayrı, internete kapalı bir Docker ağı ve yeni geçici
PostgreSQL üzerinde çalıştırıldı. Test konteynerine üretim sırrı bağlanmadı;
kaynaklar salt okunur bağlandı. Üretim DB'sine migration veya test yazımı
yapılmadı. Test konteynerleri, ağ ve uzak geçici kaynak dizini temizlendi.
Üretim konteyner kimlikleri/imajları ve config/release dosya özetleri
önce/sonra aynı; sertifika doğrulamalı sağlık kontrolü başarılı.

Paket, mevcut Starlette TestClient'ın httpx2'ye geçişi hakkında bir
deprecation uyarısı verdi; test hatası yok. Bu teslim canlı dağıtım değil:
üretim hâlâ `d7adefc` sürümünde ve EVREN kapalı. Tarihsel sağlayıcı hatasının
asıl nedeni hâlâ kanıtlanamadı; bilinen teşhis kaybı düzeltildi ve yeni
hatayı açıklayacak güvenli kayıtlar test edildi. Gerçek çıkarım sayısı **0**.

29 Kasım 2026 00:20 İstanbul son doğrulaması: bağımsız incelemede bulunan
UUID tireli/32hex yazım farkıyla özel veri yansıması kapatıldı; her iki
biçim normalleştirilerek anahtar/prompt/system ile karşılaştırılıyor.
Regresyon dahil Windows mock/sözleşme testleri 31 test + 69 alt kontrol;
Ruff ve mypy (17 backend dosyası) geçti. İnternete kapalı ayrı Docker ağı ve
geçici PostgreSQL 17 üzerinde son tam paket 55 test + 69 alt kontrol geçti
(17,04 saniye, mevcut Starlette/httpx2 deprecation uyarısı 1).
Son koşu 28 Kasım 21:20:05–21:20:24 UTC / 29 Kasım 00:20:05–00:20:24
İstanbul. Test kaynakları temizlendi; üretim kimlik/imaj/config/release
karşılaştırması ve sağlık kontrolü geçti. Üretim migration/deploy ve yeni
gerçek çıkarım yok. Önceki 30/54 sonuçları ilk koşunun tarihsel kanıtıdır.
