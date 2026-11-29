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
