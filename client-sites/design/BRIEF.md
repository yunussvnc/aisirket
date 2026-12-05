# Müşteri önizleme koleksiyonu

Tür: yerel güzellik, kuaför ve bakım işletmeleri. Kullanıcının yaratıcı yönüne
dayanan uygulama kararlarıdır; işletmelerle yapılmış tasarım görüşmeleri değildir.

## Gerçek girdi ve yaratıcı yetki

- Kullanıcı: “premium”, “smooth, elegant, refined, cinematic”, “no clutter”,
  “keep it original”, “fully mobile-friendly”. Ana referans https://pear.no/.
- Amaç: Atlas'ın 10 bekleyen adayı için incelemeye hazır sayfalar. Fiyat, saat,
  müşteri yorumu, sonuç garantisi veya işletme yetkili onayı verilmedi.
- Kaynak: kullanıcının paylaştığı 4 Aralık 2026 e-postası, taslaklar 10–19.
  SerpAPI adresi kayıtların genel sağlayıcısıdır; işletmeye ait kanıt sayfası değildir.
- Video dosyası sağlanmadı. Kullanıcının son açıklaması üzerine ücretsiz Pexels
  materyaliyle scroll/video prototipi hazırlandı. Hiçbir görüntü işletmenin kendi
  çekimi diye sunulmaz. Otomatik video/model üretimi ve ücretli API çağrısı yok.
- İstenen tek ana eylem, gönderimden önce görülen bir randevu talebi metni hazırlamak.
  Arayüz, mesajın gönderilmediğini ve randevunun kesinleşmediğini belirtir.

## Design DNA analizi ve sınırları

Pear'ın erişilebilen sayfa metni ve kullanıcının ilettiği video anlatımı kısa
bölümler, büyük tipografik ifadeler ve kaydırmaya bağlı sahne akışını referans
olarak ortaya koyuyor. Referansın doğrudan ekran görüntüsü ve CSS ölçümü bu
ortamda alınamadı. Bu nedenle kaynak fontu, renk hex'leri ve piksel aralıkları
ölçülmüş gibi raporlanmaz. `design-dna.json`, bu projeye ait özgün uygulama
kararlarını ve gözlem/çıkarım ayrımını kaydeder.

Pear'ın kodu, metni, videosu, armut motifi veya ayırt edici efektleri kopyalanmadı.
Yerel işletmenin randevu görüşmesi, buradaki hikâyenin asıl konusu.

## Frontend Design ve Taste Skill kararları

Ana palet başlangıcı Taste Skill wellness dağıtımından `linen-harbour`;
Bricolage Grotesque / Figtree eşleşmesi. İşletmelere 10 ayrı renk önerisi, dört
kompozisyon (bölünmüş, çerçeveli, tam görüntü, tipografi önde) uygulandı. Lavinia,
Lune ve Calista'da Cormorant Garamond, daha yavaş ve duyusal bakım yönünün ayrı
tasarım önerisi. Bunlar gerçek marka kimliğinin tespiti değildir.

Serif varsayılan premium süsü olarak bütün sayfalara yayılmadı. Neon, cam kart,
gradyan yazı, sahte istatistik, sonsuz kart animasyonu veya yapay panel yok.
Küçük üst bilgi ve alttaki kaynak kaydı, demo statüsünü açıklar.

Kullanıcı talimatı nedeniyle Taste Skill'in gerçek telefonlardan kaçınma ve
taslak etiketini gizleme tercihleri uygulanmadı: bu koleksiyon gerçek işletme
adları/iletişimleriyle şeffaf bir teklif önizlemesidir. Tüm bölümleri tam ekran
zorunluluğu yerine kullanıcının akıcı, kesintisiz kaydırma tercihi esas alındı.
Stok sahneler farklı salonlara temsili olarak uygulanır; bu siteler aynı temel
altyapıyı paylaşan ayrı önerilerdir, on bağımsız özgün işletme markası iddiası yok.

## Scrollcraft planı

Çekirdek motor değiştirilmeden `assets/scrollcraft.js` ve `.css` kullanıldı.
Scrollcraft'ın pin ilerlemesi, native parçalı MP4 yükleyen video zamanına eşlendi;
oynatma otomatik değil, kullanıcının kaydırma konumunu izler. Motorun tüm videoyu
Blob olarak bekleyen yükleyicisi bu sayfalarda kullanılmaz; ana motor değiştirilmedi.
Yerel sunucu HTTP 206 aralık isteklerini destekler. Video 24 fps, altı kare GOP, B kare olmadan,
faststart ve sessiz kodlandı. Masaüstü 1280, mobil 640 genişliğinde ayrı dosyalar.

Metinler bağımsız scroll zamanlayıcısıyla değil, çözülmüş `video.currentTime /
duration` üzerinden güncellenir. Böylece görsel gecikirse metin ondan kopmaz.
İlk ve son mesaj pencereleri örtüşür; kontrollü maskelenme ve küçük dikey hareket
kullanılır. Bu, koleksiyonun koordineli görsel/metin imzasıdır.

### Ziyaretçi yolculuğu ve duygu eğrisi

| Aşama | His / görünen neden | Araç |
| --- | --- | --- |
| Karşılama | Tanıma; işletme adı ve bakım görüntüsü | Scroll kontrollü film |
| Ayrıntı | Merak; görüntüdeki el, göz çevresi veya saç hareketine eşlenen metin | Ortak video zamanı ve maskeli tipografi |
| Seçenek | Netlik; bilinen hizmet başlıkları ve doğrulama notu | Akış içi liste ve fotoğraf açılımı |
| Bakım aralığı | Sakinlik; iki farklı ölçekte fotoğraf ve büyük işletme adı | Serbest editoryal kompozisyon |
| Talep | Kontrol; seçilen başlık randevu metnine dönüşür, gönderilmez | Çalışan yerel talep aracı |

Tepe anı: “Görüntüyü ben ilerletirken yazı da o dokunuşla değişiyor.” En geniş
kaydırma alanı açılıştadır. Son bölüm boş bir footer'a sönmez; talep hazırlama
eylemi ve işletme adıyla çözülür. Hikâye, gerçek hizmet sonucu kanıtı değildir.

### Mobil ve hareket azaltma

Mobilde başlık görüntünün üstüne taşınır, görüntü alanı yeniden kırpılır,
pin aralığı 2,8'den 2,2 ekrana iner, menü açılır ve talep eylemi alt çubuğa gelir.
Tam görüntülü iki sayfada metin yanında yerel bir kontrast alanı bulunur.
Hareket azaltma açıkken video hiç istenmez, pin kaldırılır, bütün metinler
normal akışta görünür ve poster korunur. Gerçek iPhone/Android fiziksel cihaz
testi yapılmadı; headless Chrome mobil ölçümleri fiziksel cihaz kabulü sayılmaz.

## Yayın öncesi

İşletmenin yetkili onayı, kendi fotoğraf/video dosyaları, hizmet kapsamı,
iletişim doğrulaması ve gerçek alan adı tamamlanacak. Bu aşamada Vercel yayını
ve müşterilere gönderim yapılmaz. Tarayıcı ve Taste denetimi sonuçları
`../review/` içinde saklanır; açık bulgular raporda ayrı belirtilir.
