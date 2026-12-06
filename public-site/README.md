# ButikAI genel web sitesi

Next.js 16.5 / React 19 tanıtım sitesi; AI Company OS yönetim panelinden ayrıdır.
Yayındaki `butikai-app.vercel.app` projesinin kaynakları Vercel deployment
`dpl_2NjZzZcbv1ZRRHqdupoXmgCM3QDU` üzerinden 4 Aralık 2026'da kurtarıldı.
Deployment metadata kaynak commit'i `ffb980d5e3f39354ff7766973ffc1742d0b5140c`
olarak bildiriyordu; Vercel projesinin GitHub bağlantısı yoktu. Bu klasör artık
`yunussvnc/aisirket` içinde sürümlenir. Gerçek `.env` dosyası indirilmedi.

## Geliştirme ve doğrulama

```
npm ci
npm run dev
npm run lint
npm run build
npm start -- --hostname 127.0.0.1 --port 3092
```

Python Playwright kurulu bir ortamdan, e-posta kimlik bilgisi OLMAYAN yerel
üretim sunucusuna karşı `python tests/browser_acceptance.py` çalıştırılır.
Başarı/hata arayüzü ağ taklidiyle denenir; gerçek SMTP gönderimi sayılmaz.
Gerçek gönderim ayrıca kendi alıcı adresinde kabul edilmelidir.

Örnek siteler: `python scripts/build_client_sites.py` ardından
`python scripts/export_examples.py` önizlemeleri `public/ornekler` altına kopyalar.
`/ornekler` galerisi yalnız 6 kurgu sektör demosunu listeler. Salon önizlemeleri
`/ornekler/<slug>` adresinde listelenmez, X-Robots-Tag ve meta ile noindex kalır;
bağlantı yalnız ilgili işletmeye gönderilir.

Ana sayfa sahne motoru için aynı sunucuya karşı `node tests/home-cine-browser.mjs`
çalıştırılır (Chrome gerekir). Sahne fotoğrafları `public/scenes`, künyeleri
`src/config/scene-credits.json`; fontlar ve OFL lisansları `public/fonts` altındadır.

## E-posta

Genel adres: `yunusemree.sevinc@gmail.com`. İletişim ve veri silme sayfaları
aynı yapılandırmayı kullanır. Yalnız sunucuya `GMAIL_ADDRESS` ve
`GMAIL_APP_PASSWORD` uygulama şifresi verildiğinde Gmail SMTP465/TLS kullanılır.
Alternatif olarak mevcut Resend yapılandırması desteklenir; Gmail önceliklidir.
`CONTACT_TO_EMAIL` sabit sunucu ayarıdır, ziyaretçi alıcı seçemez; ziyaretçi
adresi yalnız Reply-To olur. Sırları NEXT_PUBLIC değişkenlerine koymayın.
Taşıyıcı yoksa 503; başarısızlıkta taslak korunur, başarı taklidi yapılmaz.
IP başına 5/15 dakika ve tek süreç toplam 15/15 dakika sınırı var; çoklu
replikada ortak sayaç gerekir. Belirsiz SMTP hatası otomatik yeniden denenmez.

## Oracle ve alan adı

`deploy/compose.yaml` ayrı proje ve ağ kullanır; site yalnız 127.0.0.1:8092'ye
açılır. `SITE_MAIL_ENV` yalnız site için seçilmiş Gmail anahtarlarını içeren,
root600 dosyaya işaret etmelidir; AI OS'nin tüm ortamını bu servise vermeyin.
`SITE_RELEASE`, `PUBLIC_SITE_URL`, `SITE_DOMAIN`, `ORACLE_LAN_IP` gereklidir.
Üretim Docker çıktısı `standalone/server.js` ile çalışır.

Alan adı alınmadan `edge` profili açılmaz. Alan adı DNS A kaydı Oracle IP'sine
yönlendirilir; OCI güvenlik listesinde TCP80/443 izinleri ayrıca kontrol edilir.
`docker compose --profile public up -d` yalnız bu siteyi yayınlar. Caddy,
Oracle LAN adresine bağlanır; Tailscale443/özel panel ve Funnel8443 Instagram
yollarına dokunmaz. İstemcinin X-Real-IP başlığı proxy tarafından değiştirilir.
Alan adı değişince PUBLIC_SITE_URL build arg ile yeniden derleme gerekir;
NEXT_PUBLIC değerleri üretim derlemesine gömülür.

Geri dönüş: önceki `SITE_RELEASE` ve aynı alana ait önceki build ile yalnız
website servisini yeniden oluşturun; mevcut sertifika volume'lerini silmeyin.
Genel erişimi kapatmak için yalnız bu Compose projesinin `edge` servisini durdurun.
Alan adı satın alma ve otomatik yenileme somut fiyat onayından sonra yapılır.
