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

- 28 Kasım 2026 (Europe/Istanbul), DEPLOY-ORACLE-02 kabulü doğrulandı.
  Patronun açıkça onayladığı `d7adefca652d9b18ed1c4d97e58beae39df20c38`
  sürümü mevcut Oracle sunucusuna uygulandı. Önceki checkout ve web/worker
  sürümü `407bff810adc0e256b15759e8c8b41fa23e4a74f` idi; yeni checkout ve
  iki çalışan imajın revision etiketi onaylı SHA ile eşleşti. Web/worker
  running ve restart sayıları 0. Ubuntu 24.04.5 aarch64, 2 CPU ve 9.7 GiB
  bellek görüldü; yeni kaynak veya satın alma yapılmadı.
- Güncelleme öncesi korumalı config ve PostgreSQL yedeği alındı. Eski
  `aisirket` veritabanı saklandı; aday sürüm
  `aisirket_r_d7adefca652d_1795897874` kopyasında etkinleştirildi. 21 public
  tablonun tamamında satır sayısı ve deterministik içerik özetleri eşleşti.
  Sertifika doğrulamalı sunucu HTTPS sağlık, panel varlıkları ve patron
  giriş/organizasyon/çıkış akışı geçti. Windows yerel SSH tünelinden aynı
  sertifikayla sağlık/panel/varlık erişimi de doğrulandı; ayrıntılar
  TEST_REPORT.md içinde.
- İlk SSH başarılıyken ikinci TCP/22 zaman aşımı tekrar üretildi; kök neden
  kanıtlanmadı. Host anahtarı doğrulaması korunarak bağlantı için sınırlı
  deneme ve oturum canlılık seçenekleri eklendi. PowerShell AST ve güvenlik
  sabitlerinin korunması doğrulandı. Uzak komut için dış retry eklenmedi.
- Kullanıcının gerçek API çağrısı yapılmaması talebi gereği worker önce
  durduruldu, ayrı EVREN dosyasındaki `EVREN_ENABLED=true` değeri `false`
  yapıldı. EVREN ve ücretli çağrılar kapalı, onaylı model `None`, Ollama yok,
  SerpAPI kapalı. Gerçek model çağrısı veya test görevi oluşturulmadı.
  Genel canlı EVREN doğrulaması, gerçek pilot ve önceki açık faz işleri sürüyor.

- 28 Kasım 2026 23:40–23:44 İstanbul: AI-EVREN-02 kısmi ön kontrolü
  doğrulandı; gerçek smoke onay bekliyor. Oracle üzerinden OpenAPI, model,
  hesap/model kotası ve şart GET'leri başarılı. `deepseek-v4.1-flash` için
  prompt/completion 0 CR, ücretsiz son tarih 1 Aralık 2026, şart sürümü 1
  accepted görüldü. Günlük kota 0 / 15 milyon, 5 dakika 0 / 2,5 milyon;
  hesap concurrency 0 / 8, model 0 / 2 ve fair share aktif. Anlık GET kanıtı
  gelecekteki çıkarım onayı sayılmaz; ölçümler EVREN_ANALYSIS.md içinde.
- Üretimdeki aynı worker imajında altı mevcut EVREN test fonksiyonu HTTP
  MockTransport ile geçti; pytest kurulmadı. Windows sandbox asyncio
  denemesi takılıp kesildi, sonuç üretmedi ve başarılı sayılmadı. Bellekteki
  MOCK önizleme 0.078 ms, 140 UTF-8 byte talimat ve iki plan adımı verdi;
  provider tokenı veya kalıcı kayıt yok. Gerçek socket model POST'u 0.
- Şirket 200.000 ve altı departmanda 30.000 token bütçeleri değişmedi;
  UTC günlük kullanım 0, dört task done ve önceki 26 Kasım timeout kaydı
  aynı. API 120 saniye / lease 180 saniye doğrulandı. Kalıcı EVREN false,
  önceki 27 Kasım onay süresi dolmuş halde. Yeni goal, ProviderUsage veya
  config/bayrak değişikliği yok. Tek çıkarım için yeni açık onay ve taze GET
  kontrolü şart; EVREN_SMOKE_PLAN.md hazırlık/onay bekliyor. AI-01'in genel
  canlı doğrulaması ve gerçek pilot işleri açık.
- 28 Kasım 23:49:31 İstanbul: tek çağrı yardımcısı hazır; sekiz çevrimdışı
  güvenlik testi ve derleme kontrolü geçti. Aynı üretim imajında yalnız
  `--prepare` modu doğrulandı: POST 0, onay bekliyor, config/bütçe ve
  goal/task/provider/audit kayıtları değişmedi; daemon running/restart 0,
  sağlık ok. Eş talimatlı test goal'ü kalıcı tekrar engeli olarak kullanılır.
  Gerçek çıkarım ve onun süre/token/sonuç ölçümü hâlâ yeni açık onay bekliyor.

- 28 Kasım 2026 23:55:24–23:55:34 İstanbul: açık kullanıcı onayıyla
  `deepseek-v4.1-flash` için bir gerçek POST denendi. Süre 5.317,89 ms,
  ProviderUsage `http_error`; tam HTTP durum kodu kaydedilmedi. Retry 0.
  Goal 3, plan task 5 ve review task 6 done; sonuç MOCK fallback olduğundan
  gerçek EVREN kabulü geçmedi. Toplam görev yürütme ölçümü 5.396,81 ms.
- Taze GET seçili model için prompt/completion 0 / 0 CR,
  `free_until=2026-12-01` ve accepted şartları doğruladı. Önce/sonra CR/hold
  0, günlük sağlayıcı kullanımı 0 ve kalan kota 15 milyondu. Token alanları
  null/bilinmiyor; kota sayacının 0 kalması tüketimin kesin sıfır kanıtı değil.
  Uygulamada reported 0 / unconfirmed 1 / reserved 8.000 korundu; şirket ve
  departman limitleri değiştirilmedi. Gerçek departman ataması/yürütmesi yok.
- Cleanup'ta kalıcı EVREN false, paid false ve approved_model None;
  worker aynı d7adefc imajında running/restart 0, DB ve servis sağlığı geçti.
  21 tablodaki eski kayıtlar/config/release/bütçeler korundu; yalnız onaylı
  bir goal, iki task, bir kullanım ve beklenen MOCK mesaj/audit kayıtları
  eklendi. Kanıt/yedek `/var/backups/aisirket/evren-atlas-once-20261128T205521Z`.
  Ayrıntılar EVREN_SMOKE_RESULT.md içinde. Tek denemelik onay kullanıldı;
  goal 3 kalıcı tekrar engeli olarak saklanır. Yeni gerçek test ayrı onay
  ister. Yetkili tek deneme raporlandı; AI-EVREN-02 genel canlı kabulü kısmi.
