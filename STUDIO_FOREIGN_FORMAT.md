# Yabancı kanal (Claim Lab) biçim rehberi

Referans: Paper Billions (`@PaperBillionsTV`). 19 Aralık 2026'da YouTube Data API ve
altyazılarla incelendi. Bu rehber **biçimi** öğrenir; içerik, karakter, başlık, kapak ve
metin kopyalanmaz. Amaç benzer bir tür (çizimle anlatılan para/iş hikâyeleri), kendi kimliğimizle.

## Referanstan ölçülenler

| Ölçü | Değer |
|---|---|
| Kanal | 36,6 bin abone, 7,9 milyon izlenme, 17 video (hepsi Kasım–Aralık 2026) |
| Slogan | "Money stories, drawn on paper." |
| Süre | Medyan 21 dk (14–40 dk); en iyi üçü 14–20 dk |
| İzlenme | Medyan ~99 bin; en iyisi 3,4 milyon |
| Konuşma hızı | ~143 kelime/dk (20 dk ≈ 2.900 kelime) |
| Başlık kalıbı | "Why X Just Crashed", "How X Got/Plans …", "Why X Would Fail Without Y" + büyük para rakamı |
| Kapak | Tek karikatür yüz, abartılı ifade, karanlık arka plan, üstte 2–4 kelimelik beyaz/kırmızı rakam |

## İşe yarayan yapı (kopyalamadan, kalıp olarak)

1. **Soğuk açılış (ilk 20 sn):** Bir sahnenin ortasından başla (bir yemek, bir sabah, bir telefon).
   Kim, nerede, ne tuhaf. Sonra tek cümlelik vaat: "This is the story of …".
2. **Sayı şoku:** Hemen somut bir rakam ve günlük hayata çevirisi ("bu, bütün ordu bütçesinden fazla").
3. **Kısa diyalog şakaları:** Anlatıyı bölen 1–2 satırlık karakter repliği (motorda `say` balonu).
4. **Soru zinciri:** Her bölüm bir soruyla biter, sonraki onu cevaplar (referansta video başına 12–63 soru).
5. **"But" dönüşleri:** Her 2–3 dakikada beklenmedik bir kırılma.
6. **Kapanış:** Açılıştaki sahneye dönüş + izleyiciye açık uçlu bir soru.

## Bizim kimliğimiz (farklılaşma kuralları)

- **Kendi slogan ve dünyamız.** Paper Billions'ın adını, sloganını, karakter çizimini, kapak düzenini
  ve renk şemasını kullanma. Motorun kendi kâğıt/marker stili ve kendi renk paletimiz kullanılır.
- **Metin her zaman sıfırdan.** Referans altyazıları senaryo kaynağı değildir; konu seçimi için bile
  aynı haberleri aynı açıdan anlatma. Kaynak birincil haberler/raporlar olmalı.
- **Gerçek kişiler:** Gerçek iş insanları ancak kamuya açık, doğrulanmış olaylarla anlatılır.
  Uydurma replik, özel hayat iması veya karalama yok (referanstaki dramatize sahneler hukuki risk taşır).
  Mümkünse gerçek kişi yerine şirket, ülke veya sistem anlatılır.
- **Sayılar uydurulmaz.** Motor kuralı aynen geçerli: gerçek rakam ya da rakamsız grafik.
- **Reklam/sponsor kalıbı kopyalanmaz.**

## Üretim ayarları

- Süre hedefi: başlangıçta 8–12 dk (≈1.150–1.700 kelime). Kanal büyüdükçe 15–20 dk'ya çık.
- Ses: `en_US-lessac-medium`, cümleler kısa (ortalama 12 kelime).
- Kapak: motor karesinden üretilir; tek karakter, büyük rakam, en fazla 4 kelime.
- Claim Lab'ın mevcut Shorts içerikleri (doğrulama/mit) ile tutarlı alt başlık: "the real story behind
  the number".
