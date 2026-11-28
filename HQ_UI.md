# Genel Merkez arayüzü (feature/future-headquarters)

28 Kasım 2026: panel arayüzü, gerçek backend verilerine bağlı izometrik sanal
ofise dönüştürüldü. Durum: **prototip tamamlandı, patron incelemesi bekliyor**.
Backend, veritabanı, migration ve güvenlik başlıkları değiştirilmedi; üretim
sunucusuna dokunulmadı, `main` dalına gönderim yapılmadı.

## Kapsam

- `web/index.html`: sinematik giriş kapısı, sol menü (mobilde alt sekme
  çubuğu), yedi görünüm: Genel Merkez, Komuta, Finans, Satış, Keşif,
  Fırsatlar, Ekip. Mevcut form/öğe kimlikleri korundu.
- `web/hq.js`: SVG izometrik ofis (patron odası, Atlas genel müdür odası,
  toplantı salonu, altı departman, 25 masa/bilgisayar), çalışan profili
  çekmecesi (Profil, Görevler, Raporlar, Performans), departman çekmecesi,
  canlı faaliyet akışı, departmanlar arası görev akışı çizgileri, KPI'lar,
  finans/token/API görselleri, yakınlaştırma ve sürükleyerek gezinme.
- `web/avatars.js`: harici servis olmadan 25 farklı prosedürel SVG insan
  portresi (ten, saç modeli/rengi, gözlük, sakal, kıyafet).
- `web/app.js`: yalnız giriş kapısı, avatar, olay bildirimleri ve varsayılan
  koyu tema için küçük değişiklikler; mevcut iş akışları aynı.
- `web/fonts`: Inter ve Space Grotesk (SIL OFL 1.1, lisans dosyaları ekli).
  CSP `default-src 'self'` olduğundan fontlar yerelde sunulur.

## Gerçek veri kuralları

Hiçbir çalışma durumu uydurulmaz. Durumlar şu API'lerden türetilir:
`/api/organization`, `/api/goals`, son 8 hedef için
`/api/goals/{id}/assignments`, EVREN kaydı olan hedefler için
`/api/goals/{id}/provider-usage`, `/api/operations`, `/api/finance`,
`/api/token-budgets`, `/api/leads`, `/api/businesses`, `/api/opportunities`.

| Durum | Kaynak |
| --- | --- |
| Acil durdurma | `operations.stopped` |
| Pasif | `employee.active = false` |
| Atlas plan yapıyor / inceliyor / kuyruk | `mock_plan`/`mock_review` görev durumları |
| Görev yürütüyor | açık departman görevi + çalışan `department_execute` |
| Departman görevinde | departmanda `assigned` görev |
| Hazır | etkin ve açık görev yok |

Görev ataması backend'de departman düzeyinde tutulduğu için ekip üyeleri
departman görevini paylaşır; bu not arayüzde de gösterilir. Akış çizgileri
Atlas plan adımlarındaki departmanlardan ve departman görevlerinden çizilir.

## Kaynak sınırları (Oracle ARM64, 2 CPU, 10 GB)

Derleme adımı, yeni bağımlılık, harici CDN veya ücretli servis yok. Çizim ve
animasyonlar tarayıcıda SVG/CSS ile yapılır. Sunucu yükü: 15 saniyede bir ve
yalnız sekme görünürken yenileme; ayrıntı istekleri son hedeflerle sınırlı.
`prefers-reduced-motion` desteklenir. Toplam varlık boyutu ~290 KB
(fontlar ~200 KB).

## Kabul kriterleri ve test sonuçları (yerel)

- [x] PostgreSQL 16 + uvicorn + worker yerelde çalıştı, `/health` ok.
- [x] `pytest`: 37 geçti, 26 subtest geçti (backend değişmedi).
- [x] `tests/browser-smoke.cjs` yeni gezinmeyle güncellendi ve geçti:
      25 ofis masası, Atlas profili ve sekmeleri, eski tüm akışlar
      (hedef, keşif, CSV, CRM, teklif, görüşme, tema, fırsat, finans,
      token, acil durdurma, çıkış).
- [x] Playwright ekran görüntüleri: 1600/1440 masaüstü, 390 px mobil,
      açık/koyu tema, profil çekmecesi, yakınlaştırma. Konsol hatası yok
      (yalnız girişten önceki beklenen 401).
- [x] Canlı durum doğrulaması: worker durdurulup gerçek hedef verildiğinde
      Atlas "Kuyrukta görev var" ve toplantı salonu "Gündem #6" gösterdi;
      acil durdurmada tüm çalışanlar kırmızı uyarıya geçti; worker yeniden
      başlayınca görevler tamamlandı ve Atlas "Hazır"a döndü.

## Açık işler

- Çalışan bazlı görev ataması ve çalışan performans kaydı backend'de yok;
  eklenirse `employeeState` doğrudan kullanabilir.
- Faaliyet akışı için zaman damgalı audit API'si yok; sıralama hedef no ile.
- Üretim dağıtımı patron onayı ister.
