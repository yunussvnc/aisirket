# Hazır sektör koleksiyonu

Kind: service (diş kliniği, mimarlık); place (kafe, restoran, butik otel, pilates).

6 Aralık 2026. Patron: “dişçiler başka kim olabilir cafler restoranlar için yap hazırda kalsın sistemde”.
Gerçek işletme kaydı gelmediği için altı kurgu kategori demosu üretildi. Yeni
işletme adları veya iletişim numaraları uydurulmadı. Yayın ve müşteri gönderimi yok.

## Tasarım kararı

Dört beceri kullanıldı: design-dna, frontend-design, design-taste-frontend ve
scroll-craft. Pear kalıcı başlangıç referansıdır. 6 Aralık'ta pear.no içeriği
yeniden açıldı; başlık, teklif, iş, koşullar ve sorular akışı okundu. Bu turda
Pear için kaynak ekran görüntüsü veya ölçülmüş renk/font kanıtı yok. Aşağıdaki
renkler Pear'den ölçülmedi; Taste sektör dağıtımının çıktılarıdır. Mevcut
design-dna.json üç boyutlu şeması temel alındı.

| Sektör | Zemin / yüzey / metin / vurgu | Yazı | Kompozisyon | Ana fotoğraf anı |
| --- | --- | --- | --- | --- |
| Diş kliniği | #f7f9f8 / #ebf0ee / #06525c / #06525c | Schibsted Grotesk | Açık zemin, büyük başlık, dikey oda fotoğrafı | photo-chapters |
| Kafe | #e5e1d8 / #dad5ca / #2a1d17 / #456f3a | Gabarito / Figtree | Önce yatay tezgâh fotoğrafı, altında kısa davet | picture-develops |
| Restoran | #ffffff / #f2f2f2 / #0a0a0a / #d92b21 | EB Garamond / Jost | Büyük kırmızı serif, mutfak ve tabaklar | word-highlight |
| Butik otel | #ecebe7 / #e1dfd9 / #38450f / #38450f | Vollkorn / Work Sans | Oda fotoğrafı ve sakin, geniş aralıklı başlık | photo-chapters |
| Pilates | #f6f0eb / #ebe0d9 / #2c2325 / #9a3c4c | Gabarito / Figtree | Geniş başlık ve stüdyo alanını öne çıkaran görüntü | picture-develops |
| Mimarlık | #ffffff / #f2f2f2 / #0a0a0a / #d92b21 | Hanken Grotesk | Üstte tipografik plan, altta yatay mekân | pinned-chapters |

Sektör paletlerinin her birinde ilk dağıtım kullanıldı; orijinal çıktılar
review/sector-deals.txt içinde. Diş için dağıtılan film hero'su gerçek film
olmadığından fotoğraf ve metne çevrildi. Mimarlığın split dağıtımı bu koleksiyonda
farklılaşması için yatay plan kompozisyonuna uyarlandı. Bu iki kompozisyon
değişikliği checker muafiyeti değildir. Moment motoru ve checker değiştirilmedi.

Frontend-design eleştirisi: Altı sayfada aynı split hero ve krem/serif düzenini
tekrarlama fikri elendi. Kafe fotoğrafla, mimarlık yatay planla, restoran büyük
serifle açılır. Renk değişiminin yanında içerik sırası, görsel oran ve form
alanları da sektöre göre değişir. Düzenin ortak olması gereken kısımları form,
odak, galeri ve kaynak gösterimidir.

## Scrollcraft brief'i: sekiz başlık

Bu bölüm ek röportaj yapılmadan, patronun mevcut premium/Pear/akıcı scroll
talebinden ve “hazırda kalsın” yönlendirmesinden yazılmış tasarım kararlarıdır.

1. His: sakin, özenli, sinematik, okunaklı. Verilmiş referans: Pear.
2. Yolculuk: ilk izlenim → hizmet/menü/oda → fotoğraflı hikâye → yerel talep taslağı.
3. Enerji: güçlü tek başlık, daha sakin keşif, fotoğraflarda doruk, açık ve kullanışlı kapanış.
4. Duygu: merak → anlama → mekâna yaklaşma → ne yapacağını bilme. Doruk, klinik/otelde
   bir fotoğrafın diğerini açtığı hikâye; mimarlıkta süreç metniyle değişen mekândır.
5. İmza: sektörün içeriğinden seçilen başlığı gerçek bir alıcıya göndermeden, tarih
   ve tercihlerle okunabilir bir görüşme notuna çeviren son ekran. Restoranın menü
   kategorisi, otelin tarih aralığı, kliniğin görüşme konusu farklı anlam taşır.
6. Estetik: önceki açık talep premium ve editorial; yoğun efekt veya oyun dili yok.
7. Dünya: kesintisiz tek 3B dünya yerine fotoğraf bölümleri. Native scroll, sabit
   ekranlarda fotoğraf açılması, fotoğrafa ait metnin aynı bölümde ilerlemesi.
8. Varlıklar: bu sektörler için kullanıcının videosu yok; ücretsiz Pexels fotoğrafları.
   Yeni videolar varmış gibi davranılmadı. Önceki 10 salonun video akışı korundu.

Seçilen dil: editoryal fotoğraf bölümleri. Diğer dillerin elenmesi: filmic-one-shot
gerçek film yok; worldflight/3B oda gereksiz varlık ve performans maliyeti;
deck/slide belirgin kesitlere yol açar; yatay akış mobil gezinmeyi zorlaştırır;
data-story gerçek ölçüm yok; ürün patlatma ve oyun benzeri sahne sektörlerin
işlevine uymuyor. Scrollcraft runtime değişmedi. Taste'in dağıttığı dört moment
orijinal modülleriyle yüklenir, aynı öğeye iki motor pin uygulamaz.

## Tempo ve ekran planı

| Bölüm | İşlev | Görsel araç | Hedef his |
| --- | --- | --- | --- |
| Başlangıç | Kategoriyi, daveti ve eylemi gösterir | Bir ekran, tek büyük fotoğraf | Merak |
| Teklif | Menü/oda/hizmet konusunu seçtirir | Düz liste, kafe/restoranda fotoğraf çifti | Anlama |
| Hikâye | Mekân ve süreçle yakınlık kurar | Fotoğraf bölümleri veya tek kontrollü an | Yakınlaşma |
| Talep | Seçimleri okunabilir bir nota çevirir | Sakin iki kolon, mobilde dikey form | Kontrol |

Tipografi: başlık 400, açıklama 400, eylem 500; 17px gövde, mobil 16px.
Aralıklar 8/16/24/32/48/64px, akışkan 22–88px dış kenar. 1600px içerik sınırı.
Kare fotoğraflar, gölge yok, CTA tek düz renk. Vurgu ölçekte ve içerik sırasındadır.
Efekt bütçesi: sıfır WebGL/canvas, sayfa başına bir fotoğraf veya yazı moment'i.

## Mobil, erişilebilirlik ve performans

700px altında menü düğmesi, Escape ile kapama, sabit alt eylem, 44px dokunma
alanı, tek kolon form. Fotoğraf akışı telefonda hafif kırpma/transform kullanır;
mimarlığın pin'i küçük ekranlarda statik süreç satırlarına dönüşür. Reduced-motion
tercihinde animasyon kapalı, bütün anlam ve form kalır. Klavye odağında yumuşak
kaydırma devreden çıkar. Kullanıcının normal kaydırması engellenmez.

Fotoğraflar 640/1280 srcset, bir hero öncelikli, diğerleri lazy. Türkçe latin-ext
dahil yerel woff2 ve OFL dosyaları. Sektörlerin ayrı JS/CSS dosyaları eski salonlara
yeni font/moment yüklemez. Çalışma anında üçüncü taraf isteği veya form POST'u yok.

## Gerçeklik ve işletmeye uyarlama

Kurgu kategori isimleri, gerçek işletme iddiası değil; `.example` iletişim kullanılır.
Gerçek adres/telefon, ücret, çalışma saati, ekip, yorum, tedavi veya satış sonucu
uydurulmadı. Klinik metni tıbbi tavsiye içermez. Mimarlık görüntüleri tamamlanmış
proje diye sunulmaz. Her sayfa temsilî olduğunu açıklar; kaynaklar footer'dadır.
24 fotoğrafın dosya, yazar ve kaynakları assets/sectors/credits.json içinde.
Gerçek işletme geldiğinde gerekli materyaller sectors.json içindeki needs alanında.

Son tarayıcı kanıtı ve görsel kabul: SECTOR-ACCEPTANCE.md. Fiziksel cihaz testi
ayrıca yapılmış sayılmaz. Atlas'a yazılmamış kayıt sistem hafızasına aktarılmış
gibi sunulmaz; atlas-memory-queue.json bağlantı bekler.
