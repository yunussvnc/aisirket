# Devam noktası

28 Kasım 2026 (Europe/Istanbul): mevcut Oracle sunucusunda patronun onaylı
`d7adefca652d9b18ed1c4d97e58beae39df20c38` güncellemesi tamamlandı.
Checkout, web ve worker aynı SHA'da; web/worker running, restart sayıları 0.
DEPLOY-ORACLE-02 sunucu kabulü ve 21 tabloda veri bütünlüğü doğrulandı;
kanıtlar TEST_REPORT.md içinde. Windows yerel SSH tünelinden sertifika
doğrulamalı sağlık/panel/varlık erişimi ve yetkisiz erişim reddi de geçti.
Test tüneli kontroller tamamlandıktan sonra kapatıldı.

Üretim veritabanı `aisirket_r_d7adefca652d_1795897874`; önceki `aisirket`
veritabanı ve korumalı `/var/backups/aisirket/before-d7adefc-20261128T202941Z`
yedeği saklanıyor. Eski veritabanını, imajları veya yedekleri silmeyin.
`production.env` root:root 0600, ayrı `evren.env` root:1000 0640;
worker yalnız ayrı dosyayı `/app/.env` yoluna salt okunur bağlıyor.
Güncel kullanıcı sınırı: salt okunur metadata GET kontrolleri serbest;
gerçek tek EVREN çıkarımı ancak yeni açık onaydan sonra yapılabilir.
`EVREN_ENABLED=false` olarak kalmalı; ücretli API kapalı, SerpAPI 0, Ollama
yok. Onaydan önce gerçek çıkarım, yeni goal veya onay süresi yenilemesi yok.
Güncelleme mevcut EVREN onayını yenilemedi.
Release recovery işaretleri yok; otomatik güncelleme timer'ı inactive.

28 Kasım 23:40–23:44 İstanbul ön kontrolünde Oracle üzerinden gerçek GET ile
`deepseek-v4.1-flash` prompt/completion fiyatı 0 CR, `free_until=2026-12-01`
ve şart sürümü 1 accepted doğrulandı. Günlük 0 / 15 milyon ve 5 dakika
0 / 2,5 milyon token; hesap concurrency 0 / 8, model 0 / 2, fair share aktif;
held CR ve remaining CR 0. Altı mevcut EVREN test fonksiyonu aynı üretim
worker imajında HTTP MockTransport ile geçti; Windows sandbox denemesi sonuçsuz
kesildi. Gerçek model POST'u 0. MOCK yalnız bellekte 0.078 ms önizlendi.
Yeni kalıcı kayıt/bütçe/config değişikliği yok; dört task done, önceki tek
26 Kasım timeout kaydı aynı. Şirket 200.000 / departmanlar 30.000 token.

AI-EVREN-02 **partially_implemented / onay bekliyor**. Ücretsiz onay süresi
`2026-11-27T18:45Z` tarihinde dolmuş halde; kalıcı dosyada yenilenmedi.
[EVREN incelemesi](EVREN_ANALYSIS.md) gerçek GET kanıtını,
[EVREN smoke planı](EVREN_SMOKE_PLAN.md) onaylanacak tam talimatı ve tek POST
sınırlarını içerir. Gerçek smoke yapılmadı. Planlanan 8.000 token rezervasyonu
kesin sağlayıcı tüketim tavanı değildir; 120 saniye API / 180 saniye lease,
retry 0. Mevcut bütçeleri değiştirmeyin; tek çağrı için bağımsız sayaç ve
hedef task koruması gerekir. Onaydan sonra fiyat/kota/şartları yeniden GET
ile doğrulayın; sırları çıktıya yazmayın. AI-01'in genel canlı doğrulaması açık.

Tek çağrı yardımcısı `scripts/evren-atlas-smoke.py` hazır; sekiz çevrimdışı
güvenlik testi geçti. Son kaynak 23:49:31 İstanbul'da aynı imajdan yalnız
`--prepare` ile doğrulandı: POST 0, onay bekliyor; config/bütçe ve
goal/task/provider/audit durumu değişmedi. Daemon running/restart 0, sağlık
ok. Eş talimatlı mevcut goal, durumundan bağımsız olarak yeni execute'ü
engeller; bağlantı kopmasında yeniden çalıştırmayın. Yürütme modu henüz
çalıştırılmadı. Onay gelirse planın bütün sınırlarını uygulayın; onaydan önce
worker durdurma, test goal'ü veya geçici çıkarım izni oluşturmayın.

İkinci SSH bağlantısında TCP/22 zaman aşımı yeniden görüldü; kök neden
kanıtlanmadı. Windows betiği sabit host anahtarı/fingerprint doğrulamasını
koruyor; ConnectTimeout 20, ConnectionAttempts 3, ServerAliveInterval 15,
ServerAliveCountMax 3. Timeout sonrası tekrar güncellemeden önce checkout,
çalışan imaj ve servis durumunu kontrol edin.

Faz 15 mimari yol haritası hazır. Faz 14'ün gerçek pilot hedefleri açık.
Önce PILOT.md içindeki izinli kaynak ve ölçüm akışını kullan. Erişim
sağlandığında canlı keşfi, kaynak incelemelerini ve üç onaylı demoyu kaydet.
SaaS uygulaması için SAAS_ROADMAP.md pilot doğrulamasına bağlıdır.

README.md ile yerel Compose'u başlat. Patron için mevcut yerel .env dosyasını
kullan. Tarayıcı kontrolleri [YEREL TEST] işaretli kayıtlar oluşturabilir.
TEST_REPORT.md yerel kanıtları, TASKS.md kapsamdaki açık işleri listeler.
Özellikle Faz 01 profil yönetimi, Faz 03 canlı sağlayıcılar ve canlı iletişim
entegrasyonları ilgili fazlarda açık. Harcama, dış işlem ve canlı dağıtım
için patronun ayrı onayını al.

Faz 03 EVREN için EVREN_ANALYSIS.md ve EVREN_SMOKE_PLAN.md sırasını uygulayın.
Gözlenen ücretsiz koşullar yeni çıkarım izni sayılmaz; açık kullanıcı onayı
ve güncel GET kanıtı olmadan çıkarım başlatmayın. AGENTS.md'deki sürekli izinle,
doğrulanan faz sonları Türkçe commit başlığı ve açıklamasıyla `origin/main`
dalına gönderilir; uzak commit doğrulanır ve force push kullanılmaz.
Ücret, bu onaylı Oracle güncellemesi dışındaki canlı dağıtımlar, dış iletişim
ve iş başvurusu için patronun ayrı onayı gerekir.

Hetzner kılavuzu SERVER_SETUP.md dosyasında. Üretim profili yerel prova gördü.
Oracle üzerindeki EVREN GET erişimi doğrulandı; tek gerçek deneme ayrı açık
onay bekler. Gerçek pilot, departman yürütmesi ve diğer fazların eksikleri açık.
