# Dağıtım

Yerel Docker Compose kurulumu için README.md dosyasına bakın. Canlı profil,
HTTPS, ayrı veritabanı rolü ve yönetilen sırlar Faz 13 kapsamındadır.

## Yedekleme

Yerel veritabanı dökümü için `docker compose exec -T db pg_dump -U aisirket
-Fc aisirket > aisirket.dump` çalıştırın. Geri yüklemeyi önce ayrı bir veritabanına
doğrulayın. `docker compose exec -T db createdb -U aisirket aisirket_restore`
ve ardından `docker compose exec -T db pg_restore -U aisirket --exit-on-error
-d aisirket_restore < aisirket.dump` kullanın. Dökümü korumalı bir konumda tutun.

## Yerel HTTPS provası

Üretime benzer profili ayrı bir Compose proje adıyla çalıştırın. Korumalı
bir ortam dosyasında `POSTGRES_PASSWORD`, ona karşılık gelen
`DATABASE_URL`, `BOSS_PASSWORD`, `SESSION_KEY`, `TLS_CERT_FILE` ve
`TLS_KEY_FILE` tanımlayın. Dosya yolları Compose işleminin okuyabildiği mutlak
yollar olmalı. Uzak sunucuya açılacak kurulum için güvenilir bir TLS sertifikası
ve planlanan alan adı gerekir.

```sh
docker compose --project-name aisirket-tls --env-file /secure/aisirket.env \
  -f compose.yaml -f infra/compose.production.yaml up -d --build --wait
```

Bulut proxy CA paketi gerekiyorsa baz dosyadan sonra
`-f infra/compose.cloud.yaml` ekleyin. Varsayılan bağlama loopback üzerinde
8443 portudur. Sağlık kontrolünü TLS sertifikasının zincirini doğrulayarak
`/health` üzerinde çalıştırın. HTTPS profilinde uygulamanın düz HTTP portu
host'a yayımlanmaz. Oturum uç noktasına Nginx hız sınırı uygulanır.

Yerel geliştirme veritabanı için `bash scripts/backup.sh dosya.dump` ve
`bash scripts/restore-check.sh dosya.dump` kullanın. İkinci betik geçici bir
veritabanında deneme geri yüklemesi yapar. Dağıtım geri dönüşünden önce
uygulama imaj sürümünü ve migrasyon uyumluluğunu kaydedin. Uyumsuz bir şema
için yedeği ayrı bir veritabanına yükleyip doğruladıktan sonra bağlantı
hedefini değiştirin.

Hetzner VPS profili, test komutu ve işletim adımları
[SERVER_SETUP.md](SERVER_SETUP.md) dosyasındadır.

Oracle Always Free ARM64 için ayrı profil ve adımlar
[ORACLE_DEPLOYMENT.md](ORACLE_DEPLOYMENT.md) dosyasındadır.

## Onaylı dış iletişim ortam değişkenleri

E-posta kanalı için `/secure/aisirket.env` içine eklenir (değerler repoya yazılmaz; yalnız web servisi okur,
değişiklikten sonra web yeniden başlatılır). Her mesaj patron onayıyla gider; otomatik gönderim yoktur.

- `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`: Gmail SMTP (smtp.gmail.com:465) hesabı ve Google "uygulama şifresi".
  İkisi de yoksa e-posta kanalı panelde "yapılandırılmadı" görünür ve gönderim reddedilir.
- `OUTREACH_SENDER_NAME`, `OUTREACH_COMPANY`: gönderen imzası (zorunlu; eksikse e-posta gönderimi `sender_missing`
  ile reddedilir). `OUTREACH_PHONE`: isteğe bağlı imza satırı.
- `OUTREACH_DAILY_LIMIT`: şirket başına günlük (Türkiye günü, UTC+3) e-posta gönderim sınırı, varsayılan 20.

WhatsApp için yapılandırma gerekmez: onaylı taslak için `wa.me` bağlantısı açılır ve patron kendi telefonundan gönderir.

Geri dönüş notu: migration 0021 `downgrade` işlemi yenilemeye bağlı olmayan (genel) iletişim taslaklarını SİLER;
`sending`/`unknown`/`failed` taslaklar `rejected`, `sent` taslaklar `sent_manual` olur. Geri dönüşten önce yedek alın.
