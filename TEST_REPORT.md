# Test raporu

Python 3.12 ve PostgreSQL 17 üzerinde `pytest -q` altı test yürüttü.
Altısı geçti. Migrasyonlar bağımsız test veritabanlarında yükseltildi,
geri alındı ve tekrar yükseltildi. Starlette, AnyIO için bir deprecation
uyarısı verdi. Ruff, mypy, pip check ve JavaScript sözdizimi kontrolü geçti.

Ayrı Docker Compose HTTP kontrolünde panel varlıkları, giriş, organizasyon,
emir, worker sonucu ve çıkış doğrulandı. PostgreSQL dökümü ayrı bir veritabanına
geri yüklendi ve 25 çalışan kaydı okundu.

Chromium ve Playwright ile patron giriş, 6 departman, 25 profil, emir gönderme,
mock görev sonucu ve çıkış doğrulandı.

Bağımlılık CVE taraması, canlı entegrasyonlar ve V7.0
E2E A–F senaryoları henüz yürütülmedi.

Faz 03 Ollama yönlendirme güncellemesinde sekiz pytest testi geçti. Başarılı
ve 503 yanıtları taklit edildi. Gerçek Ollama servisi kullanılmadı.
