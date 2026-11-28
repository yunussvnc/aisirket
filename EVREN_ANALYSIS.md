# EVREN API incelemesi

## 29 Kasım 2026 00:09–00:15 İstanbul — güvenli teşhis hazır, geçmiş neden bilinmiyor

Yeni gerçek çıkarım yapılmadan, eski hata kayıtları ve güncel resmî
sözleşme karşılaştırıldı. Eski adaptör HTTP kodu, gövde ve request ID'yi
saklamadığı için 28 Kasım'daki `http_error` hatasının sağlayıcı tarafındaki
asıl nedeni **kanıtlanamadı**. Resmî API yalnız UUID ile request durumu
sorgusu yayımlıyor; kayıp kimliği bulacak liste/geçmiş yüzeyi yok.

00:09:13 İstanbul / 28 Kasım 21:09:13 UTC'de yalnız GET ile OpenAPI 3.1.0,
API 0.1.0 ve model metadata okundu. Anahtarsız model GET 401, Bearer GET
200; model `response_format=true`. OpenAPI SHA256:
`bfa7694ccedb2d7b8398241bfe7ff4fa6a5e9d1e7ceeb53286b568a0129bbcae`.
Güncel istek payload'ı `tests/fixtures/evren_chat_contract.json` sözleşme
örneğine karşı `Draft202012Validator` ile geçti. Temel şemanın geçmesi,
gerçek chat işleyişinin başarılı olacağını veya eski nedenin bulunduğunu
göstermez. Yeni gerçek POST sayısı **0**.

HTTP durumu, güvenli hata kodu/mesajı ve request ID'nin istemciden DB/API'ye
korunması uygulandı ve mock/izole DB testleri geçti. Nullable `0012`
migration ve kod **üretime dağıtılmadı**; eski gerçek kayıtlar null kalır,
geriye dönük hata bilgisi uydurulmaz. 8 / 120 saniye HTTP ve 180 saniye
lease sınırları, açık MOCK etiketi ve otomatik uzak/ücretli fallback yasağı
korundu. Ham hata gövdesi, header'lar, anahtar ve prompt kaydedilmiyor.

İzole Python 3.12 ARM64/PostgreSQL 17 tam koşusunda 54 test + 63 alt
kontrol geçti; ayrıntılar [TEST_REPORT.md](TEST_REPORT.md) içinde.
[EVREN_DIAGNOSTICS.md](EVREN_DIAGNOSTICS.md) RCA sınırlarını, payload
karşılaştırmasını ve yalnız tasarım düzeyindeki üç alternatif sağlayıcıyı
belgeler. Yeni hesap/anahtar/gerçek kullanım açılmadı. AI-EVREN-03 kısmi;
geçmiş neden bilinmiyor ve üretim dağıtımı açık. Goal 3 onayı tüketilmiş
kalır; bu çalışmada yeni gerçek çıkarım yasak, EVREN kapalı ve üretim sağlıklı.

## 28 Kasım 2026 23:55 İstanbul — tek gerçek deneme tamamlandı, EVREN başarısız

Kullanıcının açık onayıyla `deepseek-v4.1-flash` için tam **bir** gerçek
POST denendi: **5.317,89 ms**, ProviderUsage **`http_error`**. Tam HTTP durum
kodu kaydedilmedi; retry yapılmadı. Goal 3 / task 5 ve 6 `done` oldu,
ancak sonuç **MOCK fallback**; gerçek EVREN başarısı yok. Prompt/completion/
toplam tokenlar `null`, dolayısıyla tüketim **bilinmiyor**. Uygulamada bir
belirsiz çağrı için 8.000 token rezervasyonu korunuyor.

POST öncesi taze metadata seçili model için 0 / 0 CR fiyat,
`free_until=2026-12-01` ve kabul edilmiş şartları doğruladı. Önce/sonra CR
ve held CR 0; günlük sağlayıcı kullanımı 0, kalan kota 15 milyon token.
Bu kota gözlemi, bilinmeyen token tüketimini sıfır olarak kanıtlamaz.

Kalıcı EVREN false, ücretli API false; worker aynı imajda running/restart 0,
DB ve servis sağlığı başarılı. Önceden mevcut veriler/config/bütçeler
korundu; yalnız onaylı test kayıtları eklendi. Tek denemelik onay kullanıldı;
goal 3 silinmez ve koruma aşılmaz. Yeni gerçek test ayrı onay gerektirir.
AI-EVREN-02 genel canlı çıkarım kabulü `partially_implemented` kalır.
[Sonuç raporu](EVREN_SMOKE_RESULT.md) tam ölçümleri ve sınırları içerir.

## 28 Kasım 2026 23:40–23:49 — tarihsel GET ve onay öncesi hazırlık

Aşağıdaki “onay bekliyor” ve POST 0 ifadeleri hazırlık anına aittir;
23:55'te yapılan tek gerçek denemenin güncel durumu yukarıda kayıtlıdır.

Oracle sunucusunun doğrudan bağlantısıyla 23:40–23:44 İstanbul
(20:40–20:44 UTC) arasında salt okunur gerçek GET kontrolleri yapıldı.
Metadata erişimi artık bu yol için doğrulandı. **Gerçek model POST'u 0**;
gerçek Atlas smoke denemesi yapılmadı. Yeni goal, ProviderUsage, bütçe,
kalıcı bayrak veya üretim config değişikliği yok.

23:49:31 İstanbul'daki son salt okunur runner hazırlığında da fiyat/kota/
şart kontrolleri geçti; model 240.68 ms, model kotası 217.76 ms ve şart durumu
182.68 ms. POST 0, config/bütçe/kayıt özetleri değişmedi. Sekiz çevrimdışı
güvenlik testi ve `--prepare` doğrulaması hazır; gerçek çıkarım hâlâ açık
onay bekliyor. Ayrıntılar [test raporunda](TEST_REPORT.md).

| Salt okunur kontrol | Gerçek sonuç | Süre |
| --- | --- | --- |
| [OpenAPI](https://evren-llmapi.ssyz.org.tr/openapi.json) | API sözleşmesine doğrudan erişildi | 440 ms |
| [Modeller](https://evren-llmapi.ssyz.org.tr/v1/models) | 15 model; bildirilen prompt/completion fiyatları 0 CR, `free_until=2026-12-01` | 190 ms |
| [Hesap kotası](https://evren-llmapi.ssyz.org.tr/v1/quota) | Günlük 0 / 15.000.000, kalan 15.000.000; 5 dakika 0 / 2.500.000; concurrent 0 / 8; held CR 0, remaining CR 0 | 195 ms |
| [Şart metni](https://evren-llmapi.ssyz.org.tr/v1/terms/text) | Metne erişildi; şart kabulü gönderilmedi | 179 ms |
| [Şart durumu](https://evren-llmapi.ssyz.org.tr/v1/terms/status) | Sürüm 1, `accepted=true` | 186 ms |
| [Seçili model](https://evren-llmapi.ssyz.org.tr/v1/models/deepseek-v4.1-flash) | `deepseek-v4.1-flash`, chat ve `response_format` desteği; prompt/completion 0 CR, `free_until=2026-12-01` | 241 ms |
| [Seçili model kotası](https://evren-llmapi.ssyz.org.tr/v1/quota?model=deepseek-v4.1-flash) | Model concurrency 0 / 2, `fair_share_active=true`; hesap/token/CR durumu yukarıdakiyle uyumlu | 213 ms |

Bu süreler GET erişim ölçümüdür; model üretim gecikmesi değildir. Fiyat,
ücretsiz dönem ve kota bilgileri gözlem anına aittir; açık onaydan sonra tek
çıkarımdan hemen önce yeniden GET ile doğrulanmalıdır. `remaining_cr=0`
ücretli işlem izni sağlamaz. Şartlar bu turda kabul edilmedi; mevcut kabul
durumu okundu.

Model listesinin canlı GET yanıtındaki 15 kimlik ve görev aşağıdadır.
Tamamında bildirilen prompt/completion fiyatı 0 CR ve
`free_until=2026-12-01` idi; seçili chat smoke modeli yalnız
`deepseek-v4.1-flash` olarak kalır.

| Model kimliği | API görevi |
| --- | --- |
| `dots-ocr` | ocr |
| `deepseek-ocr-2` | ocr |
| `qwen3-vl-30b` | vision_chat |
| `gemma-4-31b` | chat |
| `qwen3-embedding-8b` | embedding |
| `qwen3-reranker-8b` | rerank |
| `qwen3-asr-1.7b` | audio_transcription |
| `qwen3-guard-4b` | guard |
| `auto` | chat |
| `voxcpm2` | tts |
| `clef` | decision |
| `glm-5.3` | chat |
| `deepseek-v4.1-flash` | chat |
| `qwen3.8-flash-next` | chat |
| `laya` | decision |

Çalışan `d7adefc` worker imajında API için mutlak 120 saniye ve task lease'i
için 180 saniye doğrulandı. Şirket limiti 200.000, departman limitleri altı
kez 30.000; UTC günlük uygulama kullanımı 0. Dört mevcut task done, aktif
görev ve schedule yok; tek önceki ProviderUsage kaydı 26 Kasım timeout'u.
`EVREN_ENABLED=false` kalıyor. Kayıtlı ücretsiz onay süresi
`2026-11-27T18:45Z` tarihinde dolmuş; onaysız yenilenmedi.

Mevcut `tests/test_evren.py` içindeki altı test fonksiyonu, üretimdeki aynı
worker imajında HTTP MockTransport ve fixture/patch adaptörüyle geçti;
pytest kurulmadı. Windows sandbox asyncio denemesi takılıp kesildi ve sonuç
üretmedi; başarılı test sayılmadı. Bu simülasyonlar gerçek socket üzerinden
model POST'u yapmadı. Bellekteki MOCK önizleme 0.078 ms sürdü; 140 UTF-8 byte
talimattan Pazarlama ve Finans için iki sabit plan adımı üretti. Kullanım
tokenı yok ve kalıcılık false. Ayrıntılı kanıt [test raporunda](TEST_REPORT.md).

Sonraki adım **HAZIRLIK / ONAY BEKLİYOR**: yalnız `deepseek-v4.1-flash`
için en fazla bir gerçek POST, `max_tokens=800`, 8.000 uygulama rezervasyonu,
120 saniye API / 180 saniye lease ve retry 0. 8.000 rezervasyon sağlayıcıda
kesin tüketim/faturalama tavanı değildir. Kullanıcıdan yeni açık onay
alınmadan çıkarım, goal veya bellekte geçici onay oluşturulmaz; kalıcı EVREN
kapalı kalır. Tam talimat, kuyruk izolasyonu ve kabul kriterleri
[EVREN smoke planında](EVREN_SMOKE_PLAN.md). Genel EVREN canlı çıkarım ve
departman yürütme doğrulamaları açık; AI-EVREN-02 kısmi.

## 26 Kasım 2026 — tarihsel ağ engeli kayıtları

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
