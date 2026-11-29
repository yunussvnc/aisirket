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

## Faz 10: kişiye özel ajan durumları ve iş gücü ekranları (29 Kasım 2026)

Durum: **tested (denetim bekliyor)**. Yalnız `web/`, `tests/browser-smoke.cjs` ve
dokümanlar değişti; backend, veritabanı ve güvenlik başlıkları aynı. Yeni dosya
`web/workforce.js` (CSP uyumlu: satır içi betik/stil yok, tüm API verisi
`textContent` ile yazılır).

### Yeni veri kaynakları (şirket kapsamlı, oturumla)

| Kaynak | Kullanım |
| --- | --- |
| `GET /api/workforce/office` | Her çalışanın durumu, `in_meeting`, `goal_progress`, açık toplantılar. Ofis animasyonu yalnız bu değerden türer. |
| `GET /api/workforce/goals` (+ `/{id}`, `/messages`) | Otonom hedef listesi; en çok **3 etkin hedefin** ayrıntısı akış çizgilerine, seçili hedefin ayrıntısı ve mesajları Komuta panelinde. |
| `GET /api/workforce/agents/{id}` (+ `/memories`) | Çalışan çekmecesi: profil, iş geçmişi, mesajlar, metrikler, hafıza. |
| `GET /api/workforce/meetings` (+ `/{id}`) | Toplantı listesi; KPI için son 3 tamamlanmış toplantının kararları. |
| `GET /api/workforce/schedules` (+ `/{kind}/runs`) | Planlı işler (yalnız Komuta görünürken yoklanır). |
| `GET /api/workforce/tool-calls?status=awaiting_approval` | **İsteğe bağlı** (Faz 9). Varlığı bir kez `/openapi.json`'dan okunur; yoksa "Araç onayları" bölümü gizlenir ve istek atılmaz. |

Yoklama aynı 15 sn / yalnız görünür sekme döngüsüdür. Tur başına ek istek:
office, goals, meetings (+ en çok 3 hedef + en çok 3 toplantı ayrıntısı); seçili
hedef/toplantı, açık çekmece ve Komuta'daki zamanlamalar için birer istek.
Veri değişmediyse DOM yeniden çizilmez (odak ve açık `<details>` korunur); kullanıcı
bir forma yazarken çekmece ve zamanlama listesi yoklamayla yeniden çizilmez.

### Ofis durum eşlemesi

| `office.state` | Görsel durum | Etiket |
| --- | --- | --- |
| `working` | `work` (yazma animasyonu) | Görev yürütüyor |
| `queued` | `queue` | Sırada işi var |
| `waiting_dependency` | `assigned` | Bağımlılık bekliyor |
| `idle` | `idle` | Hazır · iş bekliyor |
| `inactive` | `off` | Pasif · etkin değil |
| `emergency_stop` | `halt` | Acil durdurma |
| `in_meeting = true` | masadaki kişi soluk + "Toplantıda" rozeti; toplantı salonunda sandalyede portre | Toplantıda |

`/api/workforce/office` alınamazsa eski departman düzeyi türetme (Faz 1-3) yedek
olarak kullanılır ve ofis notu bunu açıkça yazar. İlerleme "2/4 iş" biçiminde
gerçek iş sayısıdır; yüzde gösterilmez. Toplantı salonu `office.meetings`
(konu, tur / planlandı) ve gerçek katılımcıları gösterir. Departman akış çizgileri
etkin hedeflerin iş öğelerinden çizilir (`running > queued > unstaffed > blocked >
failed > done`); iş öğesi yoksa eski departman görevlerine düşer. KPI "Onay bekleyen" =
onay bekleyen hedefler + patron kararı bekleyen toplantı maddeleri (son 3 toplantı
ile sınırlı) + varsa araç onayları.

### Ekranlar

- **Çalışan çekmecesi** (avatar tıklaması): Profil (rol, uzmanlık, sorumluluklar,
  araçlar, yasaklılar, model tercihi, günlük token limiti; Etkinleştir/Pasifleştir
  onay penceresiyle, limit ve model formları), Görevler (mevcut iş + geçmiş; MOCK
  çıktılar "MOCK · doğrulanmamış"), Raporlar (yalnız metin, `white-space: pre-wrap`),
  Performans (`veri yok` dahil), Hafıza (etiket/kaynak/doğrulama; patron formu,
  `customer_fact` için açık rıza kutusu zorunlu, "Arşivle" = yumuşak silme),
  Mesajlar. API `detail` hata iletisi durum çubuğunda görünür. Çekmece
  odak tuzağı ve Escape ile kapanır; çekmece alınamazsa eski çekmeceye düşülür.
- **Komuta**: "Otonom hedef (Atlas ekibi)" paneli (oluştur, hedef listesi, iş
  öğeleri, kullanım/limit, plan kaynağı ve notu, nihai rapor, mesaj zaman çizgisi,
  Onayla / Reddet (not) / İptal et — hepsi onay penceresiyle). Personeli olmayan iş
  için "Çalışanı etkinleştir" kısayolu aynı departmandan pasif bir çalışanın
  çekmecesini açar; etkinleştirme yine çekmecede onaylanır. Eski "Atlas'a emir ver"
  formu ve `#goals` listesi aynen çalışır.
- **Toplantı** (yeni rail öğesi): oluşturma (konu, gündem satırları, yalnız ETKİN
  çalışanlardan katılımcı, 1-3 tur), liste, tur tur görüşmeler (kaynak rozeti),
  patron kararı gereken maddelerde onay/red, iptal.
- **Planlı işler** (Komuta altında): 6 zamanlama, hepsi varsayılan kapalı; açma
  yalnız "Kaydet" + onay penceresiyle olur. "Şimdi çalıştır" onay ister ve
  zamanlamayı açmaz. Çalışma kayıtları raporlarıyla (metin) listelenir.
- **Araç onayları**: yalnız Faz 9 uç noktası varsa. Sözleşme ben yazılırken
  yoktu; onay çağrısı `POST /api/workforce/tool-calls/{id}/decision` `{decision,
  note}` varsayımıyla yazıldı ve doğrulanmadı (Faz 9 teslim edildiğinde
  sözleşmeyle hizalanmalı).

### Erişilebilirlik ve mobil

Düğmeler etiketli, onay pencereleri yerel `<dialog>` ile odak yönetimli, çekmece
odak tuzaklı. 390 px genişlikte yatay kaydırma yok (ofis görünümü kendi içinde
kaydırılır); mobil rail 8 öğe.

### Faz 10 kabul ve test sonuçları (yerel)

- [x] `tests/browser-smoke.cjs`: eski tüm adımlar + Kadıköy otonom hedefi (Personel
      bekliyor), kısayol çekmecesi, Elif ve İrem etkinleştirme, hafıza ekleme
      (rıza zorunluluğu), `/api/workforce/office` yanıtı ile 25 masanın durum
      sınıfı eşleşmesi, onay bekleyen hedef + "MOCK UYARISI", onay, zamanlamaların
      kapalı kalması ve elle çalıştırma, toplantı oluşturma/karar, 390 px taşma
      kontrolü, konsol hatası yok (yalnız girişten önceki 401 ve bilerek verilen
      geçersiz modelin 422'si).
- Smoke temiz bir seed veritabanı ister (Elif/İrem pasif); testin başında ikisi
  pasifleştirilir, böylece yeniden çalıştırılabilir. Elle çalıştırma aynı UTC
  dakikasında 409 verdiğinden hızlı yeniden çalıştırmada test bir dakika bekler.
