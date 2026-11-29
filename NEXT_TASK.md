# Sıradaki iş

Yeni oturumda önce bunu, sonra `WORKFORCE_RELEASE_REPORT.md`,
`AUTONOMOUS_WORKFORCE_ROADMAP.md`, `REVIEW_REPORT.md` ve `WORKFORCE_API.md` oku.

## Durum (29 Kasım 2026)
- Otonom iş gücü fazları 1-10 ve LLM Atlas planlayıcı tamamlandı, bağımsız
  denetimden geçti; `feature/autonomous-workforce` dalında (main'e ileri sarma
  mümkün, **birleştirme bekliyor**). pytest 398 test + 155 alt kontrol.
- Üretim (Oracle) hâlâ `d7adefc` sürümünde: **dağıtım yapılmadı.** Eksik: Oracle
  SSH anahtarı yalnız patronun Windows bilgisayarında, onaylı paket iş akışı yalnız
  patronun GitHub hesabıyla tetiklenir (`approve_oracle`).
- Gerçek EVREN çıkarımı hâlâ başarısız/doğrulanmadı; sunucudaki `evren.env`
  erişimi ve her test için ayrı patron onayı gerekir.

## Sıradaki işlemler
0. `fix/gateway-evren-thinking` PR'ını birleştir, onaylı paket üret, üretime uygula, sonra EVREN'i yeniden aç ve canlı kabulü (Kadıköy hedefi) tekrarla. Düzeltme dağıtılana kadar EVREN kapalı kalmalı. Ardından günlük ücretsiz beyan yenileme betiği ve Groq/NIM ekleme.
1. Dalı main'e birleştir (ileri sarma; patron izniyle) ve GitHub Actions'ın main
   üzerindeki test + native ARM64 koşusunu doğrula (`oracle-arm64-tested` artifact).
2. Patron onayıyla Oracle dağıtımı: yedek al, `alembic upgrade head` (0013→0019),
   sağlık kontrolü; geri alma için `scripts/workforce-rollback-prepare.sql`.
   Sonrasında şirket günlük token bütçesini (`PUT /api/token-budgets/0`) tanımla.
3. Gerçek sağlayıcı: ayarlar yalnız worker'a bağlı yapılandırma dosyasında
   (`evren.env`); ücretsiz doğrulama 24 saatte bir yenilenir. Ayrı patron onayıyla
   tek kontrollü EVREN denemesi (EVREN_CLAUDE_REVIEW.md'deki minimal istek).
4. Gerçek veri kaynakları (SerpAPI/Firecrawl) ve dış işlem adaptörleri ayrı onayla.

## Kurallar
Ücret, canlı dağıtım ve dış iletişim patron onayı ister. Force push yok.
Üretim verisi silinmez; eski veritabanı ve yedekler saklanır.
