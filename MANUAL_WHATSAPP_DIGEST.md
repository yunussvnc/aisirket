# Patrona WhatsApp mesaj taslakları

Patronun 4 Aralık 2026 talebi: sistem müşteri adaylarını bulsun, mesajları hazırlayıp kendisine e-posta göndersin; WhatsApp gönderimini patron kendi numarasından yapsın.

## Davranış ve kabul kriterleri

- Mevcut iş günü keşfi 09:00, zenginleştirme 10:00; yeni paket iş günleri 18:00 İstanbul'da, mevcut gün sonu raporundan ayrı e-posta olarak çalışır.
- Paket en fazla 10 yeni işletme içerir: ad/sektör/konum, kayıttaki mobil numara ve kaynak bağlantısı, kopyalanabilir kişiye özel metin, URL kodlanmış `wa.me` bağlantısı. Bağlantı mesajı kendiliğinden göndermez.
- Yalnız kayıtlı işletme telefonları veya kendi sitesinin yüksek güvenli denetim olguları kullanılır. WhatsApp üyeliği doğrulanmış sayılmaz; sabit hat ve mock kayıtlar seçilmez.
- Taslaklar `awaiting_approval`, `consent_confirmed=false` kalır. E-posta gönderilmesi müşteriye gönderim veya izin teyidi olarak kaydedilmez. Yeni metinler ButikAI markasını kullanır, henüz canlı olmayan WhatsApp entegrasyonunu tamamlanmış gibi anlatmaz.
- Ret/yanıt veren veya başka kanaldan iletişim kurulmuş adaylar, önceki WhatsApp taslakları ve aynı telefonun diğer kayıtları atlanır. Gönderenin telefonundaki olaylar otomatik izlenemez; aynı aday her gün yeniden paketlenmez.
- Tek şirket için açık ortam değişkeni gerekir. Başka şirketin adayları ortak patron adresine taşınmaz. Mevcut satış göndericisi ve WhatsApp Cloud API açılmaz.
- Acil durdurma, satış hattı duraklatma, eksik e-posta/şirket yapılandırması paketi durdurur.
- Şirket/aşama/gün benzersiz kaydı ve SMTP öncesi kalıcı `sending` rezervasyonu vardır. SMTP hatası/belirsizliği `unknown`; otomatik tekrar yoktur. SMTP kabulü telefon/e-posta teslim teyidi değildir.

## Yapılandırma

Worker ortamına eklenen, varsayılan kapalı alanlar:

```env
MANUAL_WHATSAPP_DIGEST_ENABLED=0
MANUAL_WHATSAPP_DIGEST_COMPANY_ID=0
```

Canlıda açılacak şirket: 1. Alıcı mevcut `BOSS_NOTIFY_EMAIL`, yoksa `GMAIL_ADDRESS`. Gmail uygulama parolası yalnız mevcut korumalı ortamda kalır.

## Canlı ön inceleme (4 Aralık 2026)

Salt okunur Oracle kontrolü: web/worker `447de34`, sağlıklı; sosyal DM/yayın bayrakları açık, kuyrukta yalnız bir yayımlanmış gönderi var. Kendi başına medya üretim entegrasyonu veya otomatik görsel/video üretim kuyruğu yok. Gerçek AI DM kabulü henüz kaydedilmemiş.

Satış hattı açık, `auto_send=false`; SMTP yapılandırılmış ve son gün sonu raporunda `emailed=true`. Şirket 1'de 48 işletme, 20 mock olmayan kayıtlı mobil numara var. Bunlar nihai uygun aday veya WhatsApp üyeliği teyidi değildir. 3 Aralık araştırması 0 yeni kayıt; 2 Aralık araştırması 33 kayıt bulmuş.

4 Aralık 2026 01:49 İstanbul: açık patron onayından sonra `f47311a849d593ea6aa66521a08e91416e61d480` Oracle'a kuruldu. Onaylı CI `47217888588` tümü başarılı; imzalı ARM64 artifact `15780727458` (114091499 bayt) checksum ve GitHub provenance kontrolünden geçti. Web/worker aynı sürüm, restart 0, migration 0024. Yeni aktif DB `aisirket_r_f47311a849d5_1796338077`; eski DB/imaj ve root600 yedek `/var/backups/aisirket/manual-digest-before-20261203T223109Z` korundu.

Günlük paket şirket 1 için açıldı. İlk gerçek paket 4 Aralık için 10 taslak (10–19) içerdi, SMTP `smtp_accepted` / `emailed=true` döndü. Bu, gelen kutusuna teslim veya okunma teyidi değildir. Tekrar çağrı ikinci SMTP denemesi yapmadı. Müşterilere otomatik gönderim olmadı: 10 WhatsApp taslağı `awaiting_approval`, izin teyidi false; mevcut 9 e-posta taslağı approved kaldı. Bugünün günlük hakkı ilk paketle kullanıldı; sıradaki zamanlanmış paket **7 Aralık Pazartesi 18:00 İstanbul**.

Satış otomatik gönderimi kapalı; Instagram DM/yayın ayarları ve sağlayıcı dosyası hash'i korundu. Genel Instagram webhook/TLS/imza ve özel yol izolasyonu tekrar geçti. Kendiliğinden görsel/video üretimi bu fazın kapsamında değildir.

## Testler

İzole yerel PostgreSQL 17, sahte SMTP: yeni 9 test dahil **75 test /109,00 saniye** geçti; Ruff ve mypy50 temiz. Alıcı/şirket izolasyonu, aynı gün/sonraki gün tekilleştirme, ret/mock/önceden iletişim, mobil/sabit ayrımı, 10 sınırı, 18:00 planı, SMTP öncesi kalıcı kayıt ve belirsiz gönderimde tekrar engeli doğrulandı. CI tam paket **785 test +155 alt kontrol /600,19 saniye**, iki mimaride tarayıcı ve ARM64 prova geçti. Testlerde gerçek SMTP/Meta/model çağrısı yok; yukarıdaki tek gerçek SMTP, açık canlı kabul onayından sonra yapıldı.
