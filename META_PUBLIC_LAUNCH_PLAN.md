# WhatsApp, Instagram ve dış yayın planı

Araştırma: 3 Aralık 2026, Europe/Istanbul. Yalnız resmî Meta ve Cloudflare
belgeleri kullanıldı. Hesap/DNS/ödeme/üretim ayarı değiştirilmedi; mesaj
gönderilmedi. Kullanıcı kanalları bağlayıp sistemi internete açmak istiyor.

## Karar önerisi

İlk pilot kendi şirketimizin hesaplarıyla çalışsın; müşteri hesaplarının
bağlandığı çok şirketli sürüm ayrı kabulden geçsin. Tercih edilen bağlantılar
WhatsApp Cloud API ve Instagram API with Instagram Login. Alan adı yönetimine
uygunsa Cloudflare Tunnel ile genel HTTPS girişini hazırlayalım. Alan adı,
Instagram hesabı ve WhatsApp numara yolu kullanıcı yanıtını bekliyor.

Bağlayıcı aramasında DM/WhatsApp kurulumunu tamamlayan uygun bir hazır eklenti
bulunmadı; çıkan sonuçlar çoğunlukla pazarlama/analitik araçlarıydı. Bu sonuç
başka bağlayıcıların hiç bulunmadığı anlamına gelmez. Uygulamanın kalıcı kanal
bağlantısı için esas yol resmî API entegrasyonudur.

## WhatsApp bağlantısı

Meta business portfolio ve WhatsApp kullanım senaryolu Meta uygulaması
oluşturulur. Hesap ve telefon kimlikleri kaydedilir; telefon sahipliği
doğrulanır. Test için sağlanan geçici token, üretim sistem kullanıcısı tokenıyla
değiştirilir. Gerekli WhatsApp yönetim/mesajlaşma izinleri ve hesap varlıkları
doğru kullanıcıya atanır. HTTPS webhook doğrulanır; mesaj olaylarına abone
olunur. Kurulum ve sınırlar hesap ekranından ayrıca doğrulanır.
[Meta başlangıç kılavuzu](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started).

Numara seçimi iki farklı yoldur. Yeni ve ayrı işletme numarası doğrudan kurulum
için daha sade başlangıçtır. Mevcut WhatsApp Business uygulaması ve numara
korunacaksa Coexistence/Embedded Signup yolu incelenir; Meta bunu Solution
Partner veya Tech Provider koşullarıyla belgeliyor. Otomatik olarak eski hesabı
silme veya standart taşıma yapılmaz. Bu yolun güncel sürümü ve hesap uygunluğu
kurulum ekranında teyit edilir.
[Coexistence](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users),
[standart numara kaydı](https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/phone-numbers).

## Instagram bağlantısı

Business veya Creator profesyonel hesap gerekir. Instagram Login yöntemiyle
Facebook Sayfası bağlamak zorunlu değildir. İlk DM kapsamı için
instagram_business_basic ve instagram_business_manage_messages izinleri
istenir. Yayınlama/yorum yönetimi ayrıca istenirse onların izinleri eklenir.
[Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login).

Müşteri hesabımıza ilk mesajını gönderince webhook olayı gelir ve sistem yanıt
verebilir. Standart yanıt penceresi çoğu başlangıç eyleminde 24 saattir;
reklam kaynaklı ayrı koşullar olabilir. Otomasyonun temel hedefi gelen talebi
cevaplama ve randevuya dönüştürmedir. Herhangi bir kullanıcıya serbestçe ilk DM
atılabileceği varsayılmaz. İnsan temsilciye aktarım bulunur.
[Mesajlaşma API'si](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/messaging-api).

Kendi yönettiğimiz hesapla Standard Access pilotu ve başkalarının hesaplarına
hizmet verme farklıdır. İkinci model Advanced Access/App Review gerektirir;
işletme doğrulaması da bu akışın koşuludur. İnceleme sonucu veya bitiş tarihi
önceden garanti edilmez. Gizlilik sayfası ve inceleme için çalışır giriş/test
yönergeleri hazırlanır.
[App Review](https://developers.facebook.com/documentation/instagram-platform/app-review),
[Business Verification](https://developers.facebook.com/documentation/development/release/business-verification).

OAuth dönüş adresi Meta kaydıyla birebir eşleşir. Tek kullanımlık, kısa ömürlü
state değeri şirket ve patron oturumuna bağlanır. Token değişimi sunucudadır;
uzun ömürlü Instagram tokenı 60 gün geçerlidir ve geçerliyken yenilenmelidir.
Sırlar tarayıcıya ve loglara verilmez.
[Business Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login).

## Ücret sonucu

Meta'nın geliştirici fiyat belgesi 1 Ekim 2026 güncellemesini açıkça içeriyor:
numara başına ayda ilk 1.000 hizmet mesajı ücretsiz, 1.001'den itibaren ücretli.
Kullanıcıdan işletmeye gelen mesaj ücretlendirilmez; işletmeden teslim edilen
mesajın kategorisi ve alıcı pazarı önemlidir. Utility/pazarlama mesajları ve
istisnalar ayrı tarifelenir. “24 saat içindeki her yanıt daima ücretsiz”
varsayımı kullanılmaz. Kesin Türkiye birim fiyatı hesap para birimi ve güncel
tarifeyle alınacak; plan maliyeti buna göre onaya sunulacak. Genel pazarlama
sayfasındaki eski ücretsiz anlatımı yerine tarihli geliştirici belgesi esas
alındı. Henüz ödeme yöntemi eklenmedi veya ücretli sağlayıcı satın alınmadı.
[Güncel fiyat belgesi](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing).

## Genel HTTPS düzeni (öneri; henüz uygulanmadı)

| Örnek adres | Amaç | Erişim |
| --- | --- | --- |
| www.alanadi | Şirket sitesi, teklif/randevu girişleri | Genel HTTPS |
| demo.alanadi | Yayımlanması onaylanmış demo kopyaları | Genel, yalnız yayınlanmış içerik |
| api.alanadi/webhooks/meta/whatsapp | WhatsApp olayları | Genel, imza ve boyut doğrulamalı |
| api.alanadi/webhooks/meta/instagram | Instagram olayları | Genel, imza ve boyut doğrulamalı |
| api.alanadi/oauth/instagram/callback | Hesap bağlantı dönüşü | Genel callback; oturuma bağlı state |
| panel.alanadi | Patron/çalışanlar/CRM/bütçe/sırlar | Kimlik kapısı ve uygulama girişi; MFA hedefi |

Adresler örnektir, gerçek DNS kaydı değildir. PostgreSQL/worker doğrudan
yayınlanmaz. Meta callback yolları interaktif giriş/WAF challenge istemez;
imzalı olayları alır. Yönetim API yolları genel gateway allowlist'ine girmez.

Cloudflare Tunnel sunucudan dışarı doğru bağlantıyla çalışır; bu seçimde Oracle'a
yeni genel web dinleme portu açmadan yayın yapılabilir. Kalıcı alan adı, hesap
sahipliği ve DNS koşulları doğrulanır. Alternatif, mevcut Nginx'e alan adı ve
güvenilir TLS ekleyip yalnız gerekli HTTPS girişini açmaktır. Mevcut loopback ve
Tailscale ayarını olduğu gibi internete taşımak tamamlanmış yayın kabul edilmez.
[Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/).

## Kodda kalan işler

Mevcut WhatsApp modülü kapalı adaptör hazırlığıdır. Genel webhook route'u,
kalıcı mesaj kuyruğu, hesap-şirket eşlemesi ve gerçek takvim değildir.
Instagram adaptörü/OAuth ve herkese açık demo paylaşımı da henüz uygulanmadı.
Tarayıcıdaki randevular oturumluk örnektir; bunlar canlı müşteri kaydına
dönüşmüş sayılmaz.

1. Kanal hesapları ve olayları için şirket kapsamlı kalıcı kayıtlar; gizli token
   saklama ve iptal/yenileme. Instagram ve WhatsApp kimliklerini ayrı doğrula.
2. Ham gövdede imza, doğrulama challenge'ı, kayıt sonrası hızlı ACK; sağlayıcı
   olay kimliğiyle kalıcı tekilleştirme ve yinelenen olayı tekrar işlememe.
3. Kaynak/hizmet/süre/müsaitlik takvimi ve kalıcı randevu. Veritabanı işlemiyle
   aynı zamanın iki kez alınmasını engelle; değişiklik/iptal kaydını koru.
4. Gelen metni izinli talep/randevu komutlarına dönüştür. Müşteri metni yönetim
   emri veya serbest ajan aracı çalıştırma yetkisi vermez. Günlük kullanım
   sınırları ve insan aktarımı uygulanır.
5. Giden yanıt kuyruğu: kanal penceresi/izin ve hesap kapsamı kontrolü,
   sending/sent/failed/unknown ayrımı; belirsiz gönderimi otomatik tekrarlama.
6. Görünür kanal durumu, bağlantı kesme, talepler/randevular ve yayınlama
   ekranları. Gerçek dış entegrasyon ile demo etiketi ayrılır.

## Aşamalar ve gerçek kabul

| Aşama | Teslim | Kabul kanıtı |
| --- | --- | --- |
| 1 — Hesap/DNS | Alan adı ve sahip olunan hesaplar doğrulandı | Patron hesabında görülen varlıklar, ödeme harcaması yok |
| 2 — Genel giriş | TLS, OAuth callback, iki webhook ve yayın yüzü | Dış ağdan erişim; yönetim yollarına yetkisiz erişim reddi |
| 3 — Kalıcı akış | Mesaj → talep → gerçek uygun slot → onay/değişiklik/iptal | PostgreSQL eşzamanlılık, tekrar olay, iptal ve şirket izolasyonu testleri |
| 4 — Kendi hesap pilotu | Tek izinli test kişisiyle iki kanal | Gerçek alım/yanıt, kanal kimliği, kalıcı randevu, yeniden başlatma ve iptal |
| 5 — Müşteri hesapları | Bağlan/ayır, App Review/Tech Provider, çok şirketlilik | Gerekli Meta erişimleri ve ayrı müşteri kabulü |

İlk etapta kendi hesaplarımız varsayıldı; kullanıcı farklı kapsam seçerse plan
güncellenir. Alan adı/Instagram kullanıcı adı, numara yolu ve ilk hesap kapsamı
asenkron soruldu. Kimlik doğrulama, OTP, ödeme ve gerekirse Meta inceleme
adımları hesap sahibinin katılımını gerektirebilir. Şu an canlı gönderim açılmadı.

Araştırma kabulü: resmî kaynaklar okundu; repo adaptörü, Nginx ve Compose durumu
incelendi. Bu çalışma kod veya canlı bağlantı testi değildir; yeni bir test
koşusu başarılı gösterilmedi. Mevcut 743 test önceki demo fazının kanıtıdır.
