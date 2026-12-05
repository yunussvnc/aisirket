# ButikAI site medya paketi

Ürettiğin dosyaları `D:\aisirket\website-medya\gelenler` klasörüne at.
Bu klasör hazırlık içindir; dosyalar kendiliğinden siteye veya Instagram'a yayımlanmaz.

## Üretim sırası

Her numaralı dosyadaki promptu Gemini'ye ayrı mesaj olarak gönder. Görsel/video
üretimini hesabında destekleyen modu seç. Boyut ve süre seçenekleri varsa aşağıdaki
hedefleri seç; seçenek yoksa en yakın çıktıyı al, asıl dosyayı sakla.

| Sıra | Prompt | Kaydet | Kullanım / hedef |
| --- | --- | --- | --- |
| 1 | 01-ana-gorsel.md | 01-hero.png | Ana ekran görseli, 16:9, tercihen 1920×1080 |
| 2 | 02-ana-video.md | 02-hero.mp4 | 01'i referans ekle; ana ekran, 16:9, yaklaşık 8 sn, sessiz |
| 3 | 03-otomasyon-dongu.md | 03-otomasyon.mp4 | GIF gibi dönen süreç animasyonu, 16:9, yaklaşık 8 sn |
| 4 | 04-web-tasarim.md | 04-web-tasarim.png | Web tasarım hizmeti, 4:3, tercihen 1600×1200 |
| 5 | 05-isletmeler.md | 05-isletmeler.png | Sektörler bölümü, 16:9, tercihen 1920×1080 |

Önce 1 ve 2 yeterli; diğerlerini aynı görsel dilini beğenirsek üret.
Promptlar İngilizce yazıldı; içlerindeki sahne tariflerini doğrudan kopyala.
01 görselini sonraki üretimlere de stil referansı olarak ekleyebilirsin.
Ek varyasyonları `01-hero-v2.png` gibi adlandır.

## Görsel yaklaşım

5 Aralık 2026 kullanıcı kararı: ana tasarım ilham kaynağı her zaman
[Pear](https://pear.no/). ButikAI ve işletme demolarında hikâye akışı, kaydırmaya
bağlı sahneler, güçlü tipografi ve geniş görsel alanlar bu referansla değerlendirilir.
Marka, içerik ve ticari vaatler ilgili işletmeye özgü hazırlanır. Mobil okunurluk,
hareket azaltma tercihi ve hızlı erişilen iletişim eylemleri korunur.
Önceki bağımsız görsel promptları hazırlık malzemesidir; Pear tarzı kesintisiz bir
ana sahne için ayrıca birbirine bağlı sahne/video planı gerekir.

ButikAI: küçük ve orta ölçekli işletmeler için web sitesi, müşteri iletişimi ve
otomasyon. Mevcut site paleti: lacivert #030712, turkuaz #2dd4bf, mor #8b5cf6.
Sıcak insan sahneleri ve az sayıda sade dijital öğe kullan. Başlık ve butonları
görsele gömme; siteye gerçek metin olarak ekleyeceğiz. Görseller temsili anlatımdır;
gerçek müşteri, gerçek panel veya doğrulanmış ürün performansı diye sunulmaz.

## Siteye eklerken kabul kriterleri

- Görsellerin oranı, keskinliği ve ortak stili kontrol edilir; bozuk yazılar elenir.
- GIF yerine MP4/WebM tercih edilir. Orijinal dosyayı sıkıştırmadan sakla.
- Entegrasyonda ana video için yaklaşık 2–4 MB hedeflenir; gerekirse dönüştürülür.
- Video sessiz, satır içinde oynayan ve poster görselli olur; hareket azaltma
  tercihinde sabit görsel gösterilir. Başlık ve butonlar okunur kalır.
- Mobil kırpma, yükleme süresi ve gerçek tarayıcı kontrolü entegrasyonda yapılır.

Durum: klasör ve promptlar hazır. Henüz üretilmiş medya veya site entegrasyonu yok.
