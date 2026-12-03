# Instagram bağlantısı: kendi hesap pilotu

## Canlı durum — 3 Aralık 2026

En güncel sosyal sürüm447de34/migration0024 ile onaylı içerik yayını ve yeni
DM'lere otomatik AI açıldı (günlük25); detay SOCIAL_MEDIA_PLAN.md. İlk görsel
somut görsel/metin onayıyla yayımlandı: https://www.instagram.com/p/DgfhA2Ylu8e/ .
Eski test yanıtı kullanıcı tarafından görüldü. Aşağıdaki send-disabled/0018775
notları ilk bağlantı fazının geçmişidir. Satış e-postası gönderimi hâlâ kapalı.
Yeni otomatik AI DM'nin gerçek kullanıcı testi henüz sonuçlanmadı.

Son ek kabul: Meta callback/messages ve hesap aboneliği tamamlandı. Kullanıcının
"merhaba test" mesajı id=2 ile kalıcı alındı. Kullanıcının açık onayladığı tek
test yanıtı aynı alıcıya bir kez gönderildi; Meta message_id verdi, DB sent.
Instagram uygulamasındaki görünme/teslim teyidi henüz alınmadı. Genel gönderim
kapalı kalır; bu tek test otomatik müşteri yanıtı veya içerik yayını izni değildir.

Patronun açık onayıyla 0018775 Oracle'a dağıtıldı; migration 0023, web/worker
aynı sürüm, restart0. CI 47128735606 tamamı geçti: 764 test +155 alt kontrol,
Ruff/mypy, iki mimaride tarayıcı ve üretim provası. Korunan yedek:
`/var/backups/aisirket/instagram-before-20261203T145205Z`.

**Çalışan Callback URL:** `https://aisirket.tail307546.ts.net:8443/webhooks/instagram`

Genel DNS IPv4 adresine zorlanarak (MagicDNS kullanılmadan) TLS, doğru challenge
200, yanlış token/imza403, imzalı boş bildirim200 ve altı özel yol404 doğrulandı.
443 yönetim paneli tailnet-only kalır. Funnel8443 yalnız webhook'u geçirir.
Gönderimler kapalı; Meta uygulama callback/messages kaydı ve hesap aboneliği henüz
yapılmadı; gerçek mesaj0. Aşağıdaki aday/kurulum adımları bu kurulumun geçmiş
prosedürüdür. Yeniden kurulum için açık canlı kapsam/onay ve yedek gereklidir.

**Kalan Meta adımı:** 3.Configure webhooks'u aç, bu Callback ve korumalı yerel
env dosyasındaki verify token ile doğrula/kaydet; messages seç, ardından hesap
Webhook Subscription'ı aç. App seviyesinde webhook oluşturma Graph API tarafından
desteklenmez; Dashboard kullanılır. Hesap /subscribed_apps ayrı bir işlemdir.

Güncel seçim: kullanıcının 3 Aralık ekranı **Birleşik Giriş / Unified Login**.
Resmî API'ye yapılan salt okunur gerçek kimlik çağrısında `butikai.app` ve
`17841441636441056` doğrulandı. Bu nedenle `INSTAGRAM_API_MODE=unified` ve
`graph.facebook.com` kullanılır. Eski Instagram Login modu ayrıca desteklenir.

## Hazır kapsam ve kabul kapıları

- İmzalı `GET/POST /webhooks/instagram`, 256.000 bayt sınırı, yanlış hesap/echo/okundu filtreleri.
- Migration 0023 ile kalıcı gelen kutusu; aynı hesap+mesaj için PostgreSQL unique/upsert.
- Panel > Satış ve CRM > Instagram: durum, son 50 mesaj, Atlas'a taslak görevi,
  patronun yazdığı metni onayla/gönder. Atlas görevi en fazla 4 çağrı/12.000 token,
  araç çağrısı 0; mevcut model/bütçe kuralları uygulanır. Otomatik DM yok.
- DM metni en fazla 1000 UTF-8 bayt, 24 saatlik yanıt penceresi. Gönderimden önce
  kalıcı `sending` rezervasyonu; başarı `sent`, belirsizlik `unknown`. Hiçbir deneme
  otomatik tekrarlanmaz; `sending/unknown` için Instagram uygulamasından kontrol gerekir.
- Varsayılan gönderim kapalı, şirket izolasyonu ve acil durdurma denetimi.
- Bu faz içerik/Reels yayımlama, OAuth müşteri hesabı bağlama veya WhatsApp canlı
  otomasyonu değildir. Medya gelen kutusunda tür etiketiyle görünür; URL indirilmez.

## Sırlar (yalnız sunucu)

Gerçek Access Token / App Secret / verify token sohbet veya GitHub'a yazılmaz.
Sunucudaki mevcut dağıtım env dosyasına, sahibi root ve 0600 izinli olarak eklenir.
Providerlara ait `/etc/aisirket/evren.env` dosyası değiştirilmez.

```dotenv
INSTAGRAM_ENABLED=1
INSTAGRAM_SEND_ENABLED=0
INSTAGRAM_COMPANY_ID=<gerçek companies.id>
INSTAGRAM_ACCOUNT_ID=17841441636441056
INSTAGRAM_GRAPH_VERSION=v27.0
INSTAGRAM_API_MODE=unified
INSTAGRAM_ACCESS_TOKEN=<Birleşik Giriş panelinden alınmış sistem kullanıcısı tokeni>
META_APP_SECRET=<webhook imzasını oluşturan Meta uygulamasının app secret değeri>
META_WEBHOOK_VERIFY_TOKEN=<secrets.token_urlsafe(48) ile üretilen rastgele sır>
```

App ID `1475913634744757` ve config ID `2309007073289960`, kullanıcı tarafından
bildirildi; bu sürüm manuel token bağlantısı kullandığından kod bunları kullanmaz.
Hesap ID'si Meta kimlik testiyle doğrulandı. Birleşik Girişte izinler
`instagram_basic` ve `instagram_manage_messages`; token Graph Facebook'ta kullanılır.
`/me` Instagram hesabı değildir; kimlik doğrulaması `/me/assigned_instagram_accounts`
ile yapılır. Eski Instagram Login için `INSTAGRAM_API_MODE=instagram`, Instagram
User token ve `instagram_business_*` izinleri gerekir; host `graph.instagram.com` olur.

`docker compose config` veya `docker inspect` çıktısını paylaşma; ortam sırlarını
gösterebilirler. Uvicorn erişim günlüğü kapalı, webhook Nginx erişim günlüğü kapalı:
Meta GET doğrulamasındaki `hub.verify_token` URL sorgusuna yazılır.

## Alan adı olmadan aday genel adres

Mevcut `https://aisirket.tail307546.ts.net` 443 paneli tailnet içinde kalır.
`infra/compose.meta-public.yaml` ayrı Nginx'i yalnız `127.0.0.1:8091` portuna bağlar;
yalnız tam `/webhooks/instagram` yolu geçer, diğer bütün yollar 404 döner.

Canlı sürüm ve env hazır/onaylı olduktan sonra ayrı geçit açıkça başlatılır:

```sh
sudo env AISIRKET_TARGET=oracle AISIRKET_META_PUBLIC=1 bash scripts/server-compose.sh up -d meta-public
```

Sonraki public geçit yönetim komutları da `AISIRKET_META_PUBLIC=1` kullanır;
profil sayesinde normal `up` işlemi geçidi kendiliğinden açmaz.
Mevcut Serve ayarı kaydedilip karşılaştırılarak şu Funnel adayı uygulanır:

```sh
sudo tailscale funnel --bg --https=8443 http://127.0.0.1:8091
```

Aday Callback URL:
`https://aisirket.tail307546.ts.net:8443/webhooks/instagram`

Bu adres canlı durumda yukarıdaki testlerden GEÇTİ; Meta Dashboard doğrulaması
henüz YAPILMADI. Yeniden kurulumda Funnel tailnet politikası ve
tarayıcıdan kullanıcı onayı isteyebilir. Meta'nın bu portlu URL'yi doğrulaması gerçek
kabul koşuludur. Kabul edilmezse özel alan adında 443 veya 443'te sadece public
geçit ve panelin özel başka porta alınması ayrıca planlanır. Tüm panel doğrudan
Funnel'a bağlanmaz. Funnel reset veya mevcut 443 Serve ayarını silme yapılmaz.

Geri alma yalnız bu public servisi/8443 Funnel'ı kapatır:
`sudo tailscale funnel --https=8443 off`. 443 özel panel korunur.

## Meta paneli ve gerçek kabul (henüz yapılmadı)

1. Gerçek token ile moda uygun host ve kimlik/izin kontrolü; Birleşik Girişte
   `graph.facebook.com/me/assigned_instagram_accounts`, `instagram_basic` ve
   `instagram_manage_messages` kullanılır. Bu hesabın kimlik kontrolü geçti;
   mesaj yazma izni ancak gerçek DM kabulüyle doğrulanmış sayılır.
2. Sunucu sırları girilir, migration uygulanır; `INSTAGRAM_SEND_ENABLED=0` korunur.
3. Genel uçta geçerli TLS, doğru challenge 200/düz metin, yanlış token/imza 403;
   `/`, `/api/organization`, `/docs`, `/assets/app.js` 404 kontrol edilir.
4. Meta Callback URL + aynı verify token girilir; `messages` alanı seçilir.
   Uygulama webhook seçimi ve hesabın uygulama aboneliği AYRI adımlardır.
   `/{ig_user_id}/subscribed_apps` aboneliği panelden veya kontrollü API isteğiyle
   tamamlanır. Gerçek hesapta doğrulanmadan abonelik hazır sayılmaz.
5. Başka izinli test hesabından DM gönderilir; panelde bir kayıt görünür, tekrar
   teslim tek kayıt kalır. Acil durdurma/yanıt süresi doğrulanır.
6. Atlas düğmesi görev oluşturur; sonuç Komuta'dan incelenir. Gerçek AI sağlayıcısı
   kullanım/bütçe kurallarına tabidir; mock sonuç canlı AI başarısı sayılmaz.
7. Patronun kendi test hesabına tek yanıt için açık onayıyla gönderim açılır,
   panelden onaylanan metin gönderilir ve Instagram uygulamasında teslim görülür.
8. Genel kullanıcı erişiminde Meta Live/Review/işletme doğrulaması gereksinimleri
   panelin istediği seviyede tamamlanır. Tester başarısı herkese açık kabul değildir.

Manuel token akışında Redirect URL gerekmez. Gerçek OAuth ucu uygulanmadan sahte
bir dönüş adresi girilmez. Token süresi dolduğunda şu an sunucuda güvenli yenileme
gerekir; otomatik yenileme bu teslimde yoktur.

## Resmî dayanaklar (3 Aralık 2026)

- https://developers.facebook.com/documentation/instagram-platform/webhooks/setup
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/get-started
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/permissions
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/messaging-api
- https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login
- https://tailscale.com/docs/features/tailscale-funnel
