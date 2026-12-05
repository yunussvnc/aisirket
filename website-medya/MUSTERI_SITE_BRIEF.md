# Potansiyel müşteriler için premium web sayfaları

5 Aralık 2026 kullanıcı talimatı. Bu belge uygulama brifidir; tamamlanmış müşteri
sayfaları veya canlı yayın değildir.

## Ön koşullar

- `design-dna`, `frontend-design`, `design-taste-frontend`, `scrollcraft`
  birlikte kullanılacak. Scrollcraft'ın yerel klasör adı `scroll-craft`.
- Kullanıcı dört beceri kurulmadan tasarıma başlanmamasını açıkça istedi.
- Dört becerinin SKILL.md dosyaları mevcut. Taste Skill, resmi
  `Leonxlnx/taste-skill` deposunun `952435f63acece7d2fcb4b4d3c1786c1c43603e0`
  sürümünden indirildi; 1.631 dosyanın her birinin Git blob hash'i doğrulandı,
  ardından resmi skill-installer doğrulama/kopyalama yordamıyla kuruldu.
- İlk işletmeler Atlas'ın gerçek bekleyen aday kayıtlarından seçilecek;
  işletme adı, hizmet, iletişim veya referans uydurulmayacak.

## Kullanıcının tasarım standardı

Ana ilham kaynağı https://pear.no/. Önce referansın tipografi ağırlığı, boşluk
ritmi, yoğunluğu, sadeliği ve scroll hikâyesi incelenecek; işletmeye özgü yeni
bir görsel yön oluşturulacak. Orijinal bir sonuç, güçlü editoryal tipografi,
sinematik ve kesintisiz geçişler, ölçülü metin açılımları, sade içerik bölümleri
ve görünür iletişim eylemleri hedeflenecek. Masaüstü ve mobil ayrı kompozisyon
ve hareket kararlarıyla ele alınacak. Performans ve erişilebilirlik korunacak.

Çalışma sırası: Design DNA analizi → Frontend Design ile görsel yön → Taste
Skill ile editoryal değerlendirme → Scrollcraft ile geçiş ve tempo. Tasarım
kararları uygulamadan önce kısa açıklanacak.

## Video açıklaması

İngilizce örnek prompt videonun `public` klasöründe hazır olduğunu varsayıyordu.
Dosya incelemesinde yalnızca beş SVG bulundu. Kullanıcı sonrasında video/scroll
mekanizmasını ayrıntılandırdı; ücretsiz, temsili Pexels salon/bakım klipleriyle
scroll kontrollü önizlemeler hazırlandı. Kullanıcı video sağlamış gibi raporlanmaz.

Daha sonra video sağlanırsa: scroll aralığı tam video zaman çizgisine eşlenecek;
aşağı kaydırma ileri, yukarı kaydırma geri götürecek. Otomatik oynatma yerine
kullanıcı ilerlemesi esas olacak. Anlamlı sahne anlarıyla metinler ortak zaman
çizgisinde eşleşecek; mobil ve hareket azaltma için uygun alternatif hazırlanacak.

## Teslim ve kabul

- Gerçek aday kaynağı ve her işletmeye ait doğrulanmış içerik kaydedilecek.
- Her işletme için ana sayfa, hizmet anlatımı ve iletişim bölümü hazırlanacak.
- Yapı/çalışma hataları giderilecek; masaüstü, mobil, klavye ve hareket azaltma
  kontrollerinin gerçek sonuçları kaydedilecek.
- Video kullanılmışsa ileri/geri ve farklı kaydırma hızlarında senkronizasyon
  gerçek tarayıcıda doğrulanacak; kullanılmamışsa bu kontrol uygulanamaz yazılacak.
- Yerel sunucu başlatılacak ve doğrulanmış localhost adresi paylaşılacak.
- Sayfalar ve kaynak kayıtları kalıcı dosyalarda, özet ve dosya yolları AI
  hafızasında saklanacak. Atlas şirket hafızası ile yerel ajan hafızası
  birbirinden ayrı raporlanacak.
- Vercel üzerinden yayın daha sonraki aşamadır. Bu brif yayına çıkılmış veya
  işletmelere mesaj gönderilmiş anlamına gelmez.

## Mevcut durum

6 Aralık 2026: kullanıcı Atlas e-postasındaki taslak 10–19 listesini paylaştı;
10 müşteri sayfası ve koleksiyon `client-sites/public/` içinde hazır.
50 ekran ölçümü, 10 masaüstü/3 mobil video akışı, 10 form ve 10 reduced-motion
kabulü dahil 426 kontrol geçti. Son klavye odağı düzeltmesi temsilci sayfada
59 ek kontrolle geçti. Kaynaklar, açık tasarım denetimi bulguları ve yayın
öncesi eksikler `client-sites/ACCEPTANCE.md` içinde kaydedilir.
Yerel adres http://localhost:8766/ . Atlas şirket hafızasına aktarım, kayıtlı
SSH anahtarı bu bilgisayarda bulunmadığı için bekliyor; yerel proje hafızası ve
aktarım kuyruğu ayrıdır. Vercel yayını veya müşteriye gönderim yapılmadı.
