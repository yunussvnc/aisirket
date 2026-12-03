# Demo ve otomasyon kabul planı

2 Aralık 2026. Patron tüm demoların yenilenmesini, yazılım uzmanı rolünün
güçlendirilmesini ve önce WhatsApp talep/randevu akışının hazırlanmasını istedi.

Tasarım: restoran için kobalt (#173bb7), açık mavi (#e8efff), limon (#dde884),
beyaz (#fbfcff), mürekkep (#182a46); berber için gece mavisi (#18323d), sis
(#edf2ef), bakır (#b5764f), beyaz (#fafcfb), koyu metin (#152a31); güzellik için
mürdüm (#563249), lavanta (#e7daf1), pudra (#f9f4f8), adaçayı (#c8d9cc),
koyu metin (#352637). Restoranın büyük, açık renkli menü düzeni; berberin koyu
vitrini ve keskin tipografisi; güzelliğin yumuşak çizgileri birbirinden ayrılır.
Başlıklarda Georgia veya Trebuchet, gövdede sistem sans kullanılır. Harici font,
stok fotoğraf isteği, uydurma yorum ve başarı sayısı yoktur.

İlk tasarım incelemesi: yalnız rengini değiştiren ortak kart şablonu yeterli
değildir. Her kategoriye ayrı vitrin, farklı içerik hiyerarşisi ve telefon
ekranında kullanılabilir birincil işlem uygulanacak. Gerçek veriye dayalı
yenilemelerin eksik bilgi ve güvenlik kuralları korunacak.

Kabul:

- Restoran, berber, güzellik ve genel yenileme şablonları masaüstü/mobilde
  görsel olarak incelenir; 360/768/1440 pikselde yatay taşma olmaz.
- Gezinme, hizmet seçimi, talep, gün/saat seçimi, onay ve iptal denenir.
- WhatsApp örnek konuşması gerçek mesaj göndermez; bağlantı yoksa açıkça
  örnek akış olarak gösterilir. Gerçek bağlantı ayrı yapılandırma ister.
- Eksik işletme verileri uydurulmaz; örnek hizmetler görünür biçimde etiketlenir.
- İsim/şehir ve dış siteden alınan metinler HTML veya betik çalıştıramaz.
- Uzman rolü, tasarım/uygulama/test kanıtı ister; yayın ve müşteri iletişimi
  insan kontrolünde kalır. Mevcut patron bütçe/izin ayarları korunur.
- Gerçek test sonuçları TEST_REPORT, PROGRESS, HANDOFF ve TASKS'a kaydedilir;
  onaylı satış sürümü d522d38 ile yeni demo değişiklikleri karıştırılmaz.

Kapsam genişletmesi: diş kliniği, veteriner, toptancı ve klinik dahil sekiz
sektör demosu ve aynı sektörlerin sekiz doğrulanmış yenileme görünümü.
Kategori otomatik seçilir; klinik işletmeye restoran demosu önerilmez.
Panelden WhatsApp örnek akışı ve mevcut siteden yeni web taslağı/rapor/ZIP
hazırlama erişilebilir. Eski onaylı kayıtlar sessizce değiştirilmez; yeni
taslak üretildiğinde yeni tasarım kullanılır.
