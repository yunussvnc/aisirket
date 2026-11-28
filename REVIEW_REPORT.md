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

## Tur 2 — düzeltmeler
Sonuç bu bölüme denetçi yanıtından sonra yazılır.
