# Hetzner VPS kurulum kılavuzu

Bu kılavuz mevcut Compose uygulamasını tek sunucuda çalıştırır. Sunucu satın
alma, DNS değişikliği ve canlı dağıtım patron onayı gerektirir.

## Sunucu ve erişim

- Güncel yamaları olan Debian 12+ veya Ubuntu 24.04 LTS kullanın. Pilot için
  2 vCPU, 4 GB RAM ve 40 GB disk başlangıç ölçüsüdür. Bellek ve disk kullanımını
  ölçerek boyutlandırın.
- Docker Engine ve Compose v2.24.4 veya daha güncel bir Compose eklentisi kurun.
  Docker servisini açılışta otomatik başlayacak şekilde etkinleştirin.
- Hetzner Cloud Firewall'da SSH'yi yönetici kaynak IP'lerine kısıtlayın.
  HTTPS için 443/TCP açın. Sertifika yönteminiz gerektirirse 80/TCP açın.
  PostgreSQL ve Uvicorn portlarını yayımlamayın.
- Onaylanan Git commit'ini `/opt/aisirket` altında checkout edin. İlk kurulumda
  canlıya çıkmadan önce yerel üretim provasını çalıştırın.

## Yerel yapılandırma

`/etc/aisirket/production.env` dosyasını yalnızca dağıtım kullanıcısının
okuyabileceği izinlerle oluşturun. Değerleri Git'e veya shell geçmişine yazmayın.

```ini
POSTGRES_PASSWORD=
DATABASE_URL=
BOSS_USERNAME=patron
BOSS_PASSWORD=
SESSION_KEY=
TLS_BIND=0.0.0.0
TLS_PORT=443
TLS_CERT_FILE=
TLS_KEY_FILE=
EVREN_ENABLED=false
PAID_API_ENABLED=false
SERPAPI_ENABLED=0
```

PostgreSQL kullanıcısı ve veritabanı varsayılan olarak `aisirket`. Bağlantı
dizesi `postgresql+psycopg://aisirket:<kodlanmış-parola>@db/aisirket`
biçimindedir. İlk başlatma için güçlü patron parolası ve ayrı imza anahtarı
hazırlayın. Mevcut PostgreSQL volume'ü varsa parola değişikliği veritabanında
ayrı bir işlemdir. Sertifika ve özel anahtar için uygulama dışında yönetilen
gerçek dosya yollarını kullanın. DNS adının sertifika ile eşleşmesini sağlayın.
Sertifika yenileme sonrasında proxy'yi yeniden başlatın.

```bash
cd /opt/aisirket
bash scripts/server-compose.sh config --quiet
bash scripts/server-compose.sh up -d --build --wait --wait-timeout 120
bash scripts/server-compose.sh ps
curl --fail --silent --show-error https://<alan-adı>/health
```

Compose üretim profilinde Nginx tek yayımlanan servistir. Kalıcı PostgreSQL
volume'ü görevleri, atamaları ve ayarları saklar. Servislerin
`unless-stopped` politikası proses çöküşünde yeniden başlatmayı sağlar.
Docker daemon'ın çalışır ve açılışta etkin olduğunu izleyin. Bir operatör
servisleri durdurduysa `up -d` ile yeniden başlatır. Docker erişimi ayrıcalıklıdır.

## İzleme ve acil durdurma

Dakikalık HTTPS sağlık kontrolünü uygulamadan bağımsız izleyin. Disk doluluğu,
yedek yaşı, sertifika bitiş tarihi, Docker yeniden başlatma sayılarını ve
PostgreSQL sağlığını alarm koşullarına bağlayın. Panelden **Acil durdur**
kontrolü yeni görev alımını durdurur ve çalışan görevlerin geç sonuçlarını
reddeder. Halihazırda sağlayıcıya ulaşmış bir çağrının tamamlanması sağlayıcıya
bağlıdır. O durumda yeni işler kapalı kalır ve mevcut çağrı kullanım kaydı
uzlaştırılır. Operasyonu yeniden açmadan önce bekleyen işleri inceleyin.

## Yedek, geri yükleme ve güncelleme

```bash
umask 077
AISIRKET_PRODUCTION=1 bash scripts/backup.sh /var/backups/aisirket/snapshot.dump
AISIRKET_PRODUCTION=1 bash scripts/restore-check.sh /var/backups/aisirket/snapshot.dump
```

Yedek dizinini önceden oluşturun. Günlük benzersiz dosya adlarıyla yedek alın,
şifrelenmiş ayrı konumda kopya saklayın ve düzenli geri yükleme provası yapın.
Kontrol betiği ayrı bir geçici veritabanı kurar. Üretim verisini geri yüklemek
için önce yeni bir veritabanında bütünlüğü ve migrasyon uyumunu doğrulayın.
Güncellemeden önce sağlıklı yedek ve mevcut commit SHA'sını kaydedin. Geri
dönüşte uyumlu imajı veya doğrulanmış yedekten hazırlanan ayrı veritabanını
kullanın. Günlük kullanımda `down -v` kullanmayın.

Yerel prova `bash tests/server-smoke.sh` ile çalışır ve ayrı bir Compose
projesi kullanır. Yönetilen bulut CA'sı gerekirse `AISIRKET_CLOUD_CA=1` verin.
Test, HTTPS oturumu, worker yeniden başlatma, kalıcı kuyruk, acil durdurma
ve yedekten geri yüklemeyi kapsar.

## EVREN kullanımı

Ücretsiz erişim ve kullanım şartları önce EVREN_ANALYSIS.md uyarınca
doğrulanmalıdır. Oracle worker, yalnızca ayrı `/etc/aisirket/evren.env` dosyasını salt okunur bağlar. Dosya `root:1000 0640` olmalıdır. `production.env` dosyası `root:root 0600` olarak kalır. Şirket ve ilgili departman için günlük UTC token
limitlerini panelden belirleyin. Başarısız çağrılar otomatik tekrar gönderilmez.
Ücretli çağrı ve sağlayıcı değişikliği patron onayı gerektirir.
