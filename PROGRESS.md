# İlerleme

- Faz 00 tamamlandı. Başlangıçtaki `work` dalı commitsizdi. Uzak `main` ve
  diğer ref'ler mevcut değildi. Kaynak, test ve mevcut entegrasyon bulunmadı.
  Python 3.12 ve Docker daemon çalıştı.
- Faz 01 çekirdek akışı doğrulandı. Patron girişi, Atlas, 6 departman, 25 profil
  ve başlangıç yetkileri PostgreSQL 17 üzerinde çalışıyor. Kapsamlı profil
  alanları ve yetki yönetimi bekliyor. Chromium temel akış testi geçti.
- Faz 02 temel akış doğrulandı. Emrin iki bağımlı mock göreve dönüşmesi,
  kalıcılık, lease kurtarma, deneme sınırı, iptal ve audit kaydı test edildi.
- Faz 03 kısmi. Şema doğrulamalı yerel mock Atlas planlayıcısı çalışıyor. Model
  yönlendirme, bütçe rezervasyonu ve canlı adaptörler bekliyor.
- Faz 03 güncellemesi. İsteğe bağlı yerel Ollama yönlendirmesi ve mock fallback
  HTTP test doubles ile doğrulandı. Gerçek Ollama kurulumu çalıştırılmadı.
- Faz 04 yerel kabul kriterleri doğrulandı. Mock keşif, manuel kayıt ve CSV
  kaynak bilgisiyle saklanıyor. Mükerrer işletmeler engelleniyor. Kaynak
  bulguları ve verilen HTML üzerinden açıklanabilir puan hesaplanıyor.
  SerpAPI canlı çağrısı, kota/cache, bulanık eşleşme ve canlı tarayıcı
  analizi bekliyor. Firecrawl isteğe bağlı ve henüz eklenmedi.
- Faz 05 başladı. Müşteri adayı, fiyat ve kapsam içeren taslak, patron kararı
  ve iletişim dışı kalma API'leri PostgreSQL testinden geçti. Katalog, otomatik
  teklif üretimi, Kanban ve görüşme akışı açık.
- Faz 05 yerel kabul akışı hazır. CSV işletmesi CRM adayına dönüşüyor,
  önerilen kapsam ve örnek taban fiyatla taslak hazırlanıyor ve patron
  karar verebiliyor. Canlı satış kanalları, görüşme akışı ve düzenlenebilir
  veritabanı kataloğu açık.
- Faz 06 yerel demo akışı eklendi. Restoran, berber ve güzellik merkezi için
  kayıtlı işletmeden mobil HTML önizleme ve ZIP üretiliyor. QR, ekran görüntüsü
  ve proje çalışma alanları sonraki çalışma kalemleri.
- Faz 07 yerel API kabul akışı doğrulandı. Kaynak bağlantılı fırsat ekleniyor,
  CV'den kullanıcı tarafından bildirilen becerilerle eşleştiriliyor ve
  başvuru taslağı oluşturuluyor. Canlı ilan keşfi, CV dosyası ayrıştırma,
  başvuru takibi açık.
- Faz 08 yerel finans kabul akışı doğrulandı. Kuruş cinsinden bütçe rezervasyonu
  eşzamanlı isteklerde limiti koruyor. Atlas veri özeti potansiyel teklif
  değerini, gideri ve kaydedilen tahsilatı ayrı raporluyor. AI maliyeti
  otomatik bağlama ve çalışan performans raporları açık.
- Faz 09 yerel mock görüşme kabulü doğrulandı. Gelen mesaj ve giden taslak
  geçmişe kaydediliyor. Mock onay için patron ve açık izin beyanı gerekli.
  İletişim kapatıldığında yeni taslak ve bekleyen onay engelleniyor.
  WhatsApp, e-posta, web sohbeti ve takvim entegrasyonları açık.
- Faz 10 zamanlayıcı ve acil durdurma kabul akışı doğrulandı. Kalıcı
  zamanlama worker tarafından işleniyor. Durdurma yeni iş alımını durduruyor,
  devam eden görevi iptal ediyor ve geç sonucu reddediyor. Günlük yönetim
  raporları ve bütçe bildirimleri açık.
- Faz 11 panel kabul akışı doğrulandı. Fırsat eşleştirmesi, finans özeti,
  operasyon kontrolleri, yerel görüşme ve tema panele eklendi. Tam çalışan
  profilleri ve tüm finans ayrıntıları açık.
- Faz 12 yerel güvenlik testleri geçti. Şirketler arası kaynak erişimi
  engellendi, pano yanıtlarına başlıklar eklendi ve pip-audit bulguları
  bağımlılık güncellemeleriyle giderildi. Canlı webhook ve üretim altyapısı
  için bağımsız güvenlik değerlendirmesi açık.
- Faz 13 yerel HTTPS provası geçti. Ayrı Compose ortamında Nginx,
  Secure oturum çerezi ve veritabanı sağlık kontrolü doğrulandı.
  Yedek ayrı veritabanına geri yüklendi. Canlı dağıtım ve merkezi
  izleme açık.
- Faz 14 hazırlık akışı doğrulandı. Kaynak inceleme kaydı ve pilot ölçüm
  raporu eklendi. SerpAPI erişimi ve izinli gerçek veri kümesi bulunmadığı
  için gerçek pilot hedefleri doğrulanmadı.
- Faz 15 mimari yol haritası hazır. Üyelik, tenant izolasyonu, abonelik,
  faturalama, şirket şablonları, marketplace ve white-label için kabul
  ölçütleri yazıldı. SaaS uygulamasına pilot doğrulamasından sonra geçilir.

- Faz 03 güncellemesi. EVREN adaptörü, kullanım kaydı ve Atlas departman
  ataması yerel testle doğrulandı. Canlı fiyat, kota, şart ve smoke test açık.
  Departman çıktıları patron tarafından kayıt altına alınır.
- Faz 14 güncellemesi. İzinli CSV ve SerpAPI için 10 kayıtlık parti
  uç noktaları eklendi. Gerçek kaynak ve izin bulunana kadar BLOCKED.

- EVREN modeli doğrulanmış ve token bütçeleri uygun olduğunda patron,
  departman görevini PostgreSQL kuyruğuna alabilir. Sağlayıcı çağrısı
  yalnızca ilgili şirketin özet kanıtlarını alır. Sonuç, hata ve tokenlar
  kayda girer. Entegrasyon testleri HTTP simülasyonuyla çalıştırıldı.
- Hetzner kurulum kılavuzu ve üretim Compose profili hazır. Ayrı yerel
  provada HTTPS, otomatik worker restart, kalıcı kuyruk, acil durdurma
  ve PostgreSQL geri yükleme doğrulandı. VPS satın alma ve canlı dağıtım
  ayrı onay bekler.

- Oracle Always Free ARM64 için ayrı Compose profili, kota ön kontrolü,
  onaylı imaj paketi iş akışı ve Türkçe kurulum kılavuzu hazırlandı.
  ARM64 taban imaj manifestleri ve gerekli yerel wheel dosyaları görüldü.
  Mevcut x86_64 ortamında ARM64 komutu exec format hatasıyla durdu.
  Native GitHub ARM64 koşusu ve gerçek OCI doğrulaması bekliyor.
