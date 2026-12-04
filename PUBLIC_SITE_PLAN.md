# ButikAI genel site ve Oracle alan adı — PUBLIC-SITE-01

4 Aralık 2026. Patron yayımdaki siteyi inceleme, GitHub'da eksiklerini tamamlama,
kendi Oracle sunucusunda alan adıyla çalıştırma istedi. Tercih: en ucuz alan adı.
Ücret için somut toplam ayrıca onaylanmalıdır; satın alma yapılmadı.

## Kaynak ve yapılan iş

`butikai-platform` eski Python satış deposudur; yayımdaki web kaynağı değildir.
Vercel `butikai-app` projesinde GitHub link=null, deployment gitSource=null.
Kaynak, kendi CLI oturumuyla deployment dpl_2NjZzZcbv1ZRRHqdupoXmgCM3QDU
dosya API'sinden kurtarıldı. Bildirilen kaynak SHA ffb980d5e3f39354ff7766973ffc1742d0b5140c.
49 kaynak dosyası (tsbuildinfo hariç), gerçek sır dosyası indirilmedi.
`public-site/` artık bu checkout içinde sürümlenir; .next/node_modules/env dışlanır.

- Kullanıcı onaylı gerçek Gmail adresi iletişim/footer/yasal sayfalarda.
- Yanlış butikai.vercel.app canonical/sitemap/paylaşım adresi düzeltildi.
- Web sitesi projesine odaklanan TR/EN ana metin; entegrasyon durumu doğru:
  kendi Instagram pilotu, WhatsApp API kapalı, halka açık OS demo simülasyonu.
- Gmail465/TLS sunucu adaptörü + mevcut Resend alternatifi. Alıcı sunucu sabiti;
  HTML escape, Reply-To, sınırlı gövde, origin ve süreç/IP hız kontrolleri.
- Form hata halinde metni korur, taşıyıcı yoksa503; sahte başarı yok.
- Ayrı standalone Docker, loopback8092, alan adına özel Caddy; özel panel ve
  mevcut Instagram Funnel8443 değiştirilmez. SMTP sırları frontend'e girmez.
- Ayrı GitHub Actions web lint/build/Chromium kabulü eklendi.

## Kabul ve gerçek sonuçlar

Yerel Windows/Node22: npm ci geçti; son npm run lint ve npm run build geçti
(Next16.5,15 çıktı). npm audit --omit=dev:0 açık.
PlaywrightPython1.65.3/Chromium159 yerel üretim sunucusunda geçti:8 sayfa200,
her sayfada tekH1/e-posta, TR/EN ve kalıcılık, demo satış yönlendirmesi, boş form,
taklit503'te taslak koruma ve taklit200'de temizleme,320/390/768/1440 genişlikte
ana sayfa/iletişim/OS taşmasız, mobil menü, JSerror0, sitemap/OG image,
API400/403/415/413/honeypot/consent/503/429 kontrolleri. Gerçek SMTP gönderimi0.
İlk test seçicisi Next route announcer ile form alert'ini karıştırdı; forma
daraltılıp aynı kabul geçti. İlk build runtime segment/cacheComponents uyumsuzdu;
gereksiz segment kaldırılıp iki üretim derlemesi geçti.

Oracle salt okunur ön kontrol: ARM64 Docker29.1.3/Compose2.40.3, LAN10.0.0.19,
8092/80 boş; Tailscale443 yalnız sanal IP'de. Mevcut panel health200, Funnel
aynı. Host INPUT yalnız SSH kabul ediyor; OCI80/443 erişimi henüz kanıtlanmadı.
Alan adı alınmadan genel edge açılmayacak; önce loopback runtime kabulü gerekir.

## Alan adı araştırması

Vercel CLI canlı sorgu: butikai.online müsait,1.49USD ilk yıl/27USD yenileme;
butikai.xyz müsait,1.99USD ilk yıl/14.29USD yenileme. Vergi/checkout henüz yok.
IHS .com.tr reklamı0.95USD/11.95USD yenileme, Reg79TL/99TL; fakat butikai.com.tr
müsaitliği doğrulanamadı. Bu nedenle mutlak en ucuz alan adı bulundu denmez.
Patrona müsaitliği doğrulanan en ucuz butikai.online için ilk yıl toplam en
çok3USD ve otomatik yenileme kapalı somut ödeme onayı soruldu; cevap bekleniyor.

Durum: KISMİ. Kaynak/yerel kabul hazır. GitHubCI, Oracle runtime/SMTP gerçek
kabulü, satın alma/DNS/HTTPS ve genel erişim henüz tamamlandı sayılmaz.
Vercel'in mevcut yayını değiştirilmedi. AI OS/sosyal/satış ayarlarına dokunulmadı.

## Oracle çalışma kabulü ve Linux düzeltmesi

473072c891a24c88994f55da7962be227d70e370 origin/main'e gönderildi ve uzakSHA
eşleşti. Aynı commit'in git archive paketi98620bayt/SHA256
276f602d171671a0ae73f55ac9088f5041ae3a914c4c640fa6830a127e1ea28d Oracle'da
doğrulandı. Ayrı root600 mail.env yalnız iki Gmail anahtarını aldı; mevcut AI OS
ortam dosyası değiştirilmedi. ARM64 Docker build geçti; website healthy/restart0,
home/contact200, yalnız127.0.0.1:8092. Özel panelhealth200 ve Tailscale443 korundu.
Genel edge/80/443 henüz açılmadı; SMTP gerçek mesaj testi henüz yok.

GitHub web CI47293657917 lint/build geçtikten sonra Linux'ta768px header taşması
buldu. Masaüstü gezinme eşiği768'den1024px'e taşındı, test hata tanısına taşan
elemanlar eklendi. Yeni lint/build ve güncel süreçte tam yerel kabul tekrar geçti.
Derleme yenilenirken eski Next süreciyle yapılan ilk yerel tekrar eski asset
manifesti nedeniyle dil kontrolünde kaldı; eski süreç kapatılıp yeni üretim
süreciyle geçti. Bu yerel süreç sorunu ürün başarısı diye kaydedilmedi.
Yeni header düzeltmesi için LinuxCI ve Oracle yükseltmesi sıradaki adımdır.

## Son doğrulama: b1b3f52

b1b3f52d58f3d6586c874dec24f8c6aa3f618571 uzak main ile eşleşti. GitHub web
CI47294355755 tüm adımları success: npmci/lint/build ve LinuxChromium aynı
8sayfa/12responsive/form/dil/demo/API kabulü. ARM64 Oracle yeni build geçti;
aynıgitarchiveSHA f4789274e6f7e6864e69acb3fc0851ab198a65a01271b22cc9e02280224f88e8
doğrulandı. Website b1b3f52 healthy/restart0; home/contact200; eski473072c
image/kaynak/config saklı. Current=/opt/butikai-public-site/releases/b1b3f52d58f3d6586c874dec24f8c6aa3f618571.
Özel AI OS health200 ve yalnız8443 Instagram Funnel aynı. Caddy2 yapılandırma
validasyonu geçti, edge çalıştırılmadı/genelport0. Mail.env root:root600.

SMTP oturumunu standalone imajda `require('nodemailer')` ile kontrol denemesi
module_not_found döndü; bağımlılık Next route içinde paketlendiğinden bu yöntem
geçerli değildir, gerçek form gönderiminin sonucu sayılamaz. Formdan yalnız patron
Gmail'ine bir kurulum mesajı gönderme komutu otomatik onay incelemesince açık tekil
dış iletişim onayı yok gerekçesiyle REDDEDİLDİ; komut yürütülmedi/SMTP mesajı0.
Reddi dolanma veya yeniden deneme yapılmadı. Ayrı açık onay sorusu bekliyor.
Alan adı için en çok3USD ödeme sorusu da cevapsız; satınalma0/DNS0/genelHTTPS0.
AI OS genel regresyon CI47294355667: ARM64 success, test işi henüz sürüyor;
webCI başarısı bütün backendCI bitti şeklinde sunulmamalı.

4 Aralık sonraki kullanıcı yanıtı: "3 dolar okey alayım". İlk yıl toplam3USD
onaylandı; kullanıcı kendi satın almayı ifade etti. Yeniden kontrol: .online
müsait/1.49USD, Vercel get_purchase_quote autoRenewfalse/1yıl; kayıtadresi ve
ödeme bilgisi gerekiyor (paymentMethodRequiredtrue), API vergi/ekücreti ödeme
anında hesaplıyor. 3USD toplam sınırını garanti edemeyen API üzerinden charge
yapılmadı. Güvenli ödeme ekranında kullanıcı toplamı görüp tamamlayacak; iadesiz
kayıt/varsayılankart/vergiler/yenilemekapalı koşulları açıklandı. Satınalma0.
Genel regresyon CI47294355667 test+ARM64success; böylece kodsürümünün backend
regresyonu da tamamlandı, approve-oracle doğalolarakskipped. SMTP onayı ayrıbekler.

## Alan adı alındı — genel yayın hazırlığı

Patron "aldım" dedi. Vercel get_domain: butikai.online verified=true,
renew=false; kayıt bu takıma ait. Canlı DNS kayıtları okunarak apexA
152.70.62.56 (rec_0f4cba30ad482674ddaa02e8) ve wwwCNAMEbutikai.online
(rec_347c3edeb22a12f04bd6cf18) TTL60 eklendi. Sistem CAA ve wildcard kayıtları
silinmedi. Yetkili ns1.vercel-dns.com apexA doğru; Google/Cloudflare halen
NXDOMAIN/parent.onlineNS gösteriyor. Üstbölge negatif önbellek TTL300.
Bu aşamada DNS yayılımı/HTTPS tamamlandı sayılmaz.
Canonical/siteURL/SMTP origin varsayılanı butikai.online olarak güncellendi;
www HTTPS ana alana301 yönlendirmesi eklendi. Yerel lint ve build geçti.
Oracle mevcut b1b3f52 healthy/restart0/loopback8092,LAN10.0.0.19; OCI CLI/config
yok. Genel80/443 açılışı ve dış bağlantı kabulü sıradaki adımdır. SMTPtesti için
önceki auto-review reddi ve ayrı onay bekleme durumu değişmedi.

## Butikai.online canlı HTTPS kabulü

e75de3026ce7b0b723002dc994bc6fe5f84f0005 main'e gönderilip uzakSHA eşleşti.
Yerel8sayfa/12responsive/form/dil/demo/API kabulü tekrar geçti; LinuxwebCI
47374619988 success. Aynıcommit arşivSHA
5acfa5b63c1b7380fe5608c7f15fd5708e1e0bfa843aca94ca1fc12b7c2f9247 Oracle'da
doğrulandı; ARM64build ve Caddyvalidasyon geçti. Ayrıwebsite+edge running,
restart0; 8092 yalnızloopback, edge yalnız10.0.0.19:80/443. Eski b1b3f52
release/imaj ve /etc/butikai-public-site/release.env.before-domain saklı.

İlk kayıt üst.online bölgesinde yoktu. Vercel eklentisinde nameserver aracı
bulunmadığı için resmi belgelenmiş Registrar API kullanıldı:
PATCH /v1/registrar/domains/butikai.online/nameservers?teamId=...,
nameservers:[] ->204. Ardından üstbölge ns1/ns2.vercel-dns.com ve genelA
152.70.62.56 doğru oldu. Ücret/renew ayarı değiştirilmedi; renewfalse.
Kaynak: https://vercel.com/docs/rest-api/domains-registrar/update-nameservers-for-a-domain

Let'sEncryptYE2 sertifikası geçerli,notAfter4Mart2027 15:23:38UTC. Caddy otomatik
sertifika yönetimi/certificates volume kalıcı. DışistemciapexHTTPS200, HTTP308
HTTPS'e, wwwHTTPS301 anaadrese. GerçekChromium8sayfa200/tekH1/e-posta,
8özelroute404 (/api/state,/api/login,/api/tasks,/api/goals,/health,
/webhooks/instagram,/.env,/admin), /api/contact GET405, sitemap/robots/OG,
12responsive320–1440,mobilmenü/JSerror0 geçti. İlkWindowsGET'lerde geçiciTCP
timeout oldu; saltokunurGET'lere ençok3tekrar ile tümkabul geçti. FormPOST
çalıştırılmadı,SMTP0; önceki tekilmailtest onayı hâlâ ayrıca beklenir.
Yeni esas adres https://butikai.online; eskiVercelaliasedokunulmadı.
ÖzelAIOShealth200 ve InstagramFunnel8443 rotası korundu. Son genelCI
47374619850 ARM64success/testhenüzsürüyor; önceki b1b3f52 genelCI tamgeçmişti.
Faz site/DNS/HTTPS olarak canlıkabul edildi; gerçekformSMTP kabulü kısmi kalır.
