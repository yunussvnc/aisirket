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
değişiklikten sonra ilgili servisler yeniden oluşturulur). Manuel gönderim patron onayı ister.
Satış hattının otomatik gönderimi ayrı anahtarla açılır ve varsayılan olarak kapalıdır.

- `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`: Gmail SMTP (smtp.gmail.com:465) hesabı ve Google "uygulama şifresi".
  İkisi de yoksa e-posta kanalı panelde "yapılandırılmadı" görünür ve gönderim reddedilir.
- `OUTREACH_SENDER_NAME`, `OUTREACH_COMPANY`: gönderen imzası (zorunlu; eksikse e-posta gönderimi `sender_missing`
  ile reddedilir). `OUTREACH_PHONE`: isteğe bağlı imza satırı.
- `OUTREACH_DAILY_LIMIT`: şirket başına günlük (Türkiye günü, UTC+3) e-posta gönderim sınırı.
  Varsayılan `0` = **sınırsız**: bulunan her uygun işletmeye aynı gün e-posta gider. Pozitif sayı verilirse
  o kadar gönderimden sonra gün sonuna kadar durur. Sınırsızken de gönderimler hafta içi 11:30–17:00
  penceresinde, iki mail arası 3–9 dk aralıkla gider ve son 20 gönderimde bounce oranı %20'yi aşarsa
  hat kendini otomatik duraklatır.

WhatsApp için yapılandırma gerekmez: onaylı taslak için `wa.me` bağlantısı açılır ve patron kendi telefonundan gönderir.

Geri dönüş notu: migration 0021 `downgrade` işlemi yenilemeye bağlı olmayan (genel) iletişim taslaklarını SİLER;
`sending`/`unknown`/`failed` taslaklar `rejected`, `sent` taslaklar `sent_manual` olur. Geri dönüşten önce yedek alın.

## Satış hattı (0022)

`SALES_PIPELINE_ENABLED=1` worker'da keşif, e-posta zenginleştirme, taslak,
deterministik Atlas kural denetimi, gelen kutusu ve akşam raporunu çalıştırır.
İstanbul saatine göre hafta içi 09:00 keşif, 10:00 zenginleştirme, 11:00 taslak,
18:00 rapor; gelen kutusu 30 dakikada bir okunur. Kaçırılan aşamalar aynı gün
worker boşaldığında işlenir. Atlas kapısı bu hatta model çağrısı yapmaz.

İlk açılışta `SALES_AUTO_SEND_ENABLED=0` ve şirketin `sales_pipeline_state.auto_send=false`
değerleri birlikte doğrulanmalıdır: ortam veya panel bayrağından biri açık olursa
otomatik gönderim açılır. Kapalıyken onaylı taslaklar kuyrukta bekler; patrona
rapor/yanıt bildirimleri e-posta gönderebilir. Manuel gönderim ayrı bir işlemdir.
`BOSS_NOTIFY_EMAIL` patronun adresi, `PANEL_URL` panel bağlantısıdır; bildirim
adresi verilmezse Gmail hesabı kullanılır. SMTP ve IMAP için aynı uygulama şifresi
worker'a da aktarılır. Gerçek keşif mevcut SerpAPI/Firecrawl yapılandırması ve
kotalarına tabidir; yapılandırılmamış keşif atlanır.

Gönderim açılırsa yalnız hafta içi 11:30–17:00 arasında, günlük sınırla ve
3–9 dakika aralıkla çalışır. Tek takip en erken üç gün sonra hazırlanır.
Gelen kutusu gönderimden önce işlenir; kuyruktaki takip için yanıt/çıkış ve
içerik kuralları gönderim öncesi yeniden denetlenir. Belirsiz SMTP sonucu
otomatik tekrarlanmaz; bu mesaja gelen yanıt yine eşleştirilir.

Dağıtımdan önce yedek, test edilmiş ARM64 paket ve canlı dağıtım onayı gerekir.
`0022` geri alındığında satış hattı durum/aşama/yanıt tabloları silinir;
eski veritabanı ve yedek saklanmalıdır. Kabul: web/worker aynı SHA, migration
0022, sağlık başarılı, panelde hat durumu ve otomatik gönderim KAPALI,
kuyruktaki taslakta `approved` durumu ve dış müşteriye gönderim 0.
