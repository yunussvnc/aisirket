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
Kullanıcı gerçek API çağrısını yasakladı: `EVREN_ENABLED=false` olarak
kalmalı; ücretli API kapalı, SerpAPI 0, Ollama yok. Sağlayıcı testi veya yeni
görev başlatmayın. Güncelleme mevcut EVREN onayını yenilemedi.
Release recovery işaretleri yok; otomatik güncelleme timer'ı inactive.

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

Faz 03 EVREN için EVREN_ANALYSIS.md sırasını uygulayın. Önce resmî OpenAPI,
salt okunur model/fiyat, kota ve şart yanıtlarını doğrulayın. Ücretsiz CR
koşulları kanıtlanmadan çıkarım başlatmayın. AGENTS.md'deki sürekli izinle,
doğrulanan faz sonları Türkçe commit başlığı ve açıklamasıyla `origin/main`
dalına gönderilir; uzak commit doğrulanır ve force push kullanılmaz.
Ücret, bu onaylı Oracle güncellemesi dışındaki canlı dağıtımlar, dış iletişim
ve iş başvurusu için patronun ayrı onayı gerekir.

Hetzner kılavuzu SERVER_SETUP.md dosyasında. Üretim profili yerel
prova gördü. Gerçek EVREN erişimi sağlandığında önce salt okunur bilgi
uç noktalarını doğrulayın. Kurallar ücretsiz ve sıfır CR ise günlük
şirket ve departman limitlerini ayarlayarak küçük bir iş deneyin.
