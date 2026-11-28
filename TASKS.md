# İş listesi

| Kimlik | Faz | Öncelik | Durum | Bağımlılık | Kabul ve kanıt | Dosyalar / eksikler |
| --- | --- | --- | --- | --- | --- | --- |
| AUDIT-01 | 00 | P0 | tested | — | Git ve çalışma ortamı incelendi | AGENTS, MASTER_PLAN, PROGRESS |
| CORE-01 | 01 | P0 | partially_implemented | AUDIT-01 | PostgreSQL üzerinde giriş, 6 departman, 25 profil doğrulandı | backend, migrations, compose, web; genişletilmiş profil ve yetki yönetimi bekliyor |
| QUEUE-01 | 02 | P0 | tested | CORE-01 | Görev, bağımlılık, tekrar, kurtarma ve iptal doğrulandı | backend/workflow.py, backend/worker.py, tests/test_company.py |
| AI-01 | 03 | P0 | partially_implemented | QUEUE-01 | Şema doğrulamalı plan, rezervasyon ve kapalı ücretli sağlayıcılarla çalışma | backend/gateway.py ve tests/test_gateway.py; EVREN departman yürütme ve UTC token bütçeleri simülasyonda; metadata GET doğrulandı, genel canlı çıkarım/departman doğrulaması açık |
| AI-EVREN-02 | 03 | P1 | partially_implemented | AI-01, DEPLOY-ORACLE-02 | 28 Kasım 2026 23:55: kullanıcı onaylı tek gerçek POST 5.317,89 ms sonunda http_error; retry 0, onay kullanıldı. Goal 3 / task 5 ve 6 done, kaynak MOCK; EVREN başarısı yok. Tokenlar null/bilinmiyor; 8.000 rezervasyon korundu, önce/sonra CR farkı 0. Metadata GET, simülasyon ve hazırlık kontrolleri geçti | EVREN_SMOKE_RESULT.md, EVREN_ANALYSIS.md, EVREN_SMOKE_PLAN.md, scripts/evren-atlas-smoke.py, TEST_REPORT.md; genel canlı çıkarım kabulü başarısız/açık, yeni test ayrı onay ister. Goal 3 silinmez; kalıcı EVREN false, servis sağlıklı, eski veriler/config/bütçeler korundu |
| DISC-01 | 04 | P0 | tested | CORE-01 | Yerel keşif, CSV, tekilleştirme ve puanlama | backend/discovery.py, migrations/versions/0003_business_discovery.py; canlı kontroller açık |
| CRM-01 | 05 | P0 | tested | DISC-01 | Aday, taslak, karar ve opt-out API testinden geçti | backend/api.py, migrations/versions/0004_lead_and_proposal_workflow.py; sabit pilot katalog ve Kanban doğrulandı; canlı görüşme ve düzenlenebilir katalog açık |
| DEMO-01 | 06 | P0 | tested | DISC-01 | Mobil HTML önizleme ve üç şablonun ZIP çıktısı | backend/demo.py; QR, ekran görüntüsü ve proje alanları açık |
| JOB-01 | 07 | P0 | tested | CORE-01 | Kaynak bağlantılı fırsat ve beceri eşleştirme | backend/opportunities.py; canlı kaynak, CV ayrıştırma ve başvuru takibi açık |
| FIN-01 | 08 | P0 | tested | CRM-01 | Eşzamanlı bütçe kontrolü ve tahsilat ayrımı | backend/finance.py; AI gider entegrasyonu ve performans görünümü açık |
| COMMS-01 | 09 | P0 | tested | CRM-01 | İzin ve onay kontrollü mock görüşme | backend/api.py; canlı sağlayıcılar açık |
| OPS-01 | 10 | P0 | tested | QUEUE-01 | Zamanlama ve acil durdurma | backend/workflow.py; bütçe uyarıları ve günlük raporlar açık |
| UX-01 | 11 | P1 | tested | OPS-01 | Panel yönetim akışı Chromium ile doğrulandı | web/app.js; ayrıntılı profil ve finans ekranı açık |
| SEC-01 | 12 | P1 | tested | UX-01 | Şirket izolasyonu, regresyon ve temiz pip-audit sonucu | tests/test_tenant_security.py; canlı entegrasyon güvenlik testi açık |
| DEPLOY-01 | 13 | P1 | tested | SEC-01 | Yerel TLS, Secure çerez ve yedek geri yükleme | infra/compose.production.yaml; Hetzner kılavuzu ve worker restart provası hazır; canlı dağıtım açık |
| DEPLOY-ORACLE-02 | 13 | P1 | tested | DEPLOY-01 | 28 Kasım 2026: onaylı d7adefc checkout ve web/worker revision eşleşmesi; korumalı yedek, eski DB'nin saklanması, 21 tabloda satır/içerik eşitliği, sunucuda sertifika doğrulamalı HTTPS ve patron oturumu, Windows yerel SSH tünelinden panel/sağlık erişimi geçti; gerçek sağlayıcı çağrısı yapılmadı | deploy/oracle/oracle-windows.ps1, deploy/oracle/ORACLE_WINDOWS_FALLBACK.md, TEST_REPORT.md; genel canlı EVREN/pilot işleri açık |
| PILOT-01 | 14 | P1 | partially_implemented | DEPLOY-01 | Kaynak inceleme ve ölçüm raporu test edildi | PILOT.md, backend/pilot.py; 10 kayıtlık izinli alım testte; gerçek kaynak BLOCKED |
| SAAS-01 | 15 | P1 | implemented | PILOT-01 | Mimari yol haritası hazır | SAAS_ROADMAP.md; uygulama pilot doğrulamasına bağlı |
