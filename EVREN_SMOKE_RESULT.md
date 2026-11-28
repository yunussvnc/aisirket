# EVREN Atlas tek deneme sonucu

28 Kasım 2026, 23:55:24–23:55:34 İstanbul / 20:55:24–20:55:34 UTC.

**Onaylanan tek gerçek POST denendi; EVREN sonucu `http_error` oldu.**
İstek yeniden gönderilmedi. Atlas planı ve yerel review `done` durumuna
**MOCK fallback** ile ulaştı; bu, başarılı EVREN çıkarımı değildir.

| Rapor alanı | Gerçek sonuç |
| --- | --- |
| Model | `deepseek-v4.1-flash`; çalışan uygulama imajı `d7adefca652d9b18ed1c4d97e58beae39df20c38` |
| Talimat | `[EVREN TEST] Dış işlem yapmadan, yalnız Pazarlama ve Finans için birer kısa iç plan adımı öner. Gerçek müşteri verisi kullanma.` |
| API denemesi ve süre | `POST /v1/chat/completions`: tam **1 deneme**, **5.317,89 ms**, `http_error`; retry **0**. İstemci tam HTTP durum kodunu kaydetmedi. Toplam görev yürütme ölçümü **5.396,81 ms**. |
| Token tüketimi | `prompt_tokens=null`, `completion_tokens=null`, `total_tokens=null`: **bilinmiyor**, sıfır olarak yorumlanmaz. Uygulama bir belirsiz çağrı için **8.000 token rezervasyonu** tutuyor. |
| Görev ve kaynak | Goal **3**, plan task **5**, review task **6**; ikisi de `done`, sonuç kaynağı **MOCK**. ProviderUsage `http_error`; gerçek EVREN planı veya departman ataması yok. |
| Maliyet ve ücretsiz dönem | POST öncesinde taze GET ile prompt/completion fiyatları **0 / 0 CR**, `free_until=2026-12-01`, şartlar `accepted=true` doğrulandı. |
| Kota ve CR | Önce/sonra 5 dakika **0 / 2.500.000**, günlük kullanılan **0**, kalan **15.000.000**; `held_cr=0`, `remaining_cr=0`, CR farkı **0**. Kota sayacının değişmemesi, token tüketiminin kesin sıfır olduğunu kanıtlamaz. |

## EVREN hatası ve yerel MOCK sonucu

Gerçek sağlayıcı denemesi `http_error` ile bitti. Tam HTTP durum kodu veya
başarılı bir model yanıtı kaydedilmedi; HTTP hata türü ve sağlayıcıdaki
kök neden bu kanıttan belirlenemez. Runner, canlı başarı kriteri geçmediği
için beklenen biçimde **exit 1** döndü. Otomatik veya manuel retry yapılmadı.

Yerel MOCK planı şu iki sabit adımı verdi:

- Pazarlama: “İhtiyacı ve başarı ölçütlerini belirle.”
- Finans: “Maliyet tahminini patron incelemesine hazırla.”

Review yalnız bu planın yerel şema kontrolüdür; ikinci inference değildir.
`department_assignments` artışı **0**; gerçek departman yürütmesi yapılmadı.

## Ölçümler ve güvenlik sınırları

| İşlem | Ölçülen süre |
| --- | --- |
| Seçili model GET | 401,68 ms |
| Model kotası GET, önce | 190,75 ms |
| Şart durumu GET | 180,56 ms |
| Gerçek inference POST denemesi | 5.317,89 ms |
| Model kotası GET, sonra | 221,08 ms |
| Toplam görev yürütme ölçümü | 5.396,81 ms |

Mutlak API timeout'u 120 saniye, görev lease'i 180 saniye; istekte
`max_tokens=800`, uygulama rezervasyonu 8.000 token idi. Rezervasyon,
sağlayıcının kesin tüketim veya faturalama tavanı değildir. Şirket limiti
200.000 ve altı departmanın 30.000 token limitleri değiştirilmedi.
Uygulamanın UTC günlük hesabında raporlanan token **0**, belirsiz çağrı **1**,
rezerve token **8.000** olarak kaldı.

Önce/sonra hesap eşzamanlılığı 0 / 8, model eşzamanlılığı 0 / 2 ve
`fair_share_active=true` idi. Ücretli işlem başlatılmadı; gözlenen CR farkı
sıfır ve hold yok. ProviderUsage token alanları boş olduğundan gerçek token
tüketimi yine de bilinmiyor.

## Üretim verileri ve son durum

21 tablodaki önceden mevcut kayıtların içerikleri korundu. Yalnız onaylı
bir goal, iki task, bir ProviderUsage ve beklenen MOCK mesaj/audit kayıtları
eklendi. Config, release dosyası ve bütçe limitlerinin özetleri değişmedi.
Eski test veya üretim verisi silinmedi.

Temizlik sonrası `EVREN_ENABLED=false`, `PAID_API_ENABLED=false`;
`approved_model=None`. Daemon worker aynı `d7adefc` imajında running,
restart sayısı 0; veritabanı `SELECT 1` ve servis sağlık kontrolü başarılı.
Kalıcı ücretsiz onay süresi yenilenmedi. SSH sabit sunucu anahtarı ve
parmak izi doğrulaması korundu.

Korumalı sunucu kanıtları ve yedek:
`/var/backups/aisirket/evren-atlas-once-20261128T205521Z`.
Bu dizinde `report.json`, `baseline.json` ve veritabanı dökümü saklanıyor.
Döküm SHA256:
`2dccfb77b9ac2175f3e203e04b999f92bd46de57b1b2f66167a5e0418c8803d7`.

**Tek denemelik onay kullanıldı.** Goal 3 kalıcı tekrar engelidir;
silinmez ve runner değiştirilerek aşılmaz. Başka bir gerçek test için
ayrı kullanıcı onayı ve taze sıfır maliyet/kota/şart kontrolü gerekir.
Yetkilendirilen tek deneme ve raporlama tamamlandı; genel EVREN canlı
çıkarım kabulü başarısız kaldığı için AI-EVREN-02 `partially_implemented`.
