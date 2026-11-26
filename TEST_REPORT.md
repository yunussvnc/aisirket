# Test raporu

Python 3.12 ve PostgreSQL 17 üzerinde `pytest -q` dört test yürüttü.
Dördü geçti. Migrasyonlar bağımsız test veritabanlarında yükseltildi,
geri alındı ve tekrar yükseltildi. Starlette, AnyIO için bir deprecation
uyarısı verdi. Ruff, mypy, pip check ve JavaScript sözdizimi kontrolü geçti.

Ayrı Docker Compose HTTP kontrolünde panel varlıkları, giriş, organizasyon,
emir, worker sonucu ve çıkış doğrulandı. PostgreSQL dökümü ayrı bir veritabanına
geri yüklendi ve 25 çalışan kaydı okundu.

Tarayıcı otomasyonu, bağımlılık CVE taraması, canlı entegrasyonlar ve V7.0
E2E A–F senaryoları henüz yürütülmedi.
