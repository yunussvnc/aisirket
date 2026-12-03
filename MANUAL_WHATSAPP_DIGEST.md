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

Bu faz kodu henüz Oracle'a kurulmadı; yeni günlük paket ve ilk paket gönderimi başlamadı. Mevcut müşteriye otomatik e-posta ve WhatsApp gönderimi açılmadı. Canlı kurulum için somut testli sürüm onayı alınacak.

## Testler

İzole yerel PostgreSQL 17, sahte SMTP; gerçek Meta, SMTP veya ücretli model çağrısı yok. Alıcı/şirket izolasyonu, aynı gün/sonraki gün tekilleştirme, ret/mock/önceden iletişim, mobil/sabit ayrımı, 10 sınırı, 18:00 planı, SMTP öncesi kalıcı kayıt ve belirsiz gönderimde tekrar engeli test edilir. Sonuçlar faz tamamlandığında PROGRESS/HANDOFF/TEST_REPORT'a işlenir.
