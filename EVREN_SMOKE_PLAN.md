# EVREN Atlas denemesi — ONAY KULLANILDI / HTTP HATASI / MOCK

28 Kasım 2026 23:55 İstanbul: açık kullanıcı onayıyla **bir gerçek POST**
denendi; 5.317,89 ms sonunda `http_error` oluştu. Retry yapılmadı.
Goal 3, plan task 5 ve review task 6 `done` durumunda; sonuç **MOCK fallback**,
başarılı EVREN çıkarımı değil. Token alanları `null`/bilinmiyor; 8.000 token
uygulama rezervasyonu korunuyor. Kalıcı EVREN kapalı ve servisler sağlıklı.

Tek denemelik onay tüketildi. Goal 3 kalıcı tekrar engelidir; silinmez,
runner değiştirilerek aşılmaz ve mevcut komut yeniden çalıştırılmaz.
Yeni gerçek deneme ayrı kullanıcı onayı ister. Tam ölçümler, CR/kota,
veri koruma ve cleanup kanıtı [sonuç raporunda](EVREN_SMOKE_RESULT.md).

## Tarihsel hazırlık ve onay planı — yürütme öncesi kayıt

Aşağıdaki hazırlık metni 23:55'teki onaylı denemeden önceki durumu ve
onaylanan sınırları korur; güncel bir “onay bekliyor” veya yeniden yürütme
izni değildir.

28 Kasım 2026 · Europe/Istanbul

Bu belge uygulanacak denemeyi tanımlar. Gerçek çıkarım, yeni hedef/görev,
onay süresi yenilemesi veya kalıcı EVREN bayrağı değişikliği henüz yapılmadı.
Bu çalışma için ayrıca kullanıcı onayı alınmadan yürütme adımına geçilmez.

## İncelenen mevcut durum

Salt okunur metadata gözlemi: **28 Kasım 2026 20:40:13 UTC / 23:40:13 İstanbul**.
Seçili model ve model kotası devam kontrolü 20:44 UTC / 23:44 İstanbul.
Bu gözlem ileride yapılacak denemede yeniden doğrulanacak; sürekli geçerli bir
ücretsiz kullanım veya çıkarım onayı sayılmaz.

| Kontrol | Gözlenen sonuç |
| --- | --- |
| Seçilen model | `deepseek-v4.1-flash`; chat görevi, `response_format=true` |
| Model fiyatı | Prompt 0 CR, completion 0 CR; bildirilen `free_until=2026-12-01` |
| Diğer modeller | Listelenen 15 modelin tamamında aynı 0 CR fiyat ve ücretsiz son tarih görüldü |
| Beş dakikalık token kotası | 0 / 2.500.000 |
| Günlük token kotası | 0 / 15.000.000; kalan 15.000.000 |
| CR ve eşzamanlılık | `held_cr=0`, `remaining_cr=0`, concurrent 0 / 8 |
| Seçili model eşzamanlılığı | 0 / 2, `fair_share_active=true` |
| Şartlar | Sürüm 1, `accepted=true`; bu turda şart kabulü yapılmadı |
| Çalışan sürüm | Oracle checkout ve web/worker imajları `d7adefca652d9b18ed1c4d97e58beae39df20c38` |
| Süre sınırları | Mutlak API POST süresi 120 saniye; görev lease'i 180 saniye |
| Uygulama bütçeleri | Şirket 200.000; altı departmanın her biri 30.000 token |
| Uygulamanın UTC günlük kullanımı | 0; önceki belirsiz timeout kaydı 26 Kasım tarihli |
| Kuyruk ve zamanlama | Dört görev done; aktif görev veya schedule yok |
| Kalıcı EVREN ayarı | `EVREN_ENABLED=false`; `EVREN_ZERO_CR_APPROVED=true` |
| Mevcut onay süresi | `EVREN_FREE_VERIFIED_UNTIL=2026-11-27T18:45Z`; süresi dolmuş, yenilenmedi |

`remaining_cr=0` ücretli deneme izni vermez. Yalnız seçili modelin güncel
prompt ve completion fiyatları sıfır, ücretsiz dönemi geçerli ve kota yeterli
olursa planlanan sıfır CR denemesi düşünülebilir.

Gerçek GET ölçümleri: [OpenAPI](https://evren-llmapi.ssyz.org.tr/openapi.json)
440 ms, [modeller](https://evren-llmapi.ssyz.org.tr/v1/models) 190 ms,
[hesap kotası](https://evren-llmapi.ssyz.org.tr/v1/quota) 195 ms,
[şart metni](https://evren-llmapi.ssyz.org.tr/v1/terms/text) 179 ms,
[şart durumu](https://evren-llmapi.ssyz.org.tr/v1/terms/status) 186 ms,
[seçili model](https://evren-llmapi.ssyz.org.tr/v1/models/deepseek-v4.1-flash)
241 ms ve [model kotası](https://evren-llmapi.ssyz.org.tr/v1/quota?model=deepseek-v4.1-flash)
213 ms. Bunlar çıkarım gecikmesi değildir; gerçek model POST'u 0.

## Kullanıcıdan istenecek tam onay kapsamı

- Model: yalnız `deepseek-v4.1-flash`.
- Tek kullanıcı talimatı, aynen:

  > [EVREN TEST] Dış işlem yapmadan, yalnız Pazarlama ve Finans için birer kısa iç plan adımı öner. Gerçek müşteri verisi kullanma.

- En fazla **bir** gerçek `POST /v1/chat/completions` denemesi; otomatik veya
  manuel retry **0**. Timeout/bağlantı kopması sonrası da yeniden gönderilmez.
- İstek `stream=false`, `max_tokens=800`; araç çağrısı ve dış işlem yok.
  Uygulamada çağrı başına 8.000 toplam token alanı ayrılır. Bu rezervasyon ve
  yanıt kabul sınırı, sağlayıcının kesin tüketim/faturalama tavanı değildir.
- API için 120 saniyelik mutlak bekleme, görev için 180 saniye lease.
  Timeout sağlayıcının işlemediğini veya token tüketmediğini kanıtlamaz.
- Üretimde yalnız bir işaretli goal ve onun plan/review görevleri oluşturulur.
  Sonuç ve kullanım kanıtları saklanır; mevcut kayıtlar silinmez veya iptal edilmez.
- Kısa süreli daemon worker duraklaması ve aynı onaylı imajdan tek seferlik
  yerel Docker süreci kullanılır; yeni bulut kaynağı veya ücretli hizmet yok.
- Mevcut şirket/departman bütçeleri değiştirilmez. Tek çağrı sınırı bütçeye
  bırakılmaz; bağımsız POST sayacıyla uygulanır.
- Kalıcı `EVREN_ENABLED=false` ve üretim config dosyaları korunur. Açık onay
  geldikten sonra yalnız süreç belleğinde, en fazla 15 dakika geçerli geçici
  onay oluşturulur. Önceki süresi dolmuş onay kalıcı dosyada yenilenmez.

Bu sınırların dışında başka model, departman yürütmesi, gerçek müşteri verisi,
dış iletişim, yeni görev veya ikinci inference ayrıca onay gerektirir.

## Hazırlanan ve doğrulanan runner

`scripts/evren-atlas-smoke.py` hazırlandı ve incelendi. Sekiz çevrimdışı
unittest, Python derleme ve diff kontrolleri geçti. Fiyat/kota/onay kapıları,
ikinci POST engeli, yanlış claim reddi ve mevcut test goal'ünün tekrar
engellemesi test edildi. Bunlar gerçek çıkarım veya PostgreSQL üzerinde
yürütme/rollback entegrasyon testi değildir.

28 Kasım 23:49:31 İstanbul'da aynı `d7adefc` imajından geçici Compose
sürecinde `--prepare` geçti: yalnız üç metadata GET'i, salt okunur DB ve
MOCK önizlemesi; `post_attempts=0`, `approval_pending=true`.
Üretim/config/release dosya özetleri, goal/task/provider/audit sayıları ve
token bütçesi içerik özeti önce/sonra eşleşti. Daemon running, restart 0,
sağlık ok. Mevcut aynı talimatlı test goal'ü yok.

Doğrulanan runner SHA256:
`c38542210fe5f57f4dccfd7aa3d1d0dac6398b3bc520d20eb4f7742df3f04f29`.

Yürütme için bütün açık seçenekler birlikte zorunlu olmalıdır:
`--execute-once --approval ONE_ZERO_CR_ATLAS_POST --daemon-stopped-checked`.
Bu seçenekleri yazmak kullanıcı onayının yerine geçmez. İlk güvenlik kapıları
geçmeden goal oluşturulmaz. Goal commit edildikten sonraki kesintilerde bu
test kaydı korunur; aynı şirket ve aynı talimatla yeniden çalıştırma, yeni
goal veya POST oluşturmadan durur. Yeni deneme ayrıca onay ve inceleme ister.

## Yalnız onaydan sonra uygulanacak sıra

1. Onaylanan model, talimat ve tek POST sınırını kaydet. SSH sabit host
   anahtarı/fingerprint ve `StrictHostKeyChecking=yes` doğrulamasını koru.
   Çalışan checkout/imaj revision'larını yeniden doğrula. Config sırlarını,
   özel anahtarı veya Authorization başlığını çıktıya/loga yazma.
2. Sağlayıcıdan yalnız GET ile fiyat, model desteği, ücretsiz dönem sonu,
   kabul edilmiş şart sürümü, token kotaları, `held_cr`, CR ve eşzamanlılık
   durumunu yeniden al. Seçili modelin prompt/completion fiyatları tam sıfır,
   ücretsiz dönem geçerli, şartlar kabul edilmiş, `held_cr=0`, concurrent 0
   ve en az 8.000 token kota alanı olmalı. Belirsiz/eksik/uygunsuz sonuçta
   dur; şart kabul etme, hesap yükleme veya ücretli modele geçme.
3. Tüm sürekli worker süreçlerini durdur; çalışır/halen inference yapan başka
   worker olmadığını dış SSH orchestration doğrulasın. Otomatik güncelleme
   timer'ı durumu ve imaj pin'i kontrol edilsin. Kalıcı EVREN flag'i false
   kalmalı. Mevcut kuyruk, schedule ve bütçe/kullanım durumu tekrar okunmalı.
4. Root orchestration, aynı onaylı worker imajından `run --rm --no-deps -T`
   ile tek seferlik Docker sürecini başlatsın. Durdurulmuş worker'a `docker exec`
   uygulanamaz. Çalıştırılacak Python kodu standart girdiden verilir; mevcut
   worker Compose profili ayrı `evren.env` dosyasını salt okunur bağlar.
   Anahtar başka konteynere, argv'ye veya loga taşınmaz. Planlanan komutun
   yürütme kısmı, yalnız kullanıcı onayından sonra kullanılmak üzere:

   ```bash
   sudo env AISIRKET_TARGET=oracle bash scripts/server-compose.sh \
     run --rm --no-deps -T --entrypoint python worker - \
     --execute-once --approval ONE_ZERO_CR_ATLAS_POST --daemon-stopped-checked
   ```

   Standart girdiyi root orchestration incelenmiş yerel runner koduyla sağlar.
   Yeni imaj derlenmez, imaj/config pin'i değiştirilmez ve yeni bulut kaynağı
   oluşturulmaz. `--prepare` kontrolü yürütme seçeneklerini kullanmaz.
5. Runner taze GET kontrollerini ve UTC günlük token kullanılabilirliğini
   doğruladıktan sonra en fazla 15 dakikalık onayı yalnız bellekte oluşturur.
   Mevcut 200.000/30.000 limitlerine dokunmaz. Eksik bütçe veya yetersiz alan
   varsa limit yükseltmek yerine durur. Ortak kilit altında aynı şirket ve
   aynı talimatlı herhangi bir goal olmadığını kontrol eder; mevcut kayıt
   varsa durumundan bağımsız olarak durur. Sonra yalnız bir test goal'ü
   oluşturur; hedef plan/review task kimliklerini kaydeder. Commit edilmiş
   bu goal, süreç yeniden başlatılsa da aynı testin tekrarını engeller.
6. İşlem içi claim koruması, ortak PostgreSQL advisory lock'u alarak hedef
   plan/review dışındaki queued/running görev ve herhangi bir schedule
   olmadığını kontrol eder. Beklenen goal/task, kind, durum ve mevcut
   ProviderUsage kontrol edilir. Sonra mevcut claim yolunu kullanır; farklı
   task dönerse exception ile transaction tamamen geri alınır ve POST yapılmaz.
   Eşzamanlı yeni görev görülürse eski işi iptal etmek veya ertelemek yerine durur.
7. Mevcut `worker.run_once` plan için yalnız bir kez çağrılır. CountedClient
   ilk POST'tan önce sayacı artırır; ikinci deneme göndermeden reddedilir.
   URL/model/talimat/max_tokens sınırları doğrulanır. Canonical EVREN istemcisinin
   120 saniyelik mutlak sınırı kullanılır. `time.perf_counter()` ile gerçek
   istek süresi, ayrı olarak toplam hedef tamamlama süresi ölçülür.
8. Uygun durumda review, yalnız aynı hedefin review task'ı için ayrı yerel
   `run_once(..., evren=None)` çağrısıyla yürütülür; ikinci provider POST'u yok.
   `/api/assignments/{id}/run` çağrılmaz. Oluşabilecek departman atamaları
   otomatik yürütülmez. Hata veya timeout için yeniden plan/inference denenmez.
9. Kaynak etiketi, task durumları, ProviderUsage durum/model/token alanları,
   POST sayısı, süreler ve önce/sonra CR/kota snapshot'ları kaydedilir.
   Onay süresi/ayrı süreç belleği kalıcı config'e yazılmaz.
10. Root orchestration `finally` yolunda kalıcı EVREN'in false olduğunu ve
    imaj pin'inin korunduğunu doğrulayıp daemon worker'ları yeniden başlatır,
    servis sağlığını kontrol eder. False durumu doğrulanamıyorsa worker'ı
    güvenli biçimde durdurulmuş bırakıp eksik kontrolü bildirir. Önceki
    config/bütçe/veriler korunur; sırlar çıktıda görünmez.

## Kabul, hata ve kanıt ayrımı

| Kanıt | Kabul / yorum |
| --- | --- |
| Gerçek inference sayısı | Sayaç tam 1; ikinci deneme yok. Sıfır POST bir güvenlik duruşu olabilir, başarılı inference sayılmaz. |
| Gerçek EVREN sonucu | ProviderUsage `ok`, beklenen model, tutarlı tokenlar; plan task'ı done ve `[EVREN]` sonucu. Yerel review de `[EVREN]` kaynağını korur. |
| Timeout/geçersiz yanıt | ProviderUsage gerçek hata durumunu korur; plan `[MOCK]` fallback olabilir. MOCK, EVREN başarısı diye sunulmaz. Şema geçmeyen yanıt EVREN olarak kabul edilmez. |
| Belirsiz tüketim | Token kullanım bilgisi gelmezse çağrı başına 8.000 uygulama rezervasyonu korunur. Timeout veya kayıp yanıt sonrası otomatik/manüel retry yok. |
| Ücret kontrolü | Taze sıfır fiyat/ücretsiz dönem kanıtı ve önce/sonra CR/kota karşılaştırılır. Snapshot alınamazsa ücret/tüketim sonucu doğrulanmamış diye kaydedilir. |
| Veri ve hizmet | Mevcut görev/veri/config/bütçeler korunur; yalnız onaylı test kayıtları eklenir. Son durumda kalıcı EVREN false; daemon servisleri ve imaj revision'ı tekrar doğrulanır. |
| Ölçüm | Model, goal/task kimlikleri, UTC/İstanbul zamanları, POST sayısı, `perf_counter` süresi, kaynak, durum ve tokenlar kayda girer; anahtar/parola/Authorization loga girmez. |

Mevcut kod dayanakları: `backend/evren.py` 17–21, 61–71, 85–117 ve 131–181;
`backend/workflow.py` 9, 41–53, 68–105 ve 108–126; `backend/worker.py`
26–65, 69–136 ve 139–149; `backend/token_budget.py` 10–38;
`backend/api.py` 122–152, 171–232 ve 563–607. İlgili simülasyon testleri:
`tests/test_evren.py` 73–107; `tests/test_company.py` 90–113, 369–397,
455–501. Bu kaynaklar gerçek smoke denemesinin yapılmış olduğuna kanıt değildir.
