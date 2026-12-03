# WhatsApp talep ve randevu hazırlığı

Patronun API hesabı henüz yok (2 Aralık 2026). Gerçek mesaj alımı/gönderimi ve
gerçek takvim randevusu açılmadı. Demo içindeki konuşma, form ve işletme listesi
birlikte çalışan örnek akıştır; kayıtlar yalnız o sayfa oturumundadır.

Hazır kapsam: hizmet → gün → uygun saat → ad/telefon → onay; ortak saat
çakışması kontrolü, saat değişikliği, iptal ve sıfırlama. Sekiz sektör demosu bu
akışı içerir. Yenileme taslakları yalnız mevcut işletme verisini kullanır.

`backend/whatsapp_cloud.py` Meta adaptör hazırlığıdır: verify-token kontrolü,
ham gövdede HMAC-SHA256 imzası, telefon kimliğine göre olay ayrımı, sınırlı
gövde/metin, aynı payload içinde olay tekilleştirme ve kapalı gönderim anahtarı.
İsteğe bağlı yanıt taşıyıcısı yalnız gelen mesaja 24 saat içinde yanıt verir;
otomatik tekrar yoktur. Ağ testleri MockTransport ile yapılır.

Bu modül henüz genel bir webhook uç noktası veya gerçek takvim değildir.
Canlı bağlantı öncesi gerekenler:

1. Meta Business hesabı, kayıtlı WhatsApp numarası/phone-number-id ve uygun
   yetkili erişim tokenı; app secret ve uzun rastgele verify token.
2. Meta'nın erişebileceği HTTPS callback. Mevcut yalnız Tailscale paneli bu
   gereksinimi karşılamaz; genel endpoint yayını ayrıca patron onayı ister.
3. İşletmeye ait gerçek hizmet/süre/müsaitlik takvimi; kalıcı talep/kayıt,
   şirket izolasyonu, olay-id tekilleştirme ve çakışma kilidi.
4. Webhook route'unu kalıcı kuyruğa ve takvime bağlama, dış iletişim onayı,
   tek izinli numarayla canlı kabul. Bunlar API hesabı sağlanınca ayrı fazdır.

Adaptör ayarları: WHATSAPP_ENABLED=0, WHATSAPP_SEND_ENABLED=0,
WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_ACCESS_TOKEN, WHATSAPP_APP_SECRET,
WHATSAPP_VERIFY_TOKEN, WHATSAPP_GRAPH_VERSION. Anahtar değerleri repoya,
tarayıcıya ve loga yazılmaz. Sürüm Meta hesabında desteklenen sürümden seçilir.
Bu değişkenler şimdilik adaptör hazırlığı içindir; Compose'a veya üretime
eklenmez. Hesap olmadan yalnız anahtar açarak canlı otomasyon kurulmuş olmaz.

Kaynak: [Meta webhook doğrulaması](https://developers.facebook.com/docs/graph-api/webhooks/getting-started),
[Meta SDK webhook sözleşmesi](https://whatsapp.github.io/WhatsApp-Nodejs-SDK/api-reference/webhooks/start/).

3 Aralık 2026: WhatsApp + Instagram ve genel yayın için güncel hesap,
Coexistence, izin, ücret ve kabul araştırması
[META_PUBLIC_LAUNCH_PLAN.md](META_PUBLIC_LAUNCH_PLAN.md) içindedir. Patron
bağlantı/yayın hazırlığını istedi; alan adı, hesap ve numara seçimi henüz
netleşmedi. Üretim erişimi veya gerçek mesaj ayarı değiştirilmedi.
