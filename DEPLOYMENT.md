# Dağıtım

Yerel Docker Compose kurulumu için README.md dosyasına bakın. Canlı profil,
HTTPS, ayrı veritabanı rolü ve yönetilen sırlar Faz 13 kapsamındadır.

## Yedekleme

Yerel veritabanı dökümü için `docker compose exec -T db pg_dump -U aisirket
-Fc aisirket > aisirket.dump` çalıştırın. Geri yüklemeyi önce ayrı bir veritabanına
doğrulayın. `docker compose exec -T db createdb -U aisirket aisirket_restore`
ve ardından `docker compose exec -T db pg_restore -U aisirket --exit-on-error
-d aisirket_restore < aisirket.dump` kullanın. Dökümü korumalı bir konumda tutun.
