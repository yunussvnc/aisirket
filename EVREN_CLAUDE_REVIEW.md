# EVREN bağımsız inceleme (fix/evren-claude-review)

29 Kasım 2026. Taban: `origin/main` 4c9de4e. Gerçek çıkarım **0**, ücretli işlem
**0**, üretim sunucusuna erişim **0**. Yalnızca anahtarsız GET istekleri
(`/openapi.json`, `/docs`, `/redoc`, `/healthz`, `/readyz` ve 401/404 dönen
`/v1/*` uçları) yapıldı. API anahtarı bu ortamda yoktu ve kullanılmadı.

## Sonuç

**Kök neden kanıtlanamadı.** 28 Kasım 23:55 denemesinin HTTP kodu, hata gövdesi
ve request ID'si kaydedilmediği için bu kesinleştirilemez. Ancak mevcut
kanıtlar olasılık alanını belirgin biçimde daraltıyor (B1–B3). Kodda iki
kesin teşhis kusuru bulundu ve bu dalda düzeltildi (K1, K2).

## Bulgular (önem sırasıyla)

### B1 · Hata sınıfı daraltması — kesin (kod + kayıt kanıtı)
Denemeyi yapan `d7adefc` adaptörü 402/429 → `quota`, 401/403/451 →
`access_denied`, ağ zaman aşımı → `timeout`, 2xx'te geçersiz gövde →
`invalid_response` eşliyordu (`git show 99d5f76:backend/evren.py`, satır 97–117).
Kayıt `http_error` olduğuna göre yanıt **tam bir HTTP yanıtıydı** ve kodu
**401, 402, 403, 429, 451 değildi**. Geriye kalanlar: 3xx, 400, 404, 408, 409,
413, 422 veya 5xx. Bu nedenle "kimlik doğrulama", "kota/kredi yetersizliği"
(402) ve "hız sınırı" (429) açıklamaları bu deneme için dışlanır.

### B2 · Zamanlama — güçlü ipucu, kanıt değil
POST 5.317,89 ms sürdü; aynı oturumdaki GET'ler 180–400 ms. FastAPI şema
doğrulaması (422) ve gateway ön kontrolleri (auth, şart, kota, hold) DB
sorgularıdır ve GET'lerle aynı mertebede dönmesi beklenir. ~5 sn'lik fark,
hatanın büyük olasılıkla **istek model arka ucuna (vLLM) yönlendirildikten
veya kuyrukta beklendikten sonra** oluştuğunu düşündürür (ör. 502/503/504
ya da vLLM'den yansıyan 400). Aynı anda kota yanıtında
`fair_share_active=true` görülmesi modelin o an meşgul olduğunu gösterir
(şema açıklaması: "your current share on `model` while it is busy").
26 Kasım'daki ilk denemenin 8 sn'de yanıt alamaması da arka uç gecikmesiyle
tutarlı. **Bu bir çıkarımdır; payload kaynaklı 400 olasılığını dışlamaz.**

### B3 · Kredi/hold zinciri — açık soru
OpenAPI, chat yolunun "hold/settle zinciri" kullandığını belirtiyor
(`/v1/completions` açıklaması) ve kayıtta `remaining_cr=0`, `held_cr=0`.
Fiyat 0 CR olduğundan hold sıfır olmalı; 402 de B1 ile dışlandı. Gateway
yetersiz krediyi farklı bir kodla (ör. 400/409) bildiriyorsa yine olası.
Sonraki denemede `X-Evren-Credits-Remaining/Held` başlıkları bunu ayırır.

### K1 · Gateway hata kodları atılıyordu — kesin kusur, düzeltildi
Canlı gateway hata biçimi (anahtarsız GET ile ölçüldü):
`{"error":{"message":"Not Found","type":"invalid_request_error","code":"http_404","request_id":"…"}}`
ve 401'de `"code":"unauthorized"`. 4c9de4e'deki izin listesi bu kodları
içermediği için en özgül bilgi (`code`) düşüyor, yalnız genel `type`
kalıyordu. Bir 502/503 için `http_502`/`model_overloaded` gibi kod tam da
kök nedeni gösterecek veri. Düzeltme: küçük harf/alt çizgi kimlikleri ve
`http_NNN` biçimi kabul edilir; rakam içeren diğer değerler, 64 karakter
üstü, serbest metin ve anahtar/prompt'u (ayırıcıdan bağımsız) yansıtan
değerler reddedilir. Ham `message` hâlâ saklanmaz.

### K2 · Gateway yönlendirme başlıkları kaydedilmiyordu — kesin kusur, düzeltildi
Gateway `Access-Control-Expose-Headers` ile `Retry-After`,
`X-Evren-Routed-Model`, `X-Evren-Routing-Reason`,
`X-Evren-Credits-Remaining`, `X-Evren-Credits-Held` başlıklarını açıkça
yayımlıyor. Bunlar B2/B3'ü doğrudan ayırır. Biçim kontrolünden geçen
değerler `error_message` içine (≤256 karakter, yeni sütun/migration yok)
özet olarak eklenir; bozuk veya özel veri yansıtan değerler atılır.

### R1 · `thinking` ve `max_tokens=800` — risk, kanıtlanmadı
Model kaydı `thinking=true` ("reasoning trace on/off" anahtarı). Düşünme
varsayılan açıksa muhakeme tokenları 800 sınırını tüketip
`finish_reason=length` ve boş/yarım JSON üretebilir. Bu, HTTP hatası
çözülse bile `invalid_response` riskidir. Bu dalda **isteğe bağlı**
`EVREN_THINKING=true|false` eklendi; ayarlanmazsa payload birebir eskisi
gibi kalır. Parametrenin genel chat yolunda kabul edildiği, gateway
şemasındaki `InternalChatRequest.thinking` alanı ve yetenek açıklamasıyla
desteklenir, ancak canlı doğrulanmadı.

### R2 · Küçük gözlemler
- Worker `EvrenClient(...)` varsayılan `trust_env=True`, smoke betiği
  `trust_env=False` kullanıyor. Gözlenen hatayla ilgisi yok (smoke doğrudan
  bağlandı), fakat worker konteynerinde proxy değişkeni olursa farklı yol
  izlenir. Üretimde tek biçime sabitlenmesi önerilir.
- `execute()` departman kanıtı için `MAX_INPUT_BYTES` kontrolü yapmıyor
  (`plan()` yapıyor). Token rezervasyonu sınırlıyor; düşük öncelik.

### Doğrulanan ve sorun görülmeyenler
URL/yöntem (`POST /v1/chat/completions`), `Authorization: Bearer`
(401 gövdesi "API anahtarı eksik" ile doğrulandı), model kimliği, JSON
gövde ve UTF-8, `stream=false`, araç yok, yönlendirme takibi kapalı, TLS
(HSTS'li geçerli sertifika, GET'ler başarılı). OpenAPI SHA256
`bfa7694c…bcae` Codex'in kaydıyla aynı; şema değişmemiş.

## Alternatif EVREN modelleri (ön değerlendirme)
Kayıtlı chat modelleri: `gemma-4-31b`, `glm-5.3`, `qwen3.8-flash-next`,
`auto`. Yetenekleri anahtarla `GET /v1/models/{id}` üzerinden okunmalı
(`response_format`, `thinking`, `default_max_output_tokens`, fiyat).
`thinking` desteği olmayan bir model R1 riskini taşımaz. `auto`
yönlendiricisi sabit model onayı ilkesini bozar; önerilmez.

## Bir sonraki kontrollü test (onay gerektirir, burada çalıştırılmadı)
Önce bu dalın üretime alınması gerekir ki K1/K2 kayıtları oluşsun. Her adım
**tek istek** ve ayrı onaydır; bir adım başarısızsa sonrakine geçilmez.

1. GET `/v1/quota?model=deepseek-v4.1-flash`: `model_concurrent_requests`
   < `model_concurrency_limit`, şart kabul, fiyat 0 CR.
2. **Taban istek** (format/düşünme yok, en küçük çıktı):
   ```json
   {"model":"deepseek-v4.1-flash","stream":false,"max_tokens":16,
    "messages":[{"role":"user","content":"Yalnız OK yaz."}]}
   ```
   Başarısızsa sorun payload değil hesap/arka uç tarafındadır; kod, request
   ID ve gateway başlıklarıyla EVREN desteğine başvurulur.
3. Taban başarılıysa üretim payload'ı + `"thinking": false`
   (`EVREN_THINKING=false`). Başarılıysa düşünme bütçesi sorunu doğrulanır.
4. Gerekirse yalnız `response_format` farkını ayırmak için 3'ün
   `response_format`'sız hâli.

Her denemeden sonra yalnız GET `/v1/requests/{request_id}` ile
`execution_terminal` ve `charge_terminal` okunur.

## Alternatif sağlayıcılar
EVREN çalışmazsa sıralama önerisi: **Groq** (OpenAI uyumlu, hızlı, ücretsiz
katman model başına RPM/RPD sınırlı) → **Gemini Flash** (OpenAI uyumluluk
yüzeyi, ücretsiz katmanda verilerin ürün iyileştirmede kullanılabilmesi
şirket verisi için değerlendirilmeli) → **OpenRouter `:free`** (kredi
almadan günde 50 istek; aynı anahtar ücretli modellere erişebilir) →
**NVIDIA NIM** (deneme amaçlı, model başına yayımlanmamış hız sınırları).
Hiçbiri için hesap açılmadı veya çağrı yapılmadı; güncel limitler sağlayıcı
konsolundan doğrulanmalıdır.

## Testler
`pytest`: 62 test + 81 alt kontrol geçti (yerel PostgreSQL 16, Python 3.13;
yeni `tests/test_evren_review.py` 7 test). Ruff ve mypy (17 dosya) temiz.
Varsayılan payload `tests/fixtures/evren_chat_contract.json` sözleşmesiyle
aynı kalır.
