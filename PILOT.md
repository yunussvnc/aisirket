# Gerçek pilot hazırlığı

İlk pilot İstanbul, Osmaniye, Mersin ve Hatay'da restoran, kafe, berber ve
güzellik merkezleriyle başlar. Patron, kullanımı ve saklaması izinli bir
kaynağı onaylamadan toplanan verileri gerçek pilotta kullanmayın.

1. Kaynağın URL'sini, şartlarını ve tarihini kaydedin. İzinli CSV veya
   manuel kayıtla başlayın. SerpAPI kullanılacaksa sağlayıcının mevcut
   kotasını, ücretini ve Google Maps verisinin kullanım şartlarını doğrulayın.
2. Kaynağı ve veri işleme gerekçesini inceleyin. Patron,
   `PUT /api/businesses/{id}/pilot-review` üzerinden kararı ve notu kaydeder.
   Bu kayıt patron incelemesini gösterir. İletişim izni ayrı bir karardır.
3. Nitelikli adayları CRM'e alın. Taslak kapsam ve fiyatı inceleyin.
   Gerçek müşteri teması için kanal ve mesaj bazında ayrı onay alın.
4. Üç şablonla demo oluşturun. Her demo için işletmenin doğruladığı içerik,
   mobil kontrol sonucu ve varsa yayın onayı kaydedilsin.
5. `GET /api/pilot/report` kaynaklı kayıt, incelemesi tamamlanmış işletme,
   nitelikli aday ve teklif taslağı sayılarını verir. Mock ve işaretli yerel
   test kayıtları pilot sayılarından çıkarılır.

Hedefler 100 doğrulanmış işletme, 20 nitelikli fırsat, 10 teklif taslağı ve
3 işletme onaylı demodur. Gerçek ödeme ve pilot demosu ayrı kanıtla ölçülür.
Bu ortamda SerpAPI anahtarı tanımlı görülmedi ve izinli bir pilot veri kümesi
sağlanmadı. Gerçek hedeflerin karşılandığı doğrulanmadı.

İlk parti için `POST /api/pilot/import-csv` uç noktasına
`{"content":"name,category,city,source_url\n…","source_permitted":true}`
gönderin. Her satırda kaynak bağlantısı gerekir ve bir parti 10 kaydı geçemez.
İzinli SerpAPI için `POST /api/pilot/discover` aynı beyanı ve en fazla 10
sonuç sınırını uygular. Her iki akışta kayıtlar ilk aşamada inceleme bekler.
Canlı pilot için izinli veri ve erişim BLOCKED.

Patron SerpAPI hesabında şimdilik 250 arama kotası olduğunu bildirdi.
Bu sayı sağlayıcı hesabından doğrulanmadı. Çalışan ortam SerpAPI alan adına
bağlanamıyor. Varsayılan Compose ayarı çağrıları kapalı tutar.
