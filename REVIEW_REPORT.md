# Denetim Raporu — feature/autonomous-workforce

## Yöntem ve model doğrulaması
- Geliştirme: bu Claude Code oturumu. `get_session` ile yapılandırılmış ve son
  servis edilen model `claude-opus-5-5` olarak doğrulandı.
- Bağımsız denetim: ayrı bir denetçi alt ajanı, `model=opus` parametresiyle
  istendi. Alt ajanın gerçekte hangi model sürümünde servis edildiği bu
  oturumdan doğrulanamaz; denetim "bağımsız alt ajan denetimi" olarak raporlanır.
- Denetçi depo dosyalarını değiştirmedi; geçici testlerini yalnız
  `/tmp/claude-0/review/` altında çalıştırdı.

## Tur 1 — commit 04d431b (Faz 1, 2, 4 temel + uçtan uca MOCK)
Karar: **ACCEPT**. Kritik 0, Yüksek 0, Orta 3, Düşük 6.
Denetçinin bağımsız kontrolleri: pytest 70/81 geçti; Ruff, mypy temiz;
`alembic check` modellerin 0013 ile eşleştiğini gösterdi; 0012'ye downgrade
yalnız 6 yeni tabloyu kaldırdı, 21 eski tablo korundu.

| Kod | Önem | Bulgu | Durum |
| --- | --- | --- | --- |
| M1 | Orta | Eski `DELETE /api/goals/{id}/tasks` iptali hedefi sentez/onaya götürüyordu | Düzeltildi: iptal/durdurma → `stopped`, kalan işler iptal |
| M2 | Orta | Plan/sentez görevi 3 denemede ölürse hedef askıda kalıyordu | Düzeltildi: `reconcile` + boşta `sweep` → `failed`/`stopped` |
| M3 | Orta | Gerçek sağlayıcıda lease dolunca token rezervasyonu kalıcı sızıyordu | Düzeltildi: `settle_unknown`, çifte çağrı yok |
| L1 | Düşük | GET reconcile kilitsiz ve eski satırla yazıyordu | Düzeltildi: `lock_operations` + `populate_existing` |
| L2 | Düşük | Rezervasyonlar hedef genelinde serbest bırakılıyordu | Düzeltildi: yalnız kapanan iş öğeleri |
| L3 | Düşük | Yardım yanıtı talep edenin bağımlı işlerine akmıyordu | Düzeltildi: bağımlılık kenarı eklendi |
| L4 | Düşük | Sağlayıcı rezervasyondan fazla token raporlarsa sonradan aşım | Açık — Faz 7'de sağlayıcı tavanıyla kapatılacak |
| L5 | Düşük | `can_use` araç listesi henüz uygulanmıyor | Açık — araç yürütme yok (Faz 9) |
| L6 | Düşük | `/office` çalışan başına ~8 sorgu | Açık — 25 çalışanda kabul edilebilir |

Regresyon testleri: `test_legacy_cancel_stops_goal_instead_of_requesting_approval`,
`test_plan_task_exhausting_attempts_marks_goal_failed`,
`test_lost_real_call_releases_reservation_without_double_call`,
`test_help_answer_feeds_dependent_work`.

## Tur 2 — commit e2fc1be
Karar: **ACCEPT**. M1, M2, M3, L1, L2, L3 denetçi testleriyle yeniden doğrulandı
(pytest 74/81, Ruff, mypy temiz). Yeni bulgular:

| Kod | Önem | Bulgu | Durum |
| --- | --- | --- | --- |
| N1 | Orta | L3 düzeltmesiyle düşen/başarısız yardım talebi ana plan işlerini kaskad iptal ediyordu | Düzeltildi: yardım bağımlılığı bloklamaz; kenar yalnız mesaj kabul edilip çalışan atanınca eklenir |
| N2 | Düşük | 20'den fazla açık hedefte `sweep` bazı hedefleri hiç seçmeyebilirdi | Düzeltildi: yalnız gerçekten askıdaki hedefler, `goal_id` sıralı |
| N3 | Düşük | Acil durdurma, o anda çalışan işi olan hedefi kalıcı `stopped` yapar; yalnız kuyrukta bekleyen hedef devamda sürer | Bilinçli tasarım: çalışan iş iptal edilince sonuç eksik kalır, Atlas eksik raporu onaya sunmaz |
| N4 | Düşük | Eski iptal uç noktası görevsiz (personel bekleyen) hedefi durduramıyordu | Düzeltildi: `POST /api/workforce/goals/{id}/cancel` |
| S1 | Spekülatif | `sweep` istisnası worker'ı düşürebilirdi | Düzeltildi: yalnız istisna türü loglanır |

Regresyon testleri: `test_dropped_help_request_does_not_cancel_core_work`,
`test_workforce_cancel_endpoint_stops_unstaffed_goal`. Tüm paket 76 test + 81 alt
kontrol, Ruff, mypy, Chromium regresyonu geçti.

## Tur 3 — commit e7abd4d
Karar: **ACCEPT**. Kritik, Yüksek ve Orta bulgu kalmadı. N1, N2, N4 denetçi
testleriyle doğrulandı (pytest 76/81, denetçi geçici testleri 12/12, Ruff,
mypy temiz). Düşük notlar kapatıldı: iptal artık ayrı `goals:cancel` insan-yalnız
yetkisini kullanır ve iptal edilen her görev için `audit_logs` kaydı yazar.
Açık kalan Düşük maddeler: L4 (sağlayıcı tavanı, Faz 7), L5 (araç yürütme,
Faz 9), L6 (`/office` sorgu sayısı).

## Faz kabul kararı
Faz 1, Faz 2 (MOCK planlayıcı) ve Faz 4 (temel) **kabul edildi**: otomatik
testler geçti ve bağımsız denetim açık Kritik/Yüksek bulgu bildirmedi. Faz 3,
9, 10 kısmi; Faz 5–8 planlı.

---

# Faz 7 — Çoklu AI sağlayıcı altyapısı

Geliştirme: Sonnet alt ajanı (`model=sonnet` istendi). Denetim: ayrı Opus alt
ajanı (`model=opus` istendi). Alt ajanların servis edildiği model sürümü bu
oturumdan doğrulanamaz. Orkestratör her turda testleri bağımsız yeniden çalıştırdı.

## Tur 1 — commit 91da964
Karar: **REJECT** (1 Yüksek).

| Kod | Önem | Bulgu | Durum |
| --- | --- | --- | --- |
| H1 | Yüksek | EVREN yolu ücretsiz doğrulanan `EVREN_MODEL` yerine `EVREN_MODELS` içindeki doğrulanmamış modeli çağırabiliyordu | Düzeltildi (f1ad09f) |
| M1 | Orta | Şirket bütçesi çağrı başına 8.000 token varsayıyordu; rezervasyon ~35k olabiliyordu | Düzeltildi: gerçek rezervasyonla kontrol, istem 12.000 bayt sınırı |
| M2 | Orta | Reddedilen çağrılar şirket bütçesinde kalıcı 8.000 "belirsiz" sayılıyordu | Düzeltildi: 0 token yazılır |
| L1 | Düşük | Unicode rakamlı Retry-After 429'u yanlış sınıflandırıyordu | Düzeltildi |
| L2 | Düşük | Eski EVREN yolu eşzamanlılık sınırına sayılmıyordu | Düzeltildi; eski yolun breaker güncellemesi yok (belgelendi) |
| L3 | Düşük | Ollama önbellek yanıtında kullanım eksikse çıktı reddediliyordu | Düzeltildi |
| L4 | Düşük | Ollama `localhost` ad çözümlemesine ve proxy'ye açıktı | Düzeltildi: yalnız 127.0.0.1/::1, proxy yok |

## Tur 2 — commit f1ad09f
Karar: **ACCEPT**. pytest 133 test + 155 alt kontrol, Ruff, mypy, alembic check
temiz. Kalan Düşük: R1 (eşzamanlı belirsiz gateway çağrıları şirket toplamında
8.000 sayılıyor), R2 (Ollama belirsiz kullanım) — Atlas LLM planlayıcı işinde
kapatılıyor.

---

# LLM Atlas planlayıcı, Faz 6, 5, 8, 9, 10 — denetim özeti

Geliştirme Sonnet alt ajanlarında (`model=sonnet`), denetim ayrı Opus alt
ajanında (`model=opus`) yapıldı; servis edilen model sürümü bu oturumdan
doğrulanamaz. Orkestratör her birleşimde tam testleri bağımsız yeniden çalıştırdı.

| Kapsam | Commit | Karar | Bulgular ve durum |
| --- | --- | --- | --- |
| LLM Atlas planlayıcı + özet + model tercihi | 2ed3df0 | ACCEPT | 5 Düşük + 1 öneri → 55d35d4'te kapatıldı (ölen plan rezervasyonu, ayrı mesaj, eski bütçe yolu, geçici red yeniden kuyruğa, özet markdown etkisizleştirme, katı yedekleme testi) |
| Faz 6 hafıza | e85ddd0 | ACCEPT | M1 sahte "doğrulanmış" etiketi, M2 izinsiz müşteri iletişim verisi, L1–L3 → e7618e7'de kapatıldı |
| Faz 5 toplantılar + Faz 6 düzeltmeleri | e091e72, e7618e7 | ACCEPT | M1 Türkçe büyük harfle patron onayı atlatma, L1–L4 → 9d8d5c4'te kapatıldı |
| main birleşimi + Faz 8 zamanlamalar | 2325ad8, c3be6a2 | ACCEPT | Çakışma çözümü main'in sıkı EVREN izin listelerini korudu; 5 Düşük → 1c60db2'de kapatıldı |
| Faz 8 düzeltmeleri + kilitsiz `claim()` ön kontrolü | 1c60db2 | ACCEPT | Görev kaçırma yok, boşta kilit 0; M1 eski zamanlayıcı sessizce susuyor → Faz 3 işinde düzeltiliyor |
| Faz 9 araçlar + Faz 10 arayüz | 3cc6db0, 92fa915, ddb5cc7, 0f89b3a | ACCEPT | SSRF matrisi, anahtar sızıntısı, XSS/CSP temiz; M1 araç çağrısında lease kaybı hedefi askıda bırakıyor, L2 rol aracını kaldırma, L3 argüman gizleme → Faz 3 işinde düzeltiliyor |

Orkestratör ek doğrulamaları (0f89b3a): pytest 370 test + 155 alt kontrol,
Ruff, mypy, `node --check`, taze veritabanında Chromium smoke, araç onayı
akışının Playwright ile uçtan uca denenmesi (kayıt `approved`, konsol hatası yok).
Faz 10'un tahmini araç onayı sözleşmesi (`{decision, note}`) gerçek uç noktayla
uyuşmuyordu; `{status}` olarak düzeltildi ve onay metni dış işlem yapılmadığını
belirtecek şekilde değiştirildi.

---

# Son kapsamlı denetim ve N1

Bağımsız Opus denetçisi f0db590'ı inceledi: **ACCEPT** (Kritik/Yüksek 0, Orta 3,
Düşük 8). Bulgular 549fe4b'de kapatıldı; yeniden doğrulamada M1 düzeltmesi yeni
bir **Yüksek** bulgu (N1) getirdi ve karar REJECT oldu: compose üzerinden
aktarılan EVREN/AI değişkenleri Oracle'da `production.env` içindeki eski EVREN
anahtarını worker ortamına taşıyordu.

N1 düzeltmesi (323103b): sağlayıcı ayarları yalnız bağlanan yapılandırma
dosyasından okunur, süreç ortamı bilerek yok sayılır; compose ve Oracle/üretim
üst bindirmelerinden tüm sağlayıcı değişkenleri kaldırıldı. Denetçi `docker
compose config` ile dört birleşimde sızıntı olmadığını, dosya yok/EVREN kapalı/
geçerli yapılandırma durumlarını ve SERPAPI/FIRECRAWL'ın main'in mevcut desenine
uyduğunu doğruladı. Karar: **ACCEPT**, yeni bulgu yok.
Son doğrulama: pytest 398 test + 155 alt kontrol, Ruff, mypy, 17 bağımsız denetim testi.
