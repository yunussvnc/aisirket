# İş listesi

| Kimlik | Faz | Öncelik | Durum | Bağımlılık | Kabul ve kanıt | Dosyalar / eksikler |
| --- | --- | --- | --- | --- | --- | --- |
| AUDIT-01 | 00 | P0 | tested | — | Git ve çalışma ortamı incelendi | AGENTS, MASTER_PLAN, PROGRESS |
| CORE-01 | 01 | P0 | partially_implemented | AUDIT-01 | PostgreSQL üzerinde giriş, 6 departman, 25 profil doğrulandı | backend, migrations, compose, web; genişletilmiş profil ve yetki yönetimi bekliyor |
| QUEUE-01 | 02 | P0 | tested | CORE-01 | Görev, bağımlılık, tekrar, kurtarma ve iptal doğrulandı | backend/workflow.py, backend/worker.py, tests/test_company.py |
| AI-01 | 03 | P0 | not_started | QUEUE-01 | Şema doğrulamalı plan, rezervasyon ve kapalı ücretli sağlayıcılarla çalışma | Canlı sağlayıcılar ve Atlas odası bekliyor |
| REVENUE-01 | 04–10 | P0 | not_started | AI-01 | Keşif, satış, CRM, demo, freelance, finans ve operasyon senaryoları | E2E A–F bekliyor |
| RELEASE-01 | 11–15 | P1 | not_started | REVENUE-01 | UX, güvenlik, dağıtım, pilot ve SaaS kapıları | Tarayıcı ve bağımlılık güvenlik taraması bekliyor |
