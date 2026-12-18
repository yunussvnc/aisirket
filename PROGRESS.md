# İlerleme

18 Aralık 2026 APPROVALS-UI-01 **canlı** (`3f6ffee`): Patron paneldeki karışık "İletişim onayı" listesinin anlaşılmadığını söyledi ("ara yüz daha kullanışlı olsun, onaylar bir sayfa olsun, kategorili olsun, neyi onayladığımı anlayayım"). Sol menüye rozetli **Onaylar** sayfası eklendi: tek `GET /api/approvals` ucu (yalnız patron, şirket kapsamlı) 7 kategoriyi ayırır — E-posta, WhatsApp mesajları, Atlas raporları, Teklifler, Sosyal medya, Araç çağrıları, Toplantı kararları; her kategoride bekleyen kartlar ve "gönderim sırasında" bölümü (Atlas'ın onayladığı otomatik e-posta kuyruğu, patronun onayladığı gönderime hazır e-postalar, WhatsApp'ta gönderilmeyi bekleyenler). Her kartta kime/konu/numara/hedef/fiyat/planlanan saat bilgisi, mesaj önizlemesi + "tamamını oku", "Onaylarsan ne olur?" açıklaması (ör. "Dışarıya mesaj gönderilmez, müşteriye bir şey gitmez") ve eyleme özel butonlar (E-postayı onayla, Mesajı onayla, Raporu/Teklifi/Yayını/Aracı/Kararı onayla, Gönder, Düzenle, Gönderdim, Gönderilmemiş işaretle, Reddet, Yayını iptal et, WhatsApp'ta aç). Gönderim/red/karar/yayın iptali gibi geri alınamaz işlemler onay penceresi ister; sonuçlar sayfa içi bildirimle gösterilir. Satış sayfasındaki karışık liste kaldırıldı, yerine kategori özet çipleri + "Onaylar sayfasını aç" bağlantısı geldi; KPI kartı ve menü rozeti aynı uçtan beslenir; `favicon.svg` eklendi (konsoldaki 404 giderildi). Doğrulama: `tests/test_approvals.py` 4/4, tam pytest paketi 899 test + 155 alt test geçti, `ruff check .` ve `mypy backend` temiz, `tests/browser-smoke.cjs` 7 kategori + 390 px mobil taşma yok, CI `50393021385` yeşil, onaylı ARM64 iş akışı `50394941286` (test + arm64 + approve-oracle) başarılı. Canlı kanıt (19 Ara 01:01 TSİ): imaj `aisirket-web:oracle-3f6ffee1dce3378b77e7a545e44ea7d88c5be800`, `/health` ok, `/assets/approvals.js` 200 (26,3 KB), `/assets/approvals.css` 200 (9,3 KB), `/assets/favicon.svg` 200, `/api/approvals` 200 `total=113`: WhatsApp 80 bekleyen, Atlas raporları 31 bekleyen, Teklifler 2 bekleyen, E-posta 0 bekleyen + 40 gönderim sırasında (Atlas onaylı otomatik kuyruk), Sosyal medya/Araç çağrıları/Toplantı kararları 0. Yan düzeltmeler: Stüdyo departmanı sonrası `tests/server-smoke.sh` çalışan sayımı 25→29 ve `ruff.toml` (gömülü `studio_engine/` ve `artifacts/` ruff dışında) eklendi; böylece CI ve aday sürüm doğrulaması yeşile döndü.

10 Aralık 2026 SOCIAL-AUTO-01 yerel kabul (tested; canlı kurulum patron onayı bekliyor): Patron 3. parti ücretli uygulama yerine kendi sistemimizde 0 TL ek abonelikli tam otomatik Instagram içerik üretimini onayladı. `backend/social_auto.py` eklendi (`worker.py` sosyal döngüsüne bağlandı): `SOCIAL_AUTO_SCHEDULE_ENABLED=1` etkinse `social.can_publish` (acil durdurma, `INSTAGRAM_PUBLISH_ENABLED=1`, `social_settings.publishing`) ve 250 MB medya kotasını koruyarak haftada 3 kez (Pazartesi 12:30, Çarşamba 18:30, Cuma 13:00 — Europe/Istanbul) 12 sektör/hizmet şablonundan sıcak editoryal `1080×1350` JPEG kart üretir, mevcut manuel/Reels planlı slotlarla (`±6 saat`) çakışmadan `social_posts` tablosuna onaylı planlı gönderi olarak yazar (ileri tampon: 3 gönderi, tekrarsız rotasyon, yasak terim 0). Ayrıca `backend/social_api.py` `/api/social/content-plan` hedef bütçesi `12.000 → 60.000` token'a yükseltildi. Doğrulama: `pytest tests/test_social_auto.py` 6/6 geçti; `ruff` ve `mypy` (3 dosya) 0 hata; örnek kart (`1080×1350` JPEG, 98 KB) görsel doğrulandı. Canlı Oracle kurulumu (`SOCIAL_AUTO_SCHEDULE_ENABLED=1`) ve push patron onayı bekliyor.

8 Aralık 2026 SOCIAL-REELS-01 yerel üretim (yerel üretim tamam, patron paylaşımı bekliyor): Remotion 4.0.549 (Free License, ≤ 3 kişi) ile izole `reels/` projesi kuruldu (`backend/`, `public-site/`, `client-sites/` dokunulmadı). `reels/scripts/capture.mjs` (Chrome CDP + ffmpeg, `CAPTURE_BASE_URL` destekli) canlı `https://butikai.online` sayfalarından `412×720` (`@2x`, `824×1440`, kesilmesiz) 9 mobil kayıt aldı (kişisel veri ve form gönderimi yok); `reels/scripts/generate_voiceover.py` (`tr-TR-EmelNeural`, `-16 LUFS`) ile 5 Türkçe neural seslendirme üretildi. Ortak bileşenler (`SafeArea`, `Caption` + `textWrap: balance`, `PhoneFrame` 520 px + `objectFit: contain` + üst çerçeve çentiği, `EndCard`, `ReelTemplate`, `trUpper` Türkçe büyük `İ`), 5 kompozisyon (`tanitim`, `klinik-randevu`, `kuafor`, `kafe-restoran`, `pilates`), 5 sesli H.264/AAC MP4 (`1080×1920`, `30 fps`, `aac 48000Hz 2ch`, `20.01–24.00 sn`, `3.39–4.27 MB`), 5 kapak (`1080×1920`), 25 doğrulama karesi (`0/25/50/75/100%`) ve 5 Instagram paylaşım `.txt` dosyası `artifacts/reels/` altında üretildi. Doğrulama: 5/5 `ffprobe` geçti; 25 karede güvenli alan piksel ölçümü `x:[64..936] ≤ 960`, `y:[262..1474] ∈ [250..1500]`, ihlal `0`; ekran metni + `.txt` yasak terim `0`; 22 büyük harf etikette Türkçe `İ` temiz; `npx tsc --noEmit` ve `npm run lint` (`eslint src && tsc`) `0` hata. Otomatik yayın/Meta API/push yok; videoları patron paylaşacak.

8 Aralık 2026 SECTOR-DEMOS-02 canlı: patron "canlıya al" dedi. Site 7612ae2 butikai.online'a kuruldu
(uzak build 25/25, website healthy, restarts=0; 3 yeni sektör sayfası, /ornekler ve sitemap'teki 9 sektör
dışarıdan 200; önceki 81efca6 geri dönüş için duruyor). Ardından manual_digest Oracle'a 7612ae2 olarak
kuruldu: güzellik/kuaför, veteriner ve klinik/doktor mesajları kendi sektör demolarına bağlanır, Pilates
Salonu pilates demosunda kalır. CI 48065944874; health 200, alembic 0025, WhatsApp kapalı, SerpAPI 15,
31 sent_manual korundu. Sıradaki: SOCIAL-REELS-01 (Antigravity + Remotion, 5 Reels; patron telefondan paylaşır).


8 Aralık 2026 SECTOR-DEMOS-02 yerel kabul (yerel kabul geçti, dağıtım bekliyor): 3 yeni kurgu sektör demosu — `sektor-kuafor-guzellik` (İpek & Dal), `sektor-veteriner` (Çayır Pati) ve `sektor-klinik` (Sakin İz) — `sectors.json`, `cine.json`, `build_cine_sites.py` (opsiyonel `emergency_note`, `field_short`, kapsamlı `rail_safe`), `cine.css` ve `scripts/fetch_sector_media.py` ile üretildi; 12 benzersiz Pexels görseli (74 mevcut ID ile 0 çakışma; Faz 2'de `3992875`, `9335961`, `6816836` ile 3 sahne yenilendi; `credits.json` 36 kayıt) indirildi. `/ornekler` galerisi 9 karta (`EXAMPLES_SHOWCASE`), `sitemap.ts` 9 indekslenebilir sektör demosuna güncellendi (ana sayfa `SHOWCASE` 6 kart, 10 salon `noindex` kaldı; `backend/` dokunulmadı). Mevcut 16 sayfanın HTML'i bayt bayt aynı kaldı (`git diff --stat` boş). Doğrulama: `build_client_sites.py` (2×) + `export_examples.py` (19 sayfa, 213 varlık); `node tests/cine-sites-browser.mjs` 19 sayfa × 6 ekran (114 ölçüm), 882 kontrol, ray/hero kesişimi 0 (42–261px boşluk), yasak terim 0, JS hatası 0, dış istek 0; `node public-site/tests/home-cine-browser.mjs` standalone sunucuda 82 kontrol, 0 hata, 0 dış istek; `ruff`, `node --check`, `eslint`, `tsc --noEmit`, `next build` (25/25) ve `git diff --check` temiz. Push ve canlı dağıtım patron onayı bekliyor.

8 Aralık 2026 SERVICE-DEMOS-01 yerel kabul (tested; canlı kurulum patron onayı bekliyor): 8 hizmet vitrin demosu (/hizmetler/<slug>: whatsapp-temsilci, instagram-dm, randevu, crm, sosyal-medya, is-surecleri, ai-ajanlar, cagri-merkezi) 4 paralel Faz 1 ajanı ve Faz 2 birleştirme/Opus rötuşlarıyla tamamlandı. Yalnız 6 kurgu marka, TR/EN metinler, fiyat/indirim/garanti/teşhis yasağı, sitemap.ts eklemesi, mutlak og:image metadata ve 8 hizmette "Demo hazır" / "Live demo" rozeti (Web Sitesi Geliştirme "Aktif" kaldı) uygulandı. Doğrulama: npm --prefix public-site run lint 0 hata/uyarı; npm --prefix public-site run build EXIT 0 (25/25 statik sayfa, 8 /hizmetler/<slug> + Proxy); yasak kelime taraması 0; standalone sunucuda (kopyalar sonrası silindi) /hizmetler/olmayan-sayfa HTTP 404, 8 sayfa x 3 boyut (390x844, 1280x720, 1440x900) 0 konsol hatası / 0 yatay taşma / 0 dış domain isteği, 8/8 E2E etkileşim, 6/6 serbest yazı testi, 8/8 /contact?demo=hizmet-<slug> konu+mesaj, klavye Tab odaklanması, TR/EN /services rozetleri ve 26 ekran görüntüsü (artifacts/service-demos/faz2/) geçti. Carbon GO + Opus GO; canlı dağıtım YAPILMADI.

8 Aralık 2026 SALES-WA-LINKS-01: patron Dr Clinic mesajının genel örnekler sayfasına
gittiğini gördü ("bak burda örneklere atıyor direkt diş sayfasına atmıyor"), sonra "web
sayfası yoksa onu da verelim" ve "evet sisteme de taşı SİSTEM BÖYLE SUNSUN DİREKT" dedi.
manual_digest: yeni klinik pitch'i (klinik, doktor, hekim, muayene, sağlık...; diş,
veteriner ve estetikten sonra) randevu demosuna bağlı. Google kaydında site yoksa
(website_missing) mesaj örnek siteye ek olarak sektöre uygun hizmet demosunu verir:
randevu (diş, klinik, veteriner, güzellik/kuaför, pilates), whatsapp-temsilci (kafe,
restoran, otel, diğer), ai-ajanlar (mimarlık). Site varsa tek bağlantı kalır.
tests/test_pipeline.py 95 geçti; Ruff/mypy temiz. d4adce0 ile selamlamada uzun Google adı
kısaltılır (short_name: " | " ve " - " sonrası ile sondaki parantez atılır). CI 48031754133 test,
arm64 ve approve-oracle geçti; Oracle d4adce0 8 Aralık'ta kuruldu: health 200, alembic 0025,
WHATSAPP_ENABLED=0, SERPAPI_DAILY_LIMIT=15 değişmedi, worker short_name doğru, 18 sent_manual
kaydı yeni sürüm veritabanında. Patron 8 Aralık'ta 18 mesajı (16 diş, Dr Clinic, ALETA) elle gönderdi.
Aynı gün patron numara/işletme uyuşmazlığı fark etti: 28 gönderimden 25'i Google numarası,
3'ü (Dent Estetica, Klinik Bi, TokayDent) Google'da sabit hat olduğu için işletme sitesinden alınan
cep numarasıydı ve elle hazırlanan link sayfası kaynağı göstermiyordu. 7471b3f: pakette siteden gelen
numara Google numarasıyla yan yana, KONTROL ET uyarısıyla yazılır; test 157 geçti, CI 48035968425,
Oracle'da health 200, alembic 0025, WhatsApp kapalı, SerpAPI 15, 31 sent_manual korundu.

8 Aralık 2026 SERVICE-DEMOS-01 Opus Faz 2 kontrolü: 253f36f incelendi. Serbest yazı denemesiyle "yarın 4 kişilik masa" etkinlik devrine düşüyordu; "kişilik" rezervasyon kuralına taşındı, "yer var mı" eklendi (4 kişilik masa, 2 kişilik yer, doğum günü 20 kişi, vegan doğru kurala gidiyor). /services durum açıklamasına "Demo hazır" eklendi (kullanılmayan Geliştirme/Yakında çıkarıldı); WhatsApp demosundaki "WhatsApp hattı aktif" yanıltıcı metni "Asistan devrede (simülasyon)" oldu. Lint 0, build 25/25. Patron "evet canlıya al" dedi: 81efca6 8 Aralık 02:08'de butikai.online'a kuruldu (paket SHA256 doğrulandı, uzak build 25/25, website healthy, restarts=0; önceki sürüm e084eaf geri dönüş için duruyor). Dışarıdan: 8 /hizmetler sayfası 200, /hizmetler/olmayan-sayfa 404, sitemap'te 8 hizmet, /services'ta Demo hazır rozetleri, WhatsApp demosunda simülasyon notları.

8 Aralık 2026 SERVICE-DEMOS-01 Faz 0 (kısmi; vitrin demoları sürüyor): patron "vitrin
demosu, yeni rozet, 4 ajan olsun" dedi. Ortak iskelet: /hizmetler/[slug] (8 statik
sayfa, generateStaticParams; bilinmeyen slug proxy.ts ile gerçek HTTP 404),
src/content/demos/types.ts (chat/steps/board kalıpları, TR/EN metin aynı dosyada) ve 8
yer tutucu senaryo; src/components/demo/ (DemoShell, PhoneFrame, ChatThread,
ScenarioPicker, LeadCard, StepTimeline, StageBoard; aria-live, klavye, reduced-motion);
ContactForm ?demo=hizmet-<slug> (sektor-* korunur); ServiceGrid kartları demo sayfasına
bağlı; ServiceStatus "demo" (Demo hazır / Live demo), henüz hiçbir karta uygulanmadı.
Ajan uygulaması + Carbon denetimi; Opus kontrolü: lint 0, build başarılı (8 /hizmetler
sayfası ○, Proxy). Faz 1 (4 paralel ajan) sırada; canlıya alma yok.

8 Aralık 2026 SITE-POLISH-01 yerel kabul: patron Neon'un 5 aşamalı site planını onayladı
("evet kontrol et ve canlıya al"). /ornekler kartları opaklık sarmalayıcısı olmadan açılır
(Reveal güvenli görünürlük); 6 sektör demosu kurgu markalı (Tane Kahve, Lodos Mutfak, Kıyı
Evleri, Denge Stüdyo, Kuzey Diş, Çizgi & Taş) ve /contact?demo=sektor-<slug> bağlantılı, form
konuyu ve mesaj taslağını doldurur; 10 gerçek salon demosu noindex,nofollow,noarchive (meta +
X-Robots-Tag) ve /ornekler bağlantısız; sektörler indekslenebilir, og:image mutlak. Mobil
.dock çakışması, hero kırpılması, iç sayfalardaki AmbientBackground/.text-gradient kalıntıları
temizlendi; 8 salon görseli Pexels'ten yenilendi (credits.json 50 kayıt). Kontrol: lint 0,
build başarılı; standalone sunucuda 390x844 ve 1440x900 headless Chrome'da 6 sayfa konsol
hatasız, yatay taşma yok, /ornekler kartları görünür, ?demo formu doldurur. Canlı iletişim
formunda Gmail SMTP ayarları tanımlı; patron 8 Aralık'ta canlı formu test etti, "formu test ettim mail geldi" dedi: uçtan uca teslim doğrulandı.
Canlı: e084eaf 8 Aralık 01:15'te butikai.online'a kuruldu (git archive paketi SHA256 doğrulandı, uzak build, website healthy, restarts=0; önceki sürüm db16278 geri dönüş için duruyor). Dışarıdan: /, /ornekler, /ornekler/sektor-kafe, /ornekler/sibel-la, /contact?demo=sektor-kafe, /services, /sitemap.xml 200; salon X-Robots-Tag noindex, sektör demosunda yok; /ornekler Tane Kahve gösteriyor.

7 Aralık 2026 SALES-GEO-01 yerel kabul: patron "kesif neden sadece kadıköy de istanbulun
diger ilçeleri yok ankara izmir bursa da olsun" dedi. Canlı inceleme: kayıtlar yalnız
Kadıköy değildi (Esenyurt 35, Sarıyer 33, Kadıköy 15 eski aktarım, Pendik 2); sorun
keşfin az aramasıydı (SALES-BOOST-01 ile günde 4 dilim). Değişiklik:
sales_rules.LOCATIONS 25 (il, ilçe): İstanbul 13 ilçe + Ankara (Çankaya, Keçiören,
Yenimahalle, Etimesgut), İzmir (Konak, Karşıyaka, Bornova, Buca), Bursa (Nilüfer,
Osmangazi, Yıldırım, Mudanya). İstanbul ve diğer iller dönüşümlü; her gün 2 İstanbul +
2 diğer il dilimi; 9 segmentle 225 birleşim. Arama "{segment} {ilçe}, {il}, Türkiye",
kayıtta city=il. Kota değişmedi (günde en çok 8 arama). tests/test_pipeline.py 87 geçti;
Ruff/mypy temiz; tam takım 802 + 155 alt test geçti. Patron "evet kur canlıya al" dedi: CI 47925288574 (68a1efe; test, arm64, approve-oracle) başarılı, paket SHA256SUMS ile doğrulandı ve 8 Aralık 00:52'de Oracle'a kuruldu. DB aisirket_r_68a1efe775f8_1796680328, alembic 0025, /health 200, worker LOCATIONS=25; WhatsApp kapalı, SERPAPI_DAILY_LIMIT=15 değişmedi. İlk çok şehirli keşif 8 Aralık 09:00 (Güzellik salonu/Keçiören, Restoran/Ataşehir, Pilates/Karşıyaka, Kuaför/Maltepe).

7 Aralık 2026 SALES-BOOST-01 canlı: patron "Canlıya alma. GitHub'da onaylı paket işi
başlatılacak; tam test takımı orada çalışacak. Testler geçerse Oracle sunucusuna kurulum
yapılacak. Bu sürüm WhatsApp kodunu da içeriyor ama o özellik kapalı kalacak." dedi.
CI run 47787336380 (b0889ff; test, arm64, approve-oracle) başarılı; onaylı paket
SHA256SUMS ile doğrulandı ve oracle-windows.ps1 -Mode Upgrade ile kuruldu (12:25).
Yeni veritabanı aisirket_r_b0889ff49322_1796635529, alembic 0025, whatsapp_messages
boş; web/worker/proxy sağlıklı, /health 200. Env: WHATSAPP_ENABLED=0,
WHATSAPP_SEND_ENABLED=0, SALES_AUTO_SEND_ENABLED=0, SERPAPI_DAILY_LIMIT=15 (değişmedi;
kod günde en çok 8 arama yapar). Worker yeni kodu çalıştırıyor (RESEARCH_SLICES=4).
Bugünkü keşif sabah eski kodla çalıştı (Diş kliniği/Esenyurt, 35 kayıt); ilk 4 dilimli
keşif 8 Aralık 09:00 İstanbul. Önceki imaj ve veritabanı geri dönüş için saklandı.
WhatsApp Cloud API canlı kullanımı işletme doğrulaması (vergi levhası) bekliyor.

7 Aralık 2026 SALES-BOOST-01 yerel kabul: patron "mesajları daha düzenli yazsın,
karşı tarafı ikna edecek şekilde, örneklerimiz de hazır; yeni yerler bulmuyor, sistem
7/24 aktif çalışmıyor" dedi. Canlı inceleme: keşif günde tek segment+ilçe, en çok 2
SerpAPI araması yapıyordu (3 Ara 0, 4 Ara 2 işletme); SerpAPI hesabı Free Plan, ayda
250 arama. Değişiklik: segmentler sektör demolarına göre (Kafe, Diş kliniği, Güzellik
salonu, Restoran, Pilates stüdyosu, Kuaför, Butik otel, Veteriner kliniği, Mimarlık
ofisi; 13 ilçeyle 117 birleşim); keşif günde 4 ayrı dilim (sales_rules.daily_slices),
her sayfa günlük kotadan düşer, kota bitince durur. Keşif ve zenginleştirme hafta sonu
da çalışır; taslak, gönderim, rapor ve WhatsApp paketi yalnız hafta içi. WhatsApp
mesajları sektöre özel (manual_digest.PITCHES), ilgili butikai.online/ornekler demo
bağlantısını verir, açılışı yalnız gerçek Google verisinden kurar (puan >= 4,5 ve
>= 20 yorum; SerpAPI kaydında site alanı boşsa "site görünmüyor"), kişiye özel ön
izleme teklif eder; pakette Google Haritalar bağlantısı var. Çalışma anında yapay
zekâ çağrısı/ücreti yok. Sunucuda SERPAPI_DAILY_LIMIT=8 önerilir (aylık 250 sınırı).
tests/test_pipeline.py 86 test geçti; Ruff/mypy temiz. Canlı kurulum CI sonrası.

6 Aralık 2026 SITE-EXAMPLES-01 yerel kabul: patron "bu sayfayı da web sitemize
bağlayalım ... kapak resimleri ve içerik resimlerin çoğu aynı ... her site
bağımsız olacak ... en son canlıya al" dedi; salonlar için "Gizli bağlantı"
seçeneğini onayladı. 10 salona 50 yeni Pexels fotoğrafı seçildi (salon başına 5,
hiçbiri iki salonda yok): scripts/fetch_salon_media.py, client-sites/salon-media.json,
assets/salons/. Koleksiyon kapakları artık her salonun kendi açılış karesi.
scripts/export_examples.py önizlemeleri public-site/public/ornekler altına
mutlak yollarla kopyalar. Sitede /ornekler sayfası yalnız 6 kurgu sektör demosunu
listeler; menüde "Örnekler", vitrinde seçili sektörün demo bağlantısı var. Salon
sayfaları /ornekler/<slug> adresinde listelenmeden ve X-Robots-Tag noindex ile
durur. Chrome: cine-sites-browser 639 kontrol, home-cine-browser 76 kontrol;
JS hatası 0, dış istek 0; lint/tsc/build/ruff temiz.
Canlı dağıtım (patron onaylı): db16278 sürümü Oracle'da
/opt/butikai-public-site/releases/db16278... altına kuruldu, önceki e75de30
(release.env.before-db16278... yedeğiyle) geri dönüş için duruyor. Kaynak
git archive ile scp edildi, sha256 doğrulandı; docker build, website sağlıklı,
edge yeniden başladı. butikai.online: /, /ornekler, 6 sektör demosu, salon
sayfaları 200; salonlarda X-Robots-Tag noindex, galeride yok; bilinmeyen slug
404; sitemap /ornekler içeriyor; HTTP->HTTPS 308; Let's Encrypt sertifikası
4 Mart 2027'ye kadar. Canlı adrese karşı home-cine-browser: 76 kontrol, hata 0,
dış istek 0. Not: bu makineden Oracle'a TCP bağlantısı ara ara (~1/6) zaman
aşımına düşüyor; sayfa değil ağ yolu kaynaklı, tekrar denemede düzeliyor.

6 Aralık 2026 SITE-CINE-01 yerel kabul: patron "butika en özeli olsun en
güzeli olsun" dedi. butikai.online (public-site/) ana sayfası tek sabit sahneye
taşındı: src/components/CineStage.tsx (9 geçiş maskesi, odak çekme, okuma
çizgisi), src/config/scenes.ts, altı bölüm (başlangıç, vitrin, hizmetler, AI
Şirket OS, süreç, iletişim). Vitrinde altı kurgu sektör kendi geçişiyle sahneye
girer; tıklanınca zamanlı geçiş, otomatik akış durdurulabilir. Sıcak ev paleti,
Bricolage Grotesque + Cormorant + Figtree yerel fontları; iç sayfalar aynı
paletle uyumlandı. Stok fotoğraflar Pexels, sayfada isimle anıldı. Chrome:
public-site/tests/home-cine-browser.mjs 62 kontrol (5 ekran, sahne akışı, vitrin,
EN, reduced-motion, 8 Tab, 5 iç sayfa×2 ekran); JS hatası 0, dış istek 0.
ESLint, tsc ve next build temiz. Canlı dağıtım YAPILMADI; patron onayı bekliyor.

6 Aralık 2026 CLIENT-CINE-01 yerel kabul: patron Pear mantığıyla yapılan
Sibel’la örneğini onayladı ("Tamam hoşuma gitti uyarla"). 16 sayfa (10 salon +
6 sektör) ortak sinematik motora taşındı: assets/cine.css + cine.js, site başına
ayar client-sites/cine.json, şablon scripts/build_cine_sites.py. Her sitenin kendi
geçişi (silk, rise, pour, sweep, iris, blinds, tiles, veil), paleti ve açılış
sahnesi var. Chrome: tests/cine-sites-browser.mjs 639 kontrol, 80 ekran ölçümü,
16 sahne akışı, 16 form, 16 reduced-motion, 10 Tab; JS hatası 0, dış istek 0.
Eski iki tarayıcı testi kaldırıldı. Yayın/Vercel/müşteriye gönderim 0.
butikai.online henüz güncellenmedi. Kanıt: client-sites/CINE-ACCEPTANCE.md.

6 Aralık 2026 CLIENT-SECTORS-01 yerel kabul: patronun "dişçiler, kafeler,
restoranlar için yap hazırda kalsın" isteğiyle altı kurgu sektör demosu (diş
kliniği, kafe, restoran, butik otel, pilates, mimarlık) client-sites/public/sektor-*
altında; koleksiyon 16 tasarıma çıktı. Chrome: 285 kontrol, 36 ekran ölçümü,
6 form, 6 hareket, 6 reduced-motion; JS hatası 0, dış istek 0. Otel formunda
düzeltilen tarih aralığından sonra formun kilitli kalması hatası giderildi.
Ruff/node --check/git diff --check temiz. Yayın/Vercel/müşteriye gönderim 0.
Kanıt: client-sites/SECTOR-ACCEPTANCE.md, tasarım: client-sites/design/SECTOR-BRIEF.md.

6 Aralık 2026 CLIENT-SITES-01 yerel kabul kısmi: kullanıcı Atlas taslak10–19
listesini paylaştı; client-sites/public altında10 ayrı salon önizlemesi ve
aramalı koleksiyon hazır. Dört beceri kullanıldı; ücretsiz Pexels temsili klip,
Scrollcraft pin ilerlemesi + native ranged MP4 ve gerçek video zamanına bağlı
metin; ayrı640px mobilklip/reducedmotion. Chrome50ekran/10masaüstü+3mobil
timeline/10form/10reduced dahil426 kontrol geçti; son klavye59ek kontrol/10Tab
geçti. JS+ağhata0/dışistek0/SMTP0. HTTP206/1000bayt, Ruff/Python/JS/diff temiz.
Taste üçüncü tur GATE:OPEN42; kontrast/çakışma/focus bulgusu kalmadı;42açık
görünüm bulgusu ve16uyarı ACCEPTANCE.md içinde, waiver0. Localhost8766 açık;
Vercelpaketi hazır fakat dağıtım0/müşteriyegönderim0. YerelSerenahafızası
kaydedildi; Atlasşirkethafızası SSHanahtarıyok nedeniyle aktarımkuyruğunda.
Fizikseltelefon testi ve işletmeonayı yok. Kanıt: client-sites/ACCEPTANCE.md.


5 Aralık 2026 CLIENT-SITES-01 hazırlık kısmi: dört tasarım becerisi artık mevcut.
Taste Skill 952435f sürümünden 1631 dosyanın Git blob hash'i doğrulanarak kuruldu.
Patron dört beceri tamamlanmadan tasarım istemedi; video varsayımı kaldırıldı.
website-medya/MUSTERI_SITE_BRIEF.md ve yerel Serena hafızası hazır. Adaylara
salt okunur erişim kayıtlı SSH anahtarı yok diye bağlantıdan önce durdu;
Gmail doğrulanmadı. İşletme listesi bekleniyor. Müşteri sayfası, tarayıcı testi,
localhost, Atlas şirket hafızasına yazma, Vercel yayını ve dış iletişim yok.
Kabul: dört SKILL.md mevcut, Taste 1631 hash eşleşti, git diff --check geçti.

5 Aralık 2026 DESIGN-REF-01: Patronun kalıcı ana tasarım referansı https://pear.no/
olarak AGENTS.md ve website-medya/README.md içine kaydedildi. Kabul: iki dosyada
bağlantı mevcut; git diff --check geçti. Bu faz yalnızca tercih kaydıdır;
uygulama veya canlı dağıtım yapılmadı.

4 Aralık 2026 WEB-MEDIA-01: website-medya/gelenler klasörü ve beş Gemini promptu
hazırlandı. Kabul: dosya adları, kullanım yerleri, referans sırası ve mobil/hareket
azaltma hedefleri belgelendi. Kontrol: beş prompt ve gelenler klasörü mevcut;
git diff --check geçti. Hazırlık tamam; medya üretimi ve site entegrasyonu henüz
yok. Canlı dağıtım, ücret veya model çağrısı yapılmadı.

- 4 Aralık2026: butikai.online Oracle'da HTTPS ile açıldı. e75de30 ARM64build,
  website+edge restart0; apexA/wwwCNAME ve registrarNS tamamlandı. Let'sEncrypt
  doğrulandı; gerçek dıştarayıcı8sayfa/12responsive/8özelpath404/www301/HTTP308/
  JSerror0/sitemapOG geçti. WebCI47374619988success; genelCI47374619850 test
  sürüyor/ARM64success. SMTPmesaj0; tek mailtesti ayrıonaybekliyor. Özelpanel
  veIGFunnelkorundu. Ayrıntı PUBLIC_SITE_PLAN.md.

- PUBLIC-SITE-01: patron3USDilk-yıl ödemeüst sınırını onayladı, kendi alacağını
  belirtti. Vercel.quote1.49USD/1yıl/yenilemekapalı; vergi ödemeanında, kayıt
  adresi/ödeme gerekli. Ücret çekilmedi; kullanıcı güvenli ödeme ekranında3USD
  toplamını doğrulayarak alacak. Genel CI47294355667 test+ARM64 artık success;
  websiteCI47294355755 success. DNS/HTTPS ve ayrıSMTPonayı bekliyor.

- PUBLIC-SITE-01 son: b1b3f52 LinuxwebCI47294355755 success; OracleARM64build,
  loopback8092healthy/restart0/home-contact200 ve Caddyvalidasyon geçti.
  Özelpanel/Funnel korundu. Alanadıödemesi ve tekGmailtesti onaybekliyor;
  SMTPtesti auto-review açıktekilonay yok diye yürütülmeden reddedildi,SMTP0.
  Henüz genelDNS/HTTPS yok; mevcutVerceldeğişmedi. Ayrıntı PUBLIC_SITE_PLAN.md.

- 4 Aralık 2026 PUBLIC-SITE-01 kısmi: yayımdaki Next.js kaynakları Vercel'den
  kurtarıldı; GitHub bağlantısı yoktu. public-site/ içinde gerçek iletişim,
  canonical/SEO, Gmail SMTP, doğru pilot metinleri, standalone Docker/Caddy ve
  CI hazır. Lint/build/audit0 ve yerel8sayfa/12responsive/DMdemo/form/API kabulü
  geçti; gerçekSMTP0. Oracle ağ ön kontrolü geçti; runtime/alan adı/DNS/HTTPS
  bekliyor. En ucuz doğrulanmış .online1.49USD/yeni27USD;3USD toplam ödeme onayı
  bekleniyor, satın alma0. Ayrıntı PUBLIC_SITE_PLAN.md.

- 4 Aralık2026 01:49 İstanbul: MANUAL-WHATSAPP-01 canlı kabul geçti. Patron
  f47311a kurulumunu/ilk e-postayı/günlük açılışı açıkça onayladı. CI47217888588
  tümü success:785test+155altkontrol/600,19sn, Ruff/mypy50, Chromium iki mimari,
  ARM64 rollout/rollback; imzalı artifact15780727458/114091499bayt checksum ve
  GitHub provenance doğrulanıp Oracle'a kuruldu. Web/workerf47311a restart0,
  DB0024/aisirket_r_f47311a849d5_1796338077; eski DB/imaj ve root600 yedek
  /var/backups/aisirket/manual-digest-before-20261203T223109Z korundu.
  Worker MANUAL_WHATSAPP_DIGEST_ENABLED=1/COMPANY_ID=1. İlk paket4Aralık,
  taslak10–19/ençok10, SMTP accepted/emailedtrue; gelen kutusunda teslim teyidi
  yok. Tekrar çağrıNone/ikinci SMTP0. Müşteri iletişimi0:9e-postaapproved,
  10WhatsAppawaiting_approval/consentfalse. Satış auto_sendfalse, IG DM/yayın
  ayarları korundu, sağlayıcı dosyası hash'i aynı. HTTPShealth200, genel webhook
  challenge/imza/özel yol izolasyonu geçti. Bugünün ilk paketi günlük hakkı
  kullandı; sıradaki zamanlanmış paket7AralıkPazartesi18:00İstanbul.

- 4 Aralık 2026: MANUAL-WHATSAPP-01 kısmi: patron müşteri adaylarını ve kopyalanabilir
  WhatsApp mesajlarını kendisine e-posta istedi; müşteri gönderimini kendi yapacak.
  backend/manual_digest.py + worker akışı: iş günleri18:00, tek şirket açık env,
  en çok10 yeni aday, kaynak/mobil/metin/wa.me; ret/mock/önceden iletişim ve aynı
  telefon hariç. Kalıcı SMTP öncesi rezervasyon, belirsiz sonuçta otomatik tekrar yok.
  Yeni9 dahil satış hattı75 test geçti (109,00sn); Ruff/mypy50 temiz.
  Gerçek SMTP/Meta/model çağrısı testte0. Oracle salt okunur:48işletme/20mobil,
  SMTP hazır, son rapor emailed=true, satış auto_send=false; sosyal DM/yayın açık,
  bekleyen içerik0, otomatik görsel/video üretimi yok. Yeni paket henüz dağıtılmadı
  veya gönderilmedi; canlı dağıtım/açılış ve ilk e-posta kabulü bekliyor.
  Kabul ve kapsam MANUAL_WHATSAPP_DIGEST.md. Mevcut Instagram sırları korunur.

- 3 Aralık 2026: SOCIAL-MEDIA-01 kod/test/dağıtım ve ilk gerçek yayın kabulü
  geçti; gerçek otomatik AI DM kabulü açık. 447de34, 47142896015 koşusunda
  776 test +155 alt kontrol (437,41 sn), Ruff/mypy49, standart/ARM64 panel,
  demo/Instagram/sosyal Chromium ve gerçek Nginx medya izolasyonu ile geçti.
  İmzalı artifact15745369431 (114090846 bayt) doğrulanıp Oracle'a kuruldu.
  DB0024, web/worker447de34 restart0; yedek social-before-20261203T160009Z,
  önceki DB/imaj korundu. Yeni DB aisirket_r_447de3428233_1796313717.
  AI DM ve onaylı yayın açıldı; günlük25, enabled_at16:03:13.911937 UTC ile
  eski mesajlar hariç. Mevcut Atlas100000/şirket200000 token limitleri ve
  sağlayıcı dosyası hash'i korundu; satış e-postası auto_send0,9approved/0sent.
  Kullanıcının somut görsel/metin onayıyla ilk post yayımlandı: media
  18198426868395583, https://www.instagram.com/p/DgfhA2Ylu8e/ . Meta okumasında
  açıklama birebir eşleşti. Panel HTML ve social.js özel HTTPS200; genel
  challenge/imza ve özel yol izolasyonu yeniden geçti.
  Gerçek yeni AI DM testi kullanıcıdan istendi. Ek dahili model testi için
  otomatik onay incelemesi olası kota/maliyet ve açık onay eksikliğiyle reddetti;
  bu yardımcı test hiç çalışmadı. NIM'e tek500 çıktı/3000rezervasyon sınırında
  test için ayrıca kullanıcı cevabı bekleniyor; başka yoldan tekrar denenmedi.

- 3 Aralık 2026: SOCIAL-MEDIA-01 geliştirme kabulü kısmi. Patron gerçek test
  yanıtını gördü; sosyal medya paylaşma/düzenleme/içerik yönetimini açmamızı ve
  yeni DM'lere AI yanıtını istedi. Marka/konu: butikai.app; web sitesi, WhatsApp
  randevu otomasyonu, AI işletme desteği. Ayrı stüdyo, özel medya yükleme,
  JPEG/MP4, taslak/edit/zamanlama/onay/iptal, Instagram listeleme ve Atlas
  içerik planı eklendi. Yayında açıklama edit'i Meta API'de yok; panel bunu
  Instagram'a yönlendirir. Kalıcı create/publish ve AI sending rezervasyonu,
  gerçek-provider/şirket/Atlas bütçesi, handoff/mock engeli ve eski DM'leri
  yeniden işlememe eklendi. Sosyal10 test ve Chromium3 genişlik geçti;
  Nginx süreli GET/HEAD medya + özel yol/POST engeli geçti, Ruff/mypy49 geçti.
  Son genişletilmiş paket37/37 (50,92 sn) geçti; tam CI/ARM64/canlı kabul henüz yok.
  Gerçek Meta yayın kotası GET'i başarılı: 0/100 (24 saat). Önceki üretim
  0018775 ve genel gönderim kapalı; bu yeni sürüm henüz dağıtılmadı.

- 3 Aralık 2026: patron aynı test hesabına somut metinle tek yanıtı onayladı.
  Instagram id=2 için kilit/24 saat/acil durdurma ve kalıcı sending rezervasyonu
  üzerinden yalnız bir Graph API POST yapıldı; Meta message_id döndürdü ve kayıt
  sent oldu. Onaylı metin: "Merhaba! Test mesajın ulaştı; Instagram bağlantımız
  çalışıyor." Sonraki salt okunur DB sorgusu sent durumunu doğruladı. Genel
  Instagram send_enabled=false ve satış gönderimi kapalı kaldı; otomatik tekrar
  yok. Kullanıcının Instagram uygulamasında görme/teslim teyidi henüz alınmadı;
  otomatik AI yanıtı veya genel müşteri gönderimi açılmadı.

- 3 Aralık 2026 18:05 İstanbul: gerçek Instagram gelen DM kabulü geçti.
  Kullanıcı "merhaba test" gönderdi; aynı metin id=2 olarak 15:05:42.493 UTC
  gönderim / 15:05:45.941829 UTC kalıcı kayıt ile doğrulandı (yaklaşık 3,45 sn).
  Toplam iki Instagram kaydı var; yalnız kullanıcının bildirdiği test metni
  sorgulandı, diğer içerikler gösterilmedi. reply_status=none, gönderimler hâlâ
  kapalı. Meta callback aktif/messages v27.0 ve hesap aboneliği açık. Gerçek
  yanıt gönderimi ve Atlas/AI taslak kabulü henüz yapılmadı.

- 3 Aralık 2026: INSTAGRAM-LIVE-01 sunucu kabulü tamam, Meta/gerçek DM kabulü açık.
  Patron, otomatik onay reddi sonrasında 0018775 Oracle dağıtımı + yedek + sır
  kurulumu + yalnız webhook Funnel açılışını açıkça onayladı. 47128735606 koşusu
  764 test + 155 alt kontrol (581,28 sn), Ruff/mypy 46, standart/ARM64 panel,
  demo/Instagram Chromium ve Nginx allowlist ile geçti; onaylı/imzalı artifact
  15734368440 (106518020 bayt) doğrulanıp resmi rollout ile kuruldu.
  Web/worker 0018775, restart 0; migration 0023, yeni DB
  aisirket_r_00187754e3b5_1796309607. Önceki DB/imaj saklandı; root:root:600
  yedek /var/backups/aisirket/instagram-before-20261203T145205Z/postgres.dump.
  443 panel tailnet-only; 8443 Funnel yalnız /webhooks/instagram için açık.
  Genel DNS IPv4'e zorlanmış gerçek TLS kontrolü: challenge 200, yanlış token/
  imza 403, imzalı boş olay 200, altı özel yol 404. Oracle'dan gerçek Meta hesabı
  ve yerelden App Secret doğrulandı. Instagram/satış gönderimleri kapalı;
  9 approved taslak, sent 0; Instagram mesaj sayısı 0. EVREN hash'i korundu.
  Kullanıcı Meta'da 3. Configure webhooks adımında; Callback URL/verify token,
  messages alanı ve hesap aboneliği henüz tamamlanmadı. Gerçek Meta DM/yanıt ve
  AI taslak sonucu kabulü yok. Geçici sır aktarım dosyaları temizlenir/temizlendi.

- 3 Aralık 2026: Kullanıcının yeni ekranı Birleşik Giriş (Unified Login) gösterdi.
  Adaptör sabit hostları ayıracak şekilde güncellendi: unified varsayılanı
  graph.facebook.com, eski instagram modu graph.instagram.com. Gerçek salt okunur
  `/me/assigned_instagram_accounts` çağrısı butikai.app / 17841441636441056 hesabını
  doğruladı; token ekrana/Git'e yazılmadı. 25 hedefli test 15,68 sn'de geçti;
  Ruff/mypy geçti. İlk checkpoint edfe44d'nin ARM64 CI işi geçti, tam standart iş
  sürüyor. Kullanıcı App Secret yerine maskeli alanı kopyalamış olabilir; tam
  değer için Show düğmesi tarif edildi. Webhook/dağıtım hâlâ yapılmadı.

- 3 Aralık 2026: INSTAGRAM-LIVE-01 kod hazırlığı kısmi kabul. Kullanıcı
  butikai.app hesabını ve Meta token üretimini tamamladığını bildirdi; alan adı yok.
  İmzalı/sınırlı webhook, kalıcı/tekil PostgreSQL gelen kutusu (0023), şirket
  izolasyonu, patron yanıtı için 24 saat/1000 bayt ve kalıcı gönderim rezervasyonu,
  araçsız/sınırlı Atlas taslak görevi ve panel eklendi. Otomatik DM/yayın kapalı.
  Yerel Instagram+WhatsApp 19 test geçti (12,38 sn); Chromium üç genişlik,
  XSS/onay/iptal/Atlas/çıkış geçti (API sahte). Gerçek izole Nginx GET/POST,
  sekiz özel yol 404, verify-token günlük kontrolü geçti. Ruff/mypy 46 dosya geçti.
  Tam Python paketi çalışıyor; tam/ARM64 CI henüz sonuçlanmadı. Oracle salt okunur
  kontrol: d522d38, panel tailnet-only, şirket id=1, üç Instagram sırrı yok.
  Git dışı korumalı .venv/instagram-pilot.env dosyasında token/App Secret kullanıcı
  girdisi bekleniyor. INSTAGRAM_SETUP.md gerçek kabul ve Funnel adayını açıklar.
  Üretim/Meta aboneliği/Funnel/gerçek DM değişmedi; çalışan bağlantı iddiası yok.

- 3 Aralık 2026: META-PUBLIC-01 araştırma/hazırlık kabulü tamamlandı; canlı
  uygulama kısmi/açık. Resmî WhatsApp Cloud API/Coexistence, Instagram Login,
  mesaj pencereleri, kendi hesap/üçüncü taraf App Review ayrımı ve 1 Ekim 2026
  tarihli fiyat kuralları doğrulandı. Genel pazarlama sayfasındaki ücretsiz
  servis anlatımı yerine güncel geliştirici fiyat belgesi esas alındı.
  Mevcut Nginx/Compose ve kapalı WhatsApp adaptörü incelendi; genel webhook,
  Instagram OAuth/adapter, kalıcı olay kuyruğu ve randevu eksikleri kaydedildi.
  Öneri: önce kendi hesap pilotu, genel site/demo/callback ve korumalı panel.
  META_PUBLIC_LAUNCH_PLAN.md somut aşama ve kabulleri içerir. Alan adı,
  Instagram hesabı, numara yolu/kapsam soruldu; cevap bekliyor. DNS, hesap,
  ödeme, üretim veya müşteri gönderimi değişmedi; yeni test koşusu iddiası yok.

- 3 Aralık 2026 (Codex): DEMO-QUALITY-02 kod/test/main kabulü geçti. PR #25
  dddfaa70a041802279bf6147f1165e3c54ab1137 ile main'e birleşti; uygulama
  ağacı testli c07361c ile aynı. 46961681462 koşusunda 743 test + 155 alt
  kontrol, Ruff, mypy (44 dosya), iki mimaride ana panel ve demo Chromium
  kabulü geçti. Standart iş 13m45s; ARM64 3m27s. Yerel panelde uzman standardı,
  sekiz şablon, doğru kategori ve web taslağı/rapor/ZIP akışı kontrol edildi
  (son akışta API cevapları sahte); bağımsız API regresyonları da geçti.
  Offline ZIP'te talep ve yenilemede örnek verinin silinmesi doğrulandı.
  Yeni demo/uzman rolü sürümü üretime dağıtılmadı; açık canlı onay bekliyor.
  Üretimdeki satış hattı d522d38, otomatik gönderim kapalı. 9 onaylı taslak
  bekliyor, gönderim 0; dört aşama done ve akşam raporu teslimi true görüldü.

- 2 Aralık 2026 (Codex): DEMO-QUALITY-02 kod adayı hazır. Sekiz sektör demosu
  (restoran, berber, güzellik, diş, veteriner, toptancı, klinik, genel) ve sekiz
  olgu tabanlı yenileme görünümü eklendi. Form/WhatsApp örnek akışı aynı saat
  listesini kullanır; değişiklik/iptal ve geç onay çakışması denetlenir. Panel
  kategoriye göre şablon seçer; web taslağı/rapor/ZIP üretimine erişim eklendi.
  Yazılım uzmanı/UX/QA kalite sözleşmesi eski profillere de çağrı sırasında
  uygulanır ve profilde görünür; patron prompt/bütçe ayarları ezilmez.
  Yerel 65 PostgreSQL regresyonu ve 16 sayfa × 3 genişlik Chromium kontrolü
  geçti. Meta adaptörü yalnız kapalı hazırlıktır; API hesabı ve gerçek takvim/
  webhook kuyruğu olmadığı için gerçek WhatsApp otomasyonu tamamlanmış sayılmaz.
  Tam CI/main ve yeni demo sürümünün canlı dağıtımı henüz yapılmadı.

- 2 Aralık 2026 22:55 İstanbul (Codex): SALES-PIPELINE-01 gönderim kapalı canlı
  kabulü geçti. Patronun açık onayıyla d522d38, onaylı/imzalı 46857049721 paketi
  üzerinden Oracle'a uygulandı. Web/worker aynı SHA, restart 0, migration 0022,
  iki TLS sağlık yolu ok. Hat running; SALES_AUTO_SEND_ENABLED=0 ve DB auto_send
  false; gerçek gönderici auto_send_off, gönderim 0. Keşif done, zenginleştirme
  running. Eski DB ve imaj korundu; yedek sales-before-20261202T100315Z.
  Yeni istek: demo tasarımları ve uzman yazılımcı rolü; WhatsApp talep/randevu
  öncelikli. Patronun WhatsApp API hesabı yok; gerçek bağlantı kapalı hazırlanır.

- 2 Aralık 2026 (Codex): SALES-PIPELINE-01 kod/test/main kabulü tamamlandı;
  canlı kabul onay beklediği için faz kısmi.
  Ana hat `8eb7742`; bekleyen zamanlama talimatı ve test beklentisi tamamlandı.
  Gönderim öncesi içerik/yanıt denetimi, gelen kutusunun önce işlenmesi ve
  `unknown` gönderimde `sending_at` ile yanıt eşleme eklendi. Ruff ve 41 backend
  dosyasında mypy, üç JavaScript dosyasında sözdizimi geçti. Son yerel satış/
  zamanlama paketi 93/93; GitHub koşusu 46846965962 temiz tam pakette 730 test
  ve 155 alt kontrolü, iki mimaride Chromium'u, ARM64 üretim/yedek/geri dönüş
  provasını geçti. PR #24 Türkçe başlık/açıklamayla main'e birleşti:
  `734409f37f20723c109f6e6be1668498a021ca66`; adayın uygulama ağacı birebir aynı.
  Oracle salt okunur kontrolde 92a032e, sağlıklı; Gmail/keşif ayarları hazır,
  hat bayrakları tanımsız. Otomatik onay incelemesi açık canlı dağıtım onayı
  bulunmadığı ve CI o sırada beklediği için yedek/config hazırlığını reddetti;
  sunucuda değişiklik olmadı. Dağıtım ve hattı açma için açık onay bekleniyor.

- Faz 00 tamamlandı. Başlangıçtaki `work` dalı commitsizdi. Uzak `main` ve
  diğer ref'ler mevcut değildi. Kaynak, test ve mevcut entegrasyon bulunmadı.
  Python 3.12 ve Docker daemon çalıştı.
- Faz 01 çekirdek akışı doğrulandı. Patron girişi, Atlas, 6 departman, 25 profil
  ve başlangıç yetkileri PostgreSQL 17 üzerinde çalışıyor. Kapsamlı profil
  alanları ve yetki yönetimi bekliyor. Chromium temel akış testi geçti.
- Faz 02 temel akış doğrulandı. Emrin iki bağımlı mock göreve dönüşmesi,
  kalıcılık, lease kurtarma, deneme sınırı, iptal ve audit kaydı test edildi.
- Faz 03 kısmi. Şema doğrulamalı yerel mock Atlas planlayıcısı çalışıyor. Model
  yönlendirme, bütçe rezervasyonu ve canlı adaptörler bekliyor.
- Faz 03 güncellemesi. İsteğe bağlı yerel Ollama yönlendirmesi ve mock fallback
  HTTP test doubles ile doğrulandı. Gerçek Ollama kurulumu çalıştırılmadı.
- Faz 04 yerel kabul kriterleri doğrulandı. Mock keşif, manuel kayıt ve CSV
  kaynak bilgisiyle saklanıyor. Mükerrer işletmeler engelleniyor. Kaynak
  bulguları ve verilen HTML üzerinden açıklanabilir puan hesaplanıyor.
  SerpAPI canlı çağrısı, kota/cache, bulanık eşleşme ve canlı tarayıcı
  analizi bekliyor. Firecrawl isteğe bağlı ve henüz eklenmedi.
- Faz 05 başladı. Müşteri adayı, fiyat ve kapsam içeren taslak, patron kararı
  ve iletişim dışı kalma API'leri PostgreSQL testinden geçti. Katalog, otomatik
  teklif üretimi, Kanban ve görüşme akışı açık.
- Faz 05 yerel kabul akışı hazır. CSV işletmesi CRM adayına dönüşüyor,
  önerilen kapsam ve örnek taban fiyatla taslak hazırlanıyor ve patron
  karar verebiliyor. Canlı satış kanalları, görüşme akışı ve düzenlenebilir
  veritabanı kataloğu açık.
- Faz 06 yerel demo akışı eklendi. Restoran, berber ve güzellik merkezi için
  kayıtlı işletmeden mobil HTML önizleme ve ZIP üretiliyor. QR, ekran görüntüsü
  ve proje çalışma alanları sonraki çalışma kalemleri.
- Faz 07 yerel API kabul akışı doğrulandı. Kaynak bağlantılı fırsat ekleniyor,
  CV'den kullanıcı tarafından bildirilen becerilerle eşleştiriliyor ve
  başvuru taslağı oluşturuluyor. Canlı ilan keşfi, CV dosyası ayrıştırma,
  başvuru takibi açık.
- Faz 08 yerel finans kabul akışı doğrulandı. Kuruş cinsinden bütçe rezervasyonu
  eşzamanlı isteklerde limiti koruyor. Atlas veri özeti potansiyel teklif
  değerini, gideri ve kaydedilen tahsilatı ayrı raporluyor. AI maliyeti
  otomatik bağlama ve çalışan performans raporları açık.
- Faz 09 yerel mock görüşme kabulü doğrulandı. Gelen mesaj ve giden taslak
  geçmişe kaydediliyor. Mock onay için patron ve açık izin beyanı gerekli.
  İletişim kapatıldığında yeni taslak ve bekleyen onay engelleniyor.
  WhatsApp, e-posta, web sohbeti ve takvim entegrasyonları açık.
- Faz 10 zamanlayıcı ve acil durdurma kabul akışı doğrulandı. Kalıcı
  zamanlama worker tarafından işleniyor. Durdurma yeni iş alımını durduruyor,
  devam eden görevi iptal ediyor ve geç sonucu reddediyor. Günlük yönetim
  raporları ve bütçe bildirimleri açık.
- Faz 11 panel kabul akışı doğrulandı. Fırsat eşleştirmesi, finans özeti,
  operasyon kontrolleri, yerel görüşme ve tema panele eklendi. Tam çalışan
  profilleri ve tüm finans ayrıntıları açık.
- Faz 12 yerel güvenlik testleri geçti. Şirketler arası kaynak erişimi
  engellendi, pano yanıtlarına başlıklar eklendi ve pip-audit bulguları
  bağımlılık güncellemeleriyle giderildi. Canlı webhook ve üretim altyapısı
  için bağımsız güvenlik değerlendirmesi açık.
- Faz 13 yerel HTTPS provası geçti. Ayrı Compose ortamında Nginx,
  Secure oturum çerezi ve veritabanı sağlık kontrolü doğrulandı.
  Yedek ayrı veritabanına geri yüklendi. Canlı dağıtım ve merkezi
  izleme açık.
- Faz 14 hazırlık akışı doğrulandı. Kaynak inceleme kaydı ve pilot ölçüm
  raporu eklendi. SerpAPI erişimi ve izinli gerçek veri kümesi bulunmadığı
  için gerçek pilot hedefleri doğrulanmadı.
- Faz 15 mimari yol haritası hazır. Üyelik, tenant izolasyonu, abonelik,
  faturalama, şirket şablonları, marketplace ve white-label için kabul
  ölçütleri yazıldı. SaaS uygulamasına pilot doğrulamasından sonra geçilir.

- Faz 03 güncellemesi. EVREN adaptörü, kullanım kaydı ve Atlas departman
  ataması yerel testle doğrulandı. Canlı fiyat, kota, şart ve smoke test açık.
  Departman çıktıları patron tarafından kayıt altına alınır.
- Faz 14 güncellemesi. İzinli CSV ve SerpAPI için 10 kayıtlık parti
  uç noktaları eklendi. Gerçek kaynak ve izin bulunana kadar BLOCKED.

- EVREN modeli doğrulanmış ve token bütçeleri uygun olduğunda patron,
  departman görevini PostgreSQL kuyruğuna alabilir. Sağlayıcı çağrısı
  yalnızca ilgili şirketin özet kanıtlarını alır. Sonuç, hata ve tokenlar
  kayda girer. Entegrasyon testleri HTTP simülasyonuyla çalıştırıldı.
- Hetzner kurulum kılavuzu ve üretim Compose profili hazır. Ayrı yerel
  provada HTTPS, otomatik worker restart, kalıcı kuyruk, acil durdurma
  ve PostgreSQL geri yükleme doğrulandı. VPS satın alma ve canlı dağıtım
  ayrı onay bekler.

- Oracle Always Free ARM64 için ayrı Compose profili, kota ön kontrolü,
  onaylı imaj paketi iş akışı ve Türkçe kurulum kılavuzu hazırlandı.
  ARM64 taban imaj manifestleri ve gerekli yerel wheel dosyaları görüldü.
  Mevcut x86_64 ortamında ARM64 komutu exec format hatasıyla durdu.
  Native GitHub ARM64 koşusu ve gerçek OCI doğrulaması bekliyor.

- 28 Kasım 2026 (Europe/Istanbul), DEPLOY-ORACLE-02 kabulü doğrulandı.
  Patronun açıkça onayladığı `d7adefca652d9b18ed1c4d97e58beae39df20c38`
  sürümü mevcut Oracle sunucusuna uygulandı. Önceki checkout ve web/worker
  sürümü `407bff810adc0e256b15759e8c8b41fa23e4a74f` idi; yeni checkout ve
  iki çalışan imajın revision etiketi onaylı SHA ile eşleşti. Web/worker
  running ve restart sayıları 0. Ubuntu 24.04.5 aarch64, 2 CPU ve 9.7 GiB
  bellek görüldü; yeni kaynak veya satın alma yapılmadı.
- Güncelleme öncesi korumalı config ve PostgreSQL yedeği alındı. Eski
  `aisirket` veritabanı saklandı; aday sürüm
  `aisirket_r_d7adefca652d_1795897874` kopyasında etkinleştirildi. 21 public
  tablonun tamamında satır sayısı ve deterministik içerik özetleri eşleşti.
  Sertifika doğrulamalı sunucu HTTPS sağlık, panel varlıkları ve patron
  giriş/organizasyon/çıkış akışı geçti. Windows yerel SSH tünelinden aynı
  sertifikayla sağlık/panel/varlık erişimi de doğrulandı; ayrıntılar
  TEST_REPORT.md içinde.
- İlk SSH başarılıyken ikinci TCP/22 zaman aşımı tekrar üretildi; kök neden
  kanıtlanmadı. Host anahtarı doğrulaması korunarak bağlantı için sınırlı
  deneme ve oturum canlılık seçenekleri eklendi. PowerShell AST ve güvenlik
  sabitlerinin korunması doğrulandı. Uzak komut için dış retry eklenmedi.
- Kullanıcının gerçek API çağrısı yapılmaması talebi gereği worker önce
  durduruldu, ayrı EVREN dosyasındaki `EVREN_ENABLED=true` değeri `false`
  yapıldı. EVREN ve ücretli çağrılar kapalı, onaylı model `None`, Ollama yok,
  SerpAPI kapalı. Gerçek model çağrısı veya test görevi oluşturulmadı.
  Genel canlı EVREN doğrulaması, gerçek pilot ve önceki açık faz işleri sürüyor.

- 28 Kasım 2026 23:40–23:44 İstanbul: AI-EVREN-02 kısmi ön kontrolü
  doğrulandı; gerçek smoke onay bekliyor. Oracle üzerinden OpenAPI, model,
  hesap/model kotası ve şart GET'leri başarılı. `deepseek-v4.1-flash` için
  prompt/completion 0 CR, ücretsiz son tarih 1 Aralık 2026, şart sürümü 1
  accepted görüldü. Günlük kota 0 / 15 milyon, 5 dakika 0 / 2,5 milyon;
  hesap concurrency 0 / 8, model 0 / 2 ve fair share aktif. Anlık GET kanıtı
  gelecekteki çıkarım onayı sayılmaz; ölçümler EVREN_ANALYSIS.md içinde.
- Üretimdeki aynı worker imajında altı mevcut EVREN test fonksiyonu HTTP
  MockTransport ile geçti; pytest kurulmadı. Windows sandbox asyncio
  denemesi takılıp kesildi, sonuç üretmedi ve başarılı sayılmadı. Bellekteki
  MOCK önizleme 0.078 ms, 140 UTF-8 byte talimat ve iki plan adımı verdi;
  provider tokenı veya kalıcı kayıt yok. Gerçek socket model POST'u 0.
- Şirket 200.000 ve altı departmanda 30.000 token bütçeleri değişmedi;
  UTC günlük kullanım 0, dört task done ve önceki 26 Kasım timeout kaydı
  aynı. API 120 saniye / lease 180 saniye doğrulandı. Kalıcı EVREN false,
  önceki 27 Kasım onay süresi dolmuş halde. Yeni goal, ProviderUsage veya
  config/bayrak değişikliği yok. Tek çıkarım için yeni açık onay ve taze GET
  kontrolü şart; EVREN_SMOKE_PLAN.md hazırlık/onay bekliyor. AI-01'in genel
  canlı doğrulaması ve gerçek pilot işleri açık.
- 28 Kasım 23:49:31 İstanbul: tek çağrı yardımcısı hazır; sekiz çevrimdışı
  güvenlik testi ve derleme kontrolü geçti. Aynı üretim imajında yalnız
  `--prepare` modu doğrulandı: POST 0, onay bekliyor, config/bütçe ve
  goal/task/provider/audit kayıtları değişmedi; daemon running/restart 0,
  sağlık ok. Eş talimatlı test goal'ü kalıcı tekrar engeli olarak kullanılır.
  Gerçek çıkarım ve onun süre/token/sonuç ölçümü hâlâ yeni açık onay bekliyor.

- 28 Kasım 2026 23:55:24–23:55:34 İstanbul: açık kullanıcı onayıyla
  `deepseek-v4.1-flash` için bir gerçek POST denendi. Süre 5.317,89 ms,
  ProviderUsage `http_error`; tam HTTP durum kodu kaydedilmedi. Retry 0.
  Goal 3, plan task 5 ve review task 6 done; sonuç MOCK fallback olduğundan
  gerçek EVREN kabulü geçmedi. Toplam görev yürütme ölçümü 5.396,81 ms.
- Taze GET seçili model için prompt/completion 0 / 0 CR,
  `free_until=2026-12-01` ve accepted şartları doğruladı. Önce/sonra CR/hold
  0, günlük sağlayıcı kullanımı 0 ve kalan kota 15 milyondu. Token alanları
  null/bilinmiyor; kota sayacının 0 kalması tüketimin kesin sıfır kanıtı değil.
  Uygulamada reported 0 / unconfirmed 1 / reserved 8.000 korundu; şirket ve
  departman limitleri değiştirilmedi. Gerçek departman ataması/yürütmesi yok.
- Cleanup'ta kalıcı EVREN false, paid false ve approved_model None;
  worker aynı d7adefc imajında running/restart 0, DB ve servis sağlığı geçti.
  21 tablodaki eski kayıtlar/config/release/bütçeler korundu; yalnız onaylı
  bir goal, iki task, bir kullanım ve beklenen MOCK mesaj/audit kayıtları
  eklendi. Kanıt/yedek `/var/backups/aisirket/evren-atlas-once-20261128T205521Z`.
  Ayrıntılar EVREN_SMOKE_RESULT.md içinde. Tek denemelik onay kullanıldı;
  goal 3 kalıcı tekrar engeli olarak saklanır. Yeni gerçek test ayrı onay
  ister. Yetkili tek deneme raporlandı; AI-EVREN-02 genel canlı kabulü kısmi.

- 29 Kasım 2026 00:09–00:15 İstanbul: AI-EVREN-03 güvenli HTTP teşhis
  kodu, sözleşme ve test kabulü doğrulandı; üretim dağıtımı yapılmadı.
  Eski adaptör durum kodu/gövde/request ID'yi attığından geçmiş sağlayıcı
  hatasının asıl nedeni kanıtlanamadı. Eski artifact alanları boş; resmî
  API yalnız UUID ile request durumuna erişim veriyor, liste/geçmiş yok.
  Yeni gerçek çıkarım veya sağlayıcı POST'u yapılmadı; neden uydurulmadı.
- 00:09:13 İstanbul'da salt okunur GET ile OpenAPI 3.1.0 / API 0.1.0,
  model response_format desteği, Bearer 200 / anahtarsız 401 doğrulandı.
  Payload'ın tarihli fixture'a karşı Draft202012Validator kontrolü geçti;
  bu, eski hatanın kök nedeni veya canlı çıkarım başarısı sayılmadı.
- HTTP durumu, filtrelenmiş kod/mesaj ve request ID için nullable teşhis
  alanları istemci/worker/DB/API boyunca eklendi; `0012` üretime uygulanmadı.
  Ham gövde/header/anahtar/prompt kaydı yok; güvenli sabit mesajlar ve
  özel verilerle örtüşmeyen UUID/32 hex kimlikler kabul ediliyor. 16.384 byte
  hata / 256.000 byte başarı sınırı ve 8 / 120 / 180 saniye süreleri korundu;
  otomatik uzak veya ücretli fallback eklenmedi.
- Windows Python 3.11 izole ortamında 30 test + 63 alt kontrol; Ruff ve
  17 dosyada mypy geçti. Ayrı internal Docker ağı, yeni PostgreSQL 17 ve
  aynı mevcut ARM64 imajdaki Python 3.12 ile tam koşu 54 test + 63 alt
  kontrol, 17,10 saniye ve tek Starlette/httpx2 deprecation uyarısıyla geçti.
  `0012` upgrade/downgrade, mock 422 teşhisinin DB/API kalıcılığı ve sır
  redaksiyonu doğrulandı; üretim secret'ları test ortamına bağlanmadı.
- Test konteyner/ağ/scratch temizlendi. Üretim container kimlikleri,
  imaj/config/release özetleri önce/sonra aynı, sağlık ok; Goal 3 tekrar
  engeli ve EVREN false korundu. Yeni bulut kaynağı, ücretli işlem veya
  dağıtım yok. `feature/future-headquarters` dalında checkout/merge/push
  yapılmadı; frontend değişmedi. Alternatif sağlayıcılar yalnız tasarım
  olarak EVREN_DIAGNOSTICS.md içinde değerlendirildi. Geçmiş neden ve
  üretim dağıtımı açık olduğundan AI-EVREN-03 kısmi; AI-EVREN-02 başarısız
  canlı kabul durumu değişmedi.

29 Kasım 2026 00:20 İstanbul son doğrulaması: bağımsız incelemede bulunan
UUID tireli/32hex yazım farkıyla özel veri yansıması kapatıldı; her iki
biçim normalleştirilerek anahtar/prompt/system ile karşılaştırılıyor.
Regresyon dahil Windows mock/sözleşme testleri 31 test + 69 alt kontrol;
Ruff ve mypy (17 backend dosyası) geçti. İnternete kapalı ayrı Docker ağı ve
geçici PostgreSQL 17 üzerinde son tam paket 55 test + 69 alt kontrol geçti
(17,04 saniye, mevcut Starlette/httpx2 deprecation uyarısı 1).
Son koşu 28 Kasım 21:20:05–21:20:24 UTC / 29 Kasım 00:20:05–00:20:24
İstanbul. Test kaynakları temizlendi; üretim kimlik/imaj/config/release
karşılaştırması ve sağlık kontrolü geçti. Üretim migration/deploy ve yeni
gerçek çıkarım yok. Önceki 30/54 sonuçları ilk koşunun tarihsel kanıtıdır.
29 Kasım 2026: INTEGRATE-01 birleşik aday hazırlandı; main birleştirmesi ve dağıtım yapılmadı.
Frontend 3ba7f2a ve EVREN 92f6851 ayrı incelendi; main 4c9de4e tabanında
codex/hq-evren-release-candidate dalında bir araya getirildi. Gateway hata
ve başlık filtreleri daraltıldı. Hassas veri ve thinking opt-in kontrolleri geçti.
Yerel 39 test / 81 alt kontrol; Ruff, mypy ve JavaScript sözdizimi geçti.
Native ARM64 yeni imajda 63 test / 81 alt kontrol, Ruff/mypy, HTTPS,
worker/scheduler, yedek geri yükleme, bozuk imaj geri dönüşü ve native
Chromium/Playwright geçti. Üretim kimlik/imaj/config/release karşılaştırması
ve sağlık kontrolü başarılı. Üretim DB'si testlere bağlanmadı; gerçek API
çağrısı veya ücretli işlem yapılmadı.
Testli uygulama: 9e1134a3e0b3a6f3d973243d32a6f1f725299db5.
ARM64 aday paketi SHA256:
9413f05679aa1bc3f4686ab5ba0c1255c89d10c34372c8d420e275685c731d7d.
Paket içindeki COMMIT ve SHA256SUMS ayrıca yerelde doğrulandı.
Bu paket production-approved değildir; main/provenance kapısı korunuyor.
Otomatik onay incelemesi aday push ve draft PR işlemini ayrı yayınlama
onayı gerekçesiyle reddetti. Yayınlama, main merge ve deploy yapılmadı.
Somut paket ve kabul kanıtları RELEASE_CANDIDATE.md içinde; kullanıcı onayı bekleniyor.

- 29 Kasım 2026, `feature/autonomous-workforce` (Claude): Otonom iş gücü Faz 1
  (ajan kimliği, yetki, kişiye özel görev), Faz 2 (Atlas orkestrasyonu, MOCK
  planlayıcı) ve Faz 4 (kalıcı mesajlaşma, döngü sınırları) uygulandı; 0013
  yalnız yeni tablo ekler. İlk uçtan uca MOCK senaryosu pytest ve canlı
  uvicorn+worker ile geçti; pasif çalışanlar otomatik etkinleşmedi. pytest 74
  test + 81 alt kontrol, Ruff, mypy, Chromium regresyonu geçti. Bağımsız
  denetim turu 1 ACCEPT (Kritik/Yüksek 0); Orta bulgular düzeltildi.
  Ayrıntı: AUTONOMOUS_WORKFORCE_ROADMAP.md, REVIEW_REPORT.md, NEXT_TASK.md.
  Gerçek API çağrısı, ücretli işlem, merge ve üretim dağıtımı yok.

- 29 Kasım 2026 (Claude): Otonom iş gücü Faz 1-10 ve LLM tabanlı Atlas
  planlayıcı tamamlandı. Her faz Sonnet geliştirme + bağımsız Opus denetimi +
  düzeltme + yeniden denetim döngüsünden geçti (REVIEW_REPORT.md). Son kapsamlı
  denetim ve N1 düzeltmesi (sağlayıcı ayarları yalnız yapılandırma dosyasından)
  kabul edildi. pytest 398 test + 155 alt kontrol, Ruff, mypy, Chromium smoke,
  alembic check geçti. Main birleştirmesi (ileri sarma mümkün), Oracle dağıtımı
  ve gerçek EVREN testi YAPILMADI; main'e doğrudan push izin denetleyicisince
  reddedildi (bkz. NEXT_TASK.md). Ayrıntı: WORKFORCE_RELEASE_REPORT.md.

- 30 Kasım 2026 (Claude, Sonnet): Faz 11 web sitesi analiz ve yenileme hattı uygulandı
  (migration 0020; güvenli çekici, deterministik analiz, yenileme taslağı + rapor + ZIP,
  onaya bağlı iletişim taslakları, `web.audit_site` / `site.generate_redesign` araçları).
  Gönderim UYGULANMADI (yalnız `sent_manual` işareti). pytest 547 passed, 155 alt kontrol
  (8:35), Ruff ve mypy temiz, alembic check temiz. Gerçek ağ çağrısı yok; denetim bekliyor.

- 30 Kasım 2026 öğleden sonra (Claude): **Canlı kabul hedef 8 ve 9, üç düzeltme.**
  - PR #7 (`6738ea1`, Atlas plan 5000 / özet 2000 çıktı tokenı) birleştirildi, onaylı paketle
    ([koşu 46388837439](https://github.com/yunussvnc/aisirket/actions/runs/46388837439)) Oracle'a
    dağıtıldı. Hedef 8: Atlas planı ve özeti OpenRouter `claude-haiku-5.5` ile `ok` (3785 / 1835
    token, LLM planı 7 iş öğesi); NIM Nemotron çalışan çağrıları 3/3 `output_truncated`. Toplam
    16.274 token. Neden: Nemotron düşünmesi 2000 çıktı sınırını tüketiyor (sonda: düşünme açık
    1512, kapalı 297 çıktı tokenı, JSON geçerli).
  - PR #8 (`c7b68e3`): yalnız NIM + Nemotron modellerine
    `chat_template_kwargs.enable_thinking=false`. Onaylı paket
    ([koşu 46393899778](https://github.com/yunussvnc/aisirket/actions/runs/46393899778)) dağıtıldı;
    web/worker `c7b68e3`, restart 0, sağlık ok. Hedef 9: Atlas plan/özet `ok` (3607 / 1726);
    NIM çağrısı kesilmedi (2534 token) ama yanıt AgentOutput şemasına uymadı, `error_code` boş.
    İlk başarısız iş öğesi diğer altı öğeyi iptal etti; toplam 7.867 token. Aynı model ve
    gerçek build_prompt ile yerel sondada 3 rol de şemaya uydu (tekrar üretilemedi).
  - PR #9 (`483e7c1`): şema hatasında `error_code=schema_invalid` ve yalnız bilinen alan adı +
    pydantic hata türü kaydedilir (model metni/değer yok). 196 test, Ruff, CI geçti.
    Onaylı paket ([koşu 46400127543](https://github.com/yunussvnc/aisirket/actions/runs/46400127543))
    dağıtıldı; web/worker `483e7c1`, restart 0, sağlık ok.
  - **Hedef 10 canlı kabul geçti (uçtan uca gerçek sağlayıcı).** Atlas planı OpenRouter `ok`
    (3757 token); NIM Nemotron çalışan çağrıları **7/7 `ok`** (1148–2933 token), 7 iş öğesi
    `done`, şema hatası yok; sentez OpenRouter kaynaklı, hedef `awaiting_approval`. Araçlar:
    okuma araçları ve reports.write `done`; 2 araç talebi (web.search, discovery) `denied`.
    Başarısız 4 öğe yapılandırılmış sınırlardan: 3'ü hedefin `max_agent_calls=8` sınırı,
    1'i (yardım talebi) çalışanın günlük token bütçesi; 2 bağımlı öğe iptal. Toplam
    20.763 token. Dış iletişim yok. Hedef 8/9/10 kayıtları silinmez.
  - Açık konular: tek başarısız öğenin bağımlı öğeleri iptal etmesi (hedef 9) ve
    çalışan günlük token bütçeleri gerçek kullanımda gözden geçirilmeli.

- 30 Kasım 2026 akşam (Claude): **Müşteri bulma canlı kabulü (hedef 12) geçti; dış veri çalışıyor.**
  - PR #5 (Faz 11 web sitesi analiz hattı, main ile çakışma çözüldü, 569 test) ve PR #11 (çalışan
    araç parametresi düzeltmesi; Sonnet geliştirdi, Opus iki tur denetledi, ACCEPT; 578 test, Ruff,
    mypy) birleşti. Onaylı paket ([koşu 46431638622](https://github.com/yunussvnc/aisirket/actions/runs/46431638622))
    dağıtıldı: web/worker `ef29e8a`, restart 0, sağlık ok, migration 0020 uygulandı.
  - Hedef 11: çalışanlar günlük 20.000 token sınırına takıldı (çağrı yapılmadı). Patron isteğiyle
    yöneticisi olan 7 aktif çalışanın günlük sınırı 20.000 → 60.000 yapıldı (Atlas değişmedi).
  - Hedef 12 (Kadıköy güzellik salonu/kuaför müşteri bulma; 16 ajan / 8 araç / 120.000 token):
    Atlas plan/özet OpenRouter `ok`; NIM 15/16 `ok`, 1 `schema_invalid` (`result:string_too_long`,
    3500 karakter sınırı). `web.search` SerpAPI ile `done` (düzeltme notu: city/category query ile
    birleştirildi); `discovery.save_results` 10 işletmeyi `serpapi` kaynağıyla kaydetti (doğrulanmamış).
    Hedef `awaiting_approval`; 56.715 token. Dış iletişim yok. Kayıtlar silinmez.
  - Açık: çalışan uzun rapor yazınca 3500 karakter sınırını aşabiliyor; CRM'e aday aktarımı
    (`crm.create_lead_draft`) bu hedefte kullanılmadı; Oracle SSH anahtarı yenilenmeli.

- 30 Kasım 2026 gece (Claude): **Hedef 13-14, PR #13-#14.**
  - PR #13 (`b449a03`): çalışanlara işletme `id` ve web adresi, ara çıktı işareti, kelime sınırında
    kısaltma; panelde şifre değiştirme (Türkçe karakter, diğer oturumları düşürür, şifre değiştirmede
    kullanıcı başına 5 hata / 15 dk; girişte uygulama kilidi yok, nginx IP sınırı), 422 girdi yansıtmaz.
    Sonnet geliştirdi, Opus üç tur denetledi; 593 test; mobil üst çubuk taşması CI'da yakalanıp düzeltildi.
    Dağıtımda oturum biçimi değişti: bir kez yeniden giriş gerekir.
  - Hedef 13 (`b449a03`): zengin bağlamla çalışanlar `output_truncated` / `result:string_too_long`,
    Atlas planı nedeni kaydedilmeyen validate_plan reddiyle MOCK; 15.420 token.
  - PR #14 (`a2e0b1f`): uzun çalışan çıktısı 3500 karaktere kısaltılarak kabul (şema üst sınırı 20000),
    ajan çıktı sınırı 3500 token; validate_plan ret kodu plan_note ve ProviderUsage'a yazılır, uzunluk
    aşımları kısaltılır. Sonnet + Opus (ACCEPT); 598 test, CI yeşil, onaylı paketle dağıtıldı.
  - **Hedef 14 (`a2e0b1f`): çalışanlar 4/4 `ok`**, `discovery.save_results` 5 yeni işletme (5 tekrar
    atlandı; toplam serpapi 15), `web.audit_site` ilk kez çağrıldı ancak seçilen işletmede (id 1) web
    adresi yoktu (`no_url`, doğru davranış). Atlas planı MOCK: "Sağlayıcı, kota veya hedef sınırları
    çağrıya izin vermedi" — Atlas günlük sınırı (40.000, müdürsüz profil) gün içindeki testlerle doldu;
    03:00'te sıfırlanır. 18.173 token. Dış iletişim yok.
  - Açık: Atlas günlük sınırı (patron kararı: artırma veya bekleme); yeni alt çalışan profili varsayılanı
    20.000 ve zamanlanmış hedef bütçesi 30.000 erken tükenebilir; özet/toplantı şema retleri neden
    kaydetmiyor; çalışan web adresi olmayan işletmeyi denetime gönderebiliyor; Oracle SSH anahtarı yenilenmeli.
- 1 Aralık 2026 gece (Claude): **PR #16-#17, hedef 15.**
  - PR #16 (`3b2d269`): web adresi olmayan/başka şirketin işletmesi için `web.audit_site` talebi kuyruğa
    girmeden `denied` (kota tüketmez); yeni profil günlük sınırı alt çalışan 60.000 / yönetici 100.000
    (mevcut kayıtlar değişmez), zamanlanmış hedef 120.000, panel hedef varsayılanı 16/120.000/8; yalnız
    diğer rezervasyonlar yüzünden yetersiz hedef bütçesi 45 sn sonra yeniden denenir (en çok 3); Atlas
    özeti ve toplantı şema retlerinde sabit neden; panel EVREN yerine gerçek sağlayıcı (MOCK/Ollama yerel).
    Sonnet geliştirdi, Opus denetledi (kritik/yüksek yok, 4 bulgu düzeltildi); 603 test, CI yeşil,
    onaylı paketle dağıtıldı (web/worker `3b2d269`, restart 0).
  - Hedef 15 (`3b2d269`): NIM 2/2 `ok`; denetim yalnız web adresi olan işletmelere (id 5 `fetched` 86 puan,
    id 3 `response_too_large` 1 MB sınırı); çalışan web'siz 9 işletmeyi doğru ayırdı. Atlas planı MOCK
    (Atlas günlük 40.000 sınırı dolu; günlük sayaç UTC gece yarısı = 03:00 İstanbul). Özet OpenRouter
    `output_truncated` (neden artık kayıtlı) → PR #17. Arda'nın ikinci çağrısı günlük 60.000 sınırına
    takıldı. 11.798 token. Dış iletişim yok.
  - PR #17 (`b3418d8`): Atlas özet çıktı sınırı 2000 → 4000 token (şema 4500 karakter Türkçe izin veriyor);
    603 test, CI yeşil. **Henüz dağıtılmadı** (onaylı paket ve dağıtım patron onayı bekliyor).
  - Açık: PR #17 dağıtımı; Atlas günlük sınırı 40.000 (plan ~5k + özet ~4k rezervasyon; patron kararı);
    mevcut 20.000 sınırlı alt çalışan profilleri (yalnız yeni profiller 60.000 alır); Oracle SSH anahtarı.
- 1 Aralık 2026 öğle (Claude): **PR #17-#19 dağıtıldı; hedef 17 uçtan uca geçti.**
  - Patron onayıyla: PR #17 (özet 4000 token) dağıtıldı; Atlas günlük sınırı 40.000 → 100.000, diğer 24
    çalışanın tamamı 60.000 (API ile, kayıt silinmedi). Onaylı paket ilk denemede PyPI'dan boş dosya
    indirildiği için (hash `e3b0c442…`) düştü; yeniden koşuyla geçti.
  - Hedef 16 (`0213ada`): Atlas planı OPENROUTER `ok`, NIM 15/15 `ok`, SerpAPI arama, denetim yalnız web'li
    işletmelere; ancak 16 çağrının 15'i çalışanlara gitti, Atlas özeti çağrılamadı → PR #19.
  - PR #19 (`e9e8fdc`): uzak planlı hedefte (sınır ≥ 3) çalışan ve bağlı toplantı çağrıları max-1
    (`goal_call_cap`); son çağrı Atlas özetine kalır. Opus incelemesi uygun; 605 test, CI yeşil, dağıtıldı.
  - **Hedef 17 (`e9e8fdc`): Atlas planı OPENROUTER `ok`, NIM 12/12 `ok`, Atlas özeti OPENROUTER `ok`**
    (riskler ve doğrulanmamış veri uyarısıyla). Dış iletişim yok.
  - Açık (iyileştirme): aynı işletme aynı hedefte tekrar denetleniyor (id 3 her seferinde 1 MB sınırı);
    çalışanlar bazen `discovery.read_businesses`/`sales.read_catalog`'a şemada olmayan parametre veriyor
    (reddediliyor); Oracle SSH anahtarı yenilenmeli; test hedefleri (#7-#17) patronca reddedilebilir.
- 1 Aralık 2026 öğleden sonra (Claude): **Panel Tailscale ile telefondan ve geçerli sertifikayla erişilebilir.**
  - Patron onayıyla Oracle'a Tailscale 1.104.7 kuruldu (makine adı `aisirket`, patronun tailnet'i).
    `tailscale serve --bg --https=443 https+insecure://127.0.0.1:8443`: panel yalnız tailnet içinde
    **https://aisirket.tail307546.ts.net** adresinde, Let's Encrypt sertifikasıyla (Tailscale otomatik yeniler).
    Oracle'da port açılmadı; internete açık değil. Ayar tailscaled'de kalıcı; kapatmak için
    `sudo tailscale serve --https=443 off`.
  - Doğrulama: sunucudan `https://aisirket.tail307546.ts.net/health` HTTP 200, sertifika Let's Encrypt (YE2).
  - Erişim: cihazda Tailscale uygulaması aynı hesapla bağlı olmalı (patronun iPhone'u tailnet'te).
    SSH tüneli (127.0.0.1:8443) yedek yol olarak kalır; kendinden imzalı tünel sertifikası ~26 Aralık'ta dolar.
  - Not: nginx giriş hız sınırı IP başına; tailnet istekleri 127.0.0.1'den geldiği için tek kova paylaşılır.

- 10 Aralık 2026 (WorkBuddy, kaydı 14 Aralık'ta tamamlandı): **Fabrika & Toptan B2B hattı, sosyal otomasyon
  sertleştirmesi ve kurumsal e-posta şablonu (11 commit).**
  - `278c059`: çoklu SerpAPI rotasyonu, fabrika keşif sprinti (`sales_rules`, `pipeline`, `manual_digest`,
    `tools`) ve `/hizmetler/fabrika-b2b` demosu (321 satır içerik); `a598778` ana sayfa ve `/services`
    ızgarasına "Fabrika & Toptan 7/24 Satış Asistanı" kartı (1. sıra); `0afdb01` demo Almanca ve İngilizce
    taleplere kendi dilinde yanıt + TR özet; `7c714e8` ana sayfa açılış sahnesinde Fabrika B2B öne çıkarma.
  - `657b833`: e-posta taslaklarına Fabrika B2B pitch, canlı demo bağlantısı ve öncelik; `3a6236a` ButikAI
    kurumsal HTML + düz metin (multipart/alternative) e-posta şablonu (`backend/outreach.py`, compose env, test).
  - `8cda296`: SOCIAL-AUTO-01 otonom Instagram editoryal kart üreticisi (458 satır `backend/social_auto.py`),
    haftalık zamanlayıcı ve `/api/social/content-plan` bütçesi 12.000 → 60.000.
  - `48769df`, `a8f8c4a`, `ddec9f3`, `d94d7ae`: Opus denetimi sonrası sosyal otomasyon düzeltmeleri (gömülü
    Türkçe Figtree TTF, compose env, LRU rotasyon, IG DM DEMO hızlı yanıt, URL izin listesi, ICP keşif
    ağırlığı, hızlı yanıt koruması, test imza düzeltmesi).
  - Not: bu commit'ler 10 Aralık'ta yapıldı ancak PROGRESS/HANDOFF'a yazılmamıştı; kayıt 14 Aralık'ta
    eklendi. `public-site` tarafı 8 Aralık'tan beri `7c714e8` ile canlıydı; 14 Aralık'taki `c2a6e36`
    dağıtımı bu sürümü de içerir. `3a6236a` (mail şablonu) backend değişikliğidir; panel dağıtımı bu
    kayıt sırasında ayrıca doğrulanmadı.

- 14 Aralık 2026 (WorkBuddy): **Site ve teklif gücü — fiyat sayfası ve WhatsApp kanalı canlı.**
  Patron "bu benim özel projem, inceleyip geliştirelim" dedi. İncelemede üç kaçak çıktı: sitede hiç
  fiyat yok, WhatsApp hattı yayınlanmamış (`whatsappNumber: ""`), form üç zorunlu alanla sürtünme
  yaratıyor. Patron "kurulum + aylık bakım" modelini ve WhatsApp hattını onayladı, numarayı verdi.
  - `/fiyatlar` (yeni): Vitrin 14.900 ₺ + 990 ₺/ay, Randevu 29.900 ₺ + 2.400 ₺/ay (öne çıkan),
    Otomasyon 49.900 ₺ + 4.900 ₺/ay; teslim süreleri, "kimler için", ticari koşullar,
    "hangi paket bana uygun" ve 7 soruluk SSS. Tüm fiyat ve metin tek kaynakta:
    `public-site/src/config/pricing.ts`.
  - WhatsApp tıkla-yaz: header, mobil menü, footer, iletişim sayfası ve paket kartları; numara
    `905454690647`, `NEXT_PUBLIC_WHATSAPP_NUMBER` ile geçersiz kılınabilir; numara yoksa butonlar
    gizlenip mevcut "hat yayınlanmadı" notu görünür.
  - `/contact?plan=<id>` formu seçilen paket adıyla ön doldurulur; sözlüğe `nav.pricing` ve
    `contact.whatsappCta` (TR/EN) eklendi; sitemap'e `/fiyatlar` (0.9) girdi.
  - Header kırılma noktası 1024 → 1280: 1024px'te "Ana Sayfa" iki, "AI Şirket OS" üç satıra
    kırılıyordu; artık 1280 altında hamburger menü kullanılıyor, metinler tek satır.
  - Doğrulama: `tsc` temiz, `eslint` temiz, `next build` 27/27; `tests/pricing-browser.mjs`
    1440/1024/390 üç ekranda HTTP 200, konsol hatası 0, yatay taşma 0, header kırılması 0,
    üç paket kartı ve WhatsApp bağlantıları doğrulandı.
  - Canlı: `c2a6e36` Oracle'a kuruldu (paket SHA256 `548e25e6…` doğrulandı, uzak build, website
    healthy, restarts=0; önceki `7c714e8` geri dönüş için duruyor). Dış kontrol: `/`, `/fiyatlar`,
    `/services`, `/ornekler`, `/contact`, `/hizmetler/fabrika-b2b`, `/sitemap.xml` 200; sitemap'te
    fiyatlar 1; canlı HTML'de `wa.me/905454690647`. AI OS paneli `/health` ok, Tailscale funnel korundu.
  - Açık: fiyat rakamları patron onayı bekliyor (tek dosyadan değişir ve yeniden yayına alınır);
    formdaki 20 karakter mesaj zorunluluğu ve onay kutusu hâlâ sürtünme; CTA tıklama ölçümü yok.

- 14 Aralık 2026 (WorkBuddy): **PRICING-02 — form sürtünmesi kaldırıldı, çerezsiz dönüşüm ölçümü canlı.**
  Patron fiyat rakamlarını onayladı ve "sıradaki adıma geç" dedi.
  - İletişim formu: mesaj alanı isteğe bağlı oldu (20 karakter zorunluluğu kaldırıldı), onay kutusu
    kaldırıldı; yerine gönder butonu altında aydınlatma notu + gizlilik bağlantısı geldi. Zorunlu
    alan 3'ten 2'ye indi (ad + e-posta). `/api/contact` mesaj boşsa konu bazlı yedek metinle e-posta
    üretir; honeypot ve hız sınırı (IP başına 5/15 dk, toplam 15) korunuyor.
  - Ölçüm: `/api/track` (pv, cta, wa, lead) → `data/events.jsonl`, kalıcı `butikai-public-site_metrics`
    volume'ünde. IP, user-agent ve çerez yok; oturum kimliği rastgele ve sekme kapanınca siliniyor.
    `/api/stats?key=&days=` günlük/sayfa/paket özeti verir; anahtar yoksa 404. `scripts/site-metrics.sh`
    terminale özet basar.
  - Doğrulama: tsc/eslint temiz, `next build` 29/29 (`/api/stats` ve `/api/track` ƒ); yerel: track 204,
    stats sayımları doğru, anahtarsız 404, yalnız ad+e-posta ile form 400 değil 503 NOT_CONFIGURED
    (şema geçti). Canlı: `84e131d` Oracle'a kuruldu (SHA256 `5fd2848f…`, website healthy, restarts=0,
    volume `node:node` yazılabilir; önceki `c2a6e36` geri dönüş için duruyor). Dış uçtan uca: tarayıcıyla
    /fiyatlar ve /contact açıldı → pageviews 1→3, paket CTA tıklaması `cta:1 plan:vitrin` kaydedildi,
    0 konsol hatası; test kayıtları sonra temizlendi (sayaç 0).
  - Açık: onay kutusunun kaldırılması KVKK açısından patronun hukuk görüşüne tabi (aydınlatma metni
    korundu); ölçüm panelde görselleştirilmiyor, yalnız JSON/script var.

- 14 Aralık 2026 (WorkBuddy): **PRICING-03 — kilitli trafik raporu canlı; sosyal otomasyon ve Reels doğrulandı.**
  - `/trafik?key=&gun=1|7|30`: dört KPI (görüntüleme, paket tıklaması, WhatsApp tıklaması, form), günlük
    sütun grafik, en çok görünen sayfalar ve paket ilgisi. `src/proxy.ts` anahtarsız veya yanlış anahtarı
    gerçek HTTP 404 yapar; metadata + X-Robots-Tag + robots.txt disallow ile indekslenmez. Rapor
    `connection()` + Suspense ile her istekte canlı veriden üretilir (`◐ /trafik`).
  - Doğrulama: tsc/eslint temiz, build 30/30; `tests/trafik-browser.mjs` canlıda 8/8 (anahtarsız 404,
    yanlış 404, doğru 200, noindex, 4 KPI, grafik çubuğu 142px, 0 konsol, 0 taşma). `c161fe9` Oracle'a
    kuruldu (healthy, restarts=0; önceki `84e131d` geri dönüş için duruyor). Test kayıtları temizlendi.
  - Sosyal durum salt okunur doğrulandı: panel imajı `3a6236a`, worker'da `SOCIAL_AUTO_SCHEDULE_ENABLED=1`;
    `social_posts` id 14 (IMAGE, SOCIAL-AUTO-01) 21 Ara 09:30 UTC'ye zamanlı; Reels 8/9/10 yayımlandı
    (9, 11, 14 Ara), 12/13 16 ve 18 Ara'ya zamanlı, 11 iptal. Yani SOCIAL-AUTO-01 ve Reels zaten canlı;
    TASKS satırları buna göre güncellendi.
  - 10 Aralık'taki 11 commit (Fabrika B2B hattı, kurumsal mail şablonu, sosyal sertleştirme) PROGRESS'e işlendi.

- 14 Aralık 2026 (WorkBuddy): **SOCIAL-UGC-01 — UGC tarzı reklam üretimi ve otomatik Instagram yükleme (yerel kabul, `d65b1db`).**
  Patron "buna update getirelim, güzel UGC reklamları olsun, sistem otomatik yüklesin" dedi.
  - `reels/src/components/UgcTemplate.tsx` + `reels/src/data/ugcData.ts`: editoryal Reels'tan ayrı
    "konuşan sunucu + telefon ekran kaydı" formatı; yapay zekâ ile üretilmiş 3 dikey sunucu görseli
    (`reels/public/ugc/presenter-*.jpg`, el sallama/hafif el kamerası hareketi), blur arka plan,
    büyük konuşma altyazısı, canlı demo ekranları ve ButikAI kapanış kartı. Sunucular gerçek
    müşteri/çalışan değil; her karede "Örnek tanıtım · Yapay zekâ görseli ve seslendirmesi ·
    Gerçek müşteri yorumu değildir" alt bilgisi var. Gemini Nano Banana için birebir promptlar
    `reels/public/ugc/PROMPTS.txt` içinde (patronun isteği üzerine eklendi).
  - `reels/scripts/generate_voiceover.py`: `UGC_SCRIPTS` ile 3 yeni `tr-TR-EmelNeural` senaryosu
    (+8% hız, -16 LUFS, 5 segment/reklam); sesler sahne başlangıçlarına hizalı. Çıktılar
    `reels/public/audio/ugc-*.mp3` (git dışı).
  - 3 video `backend/media/ugc/ugc-{kafe,kuafor,klinik}.mp4` altına render edildi: 1080×1920,
    30 fps, H.264 + AAC 192 kbps, 26.41 / 25.81 / 26.82 sn, 4.13 / 3.70 / 4.12 MB (`--crf=24`).
  - `backend/social_auto.py`: UGC_REELS manifesti, MP4 doğrulama (`social.normalize_asset`),
    editoryal kart ↔ UGC REELS dönüşümlü slot planlama, LRU rotasyon, 250 MB kotada karta fallback,
    eksik dosyada karta fallback, içerik aynıysa `SocialAsset` satırını yeniden kullanma (tekilleştirme).
    `SOCIAL_AUTO_UGC_ENABLED=0` ile UGC kapatılabilir; kart otomasyonu etkilenmez. `compose.yaml`
    worker'a bu env'i ekledi (öntanımlı 1). `backend/Dockerfile` `backend/` klasörünü kopyaladığı
    için videolar panel imajına dahil olur; yeni migration gerekmez.
  - Kabul: `pytest tests/test_social_auto.py` 15/15, `ruff` (artifacts hariç) / `mypy backend` /
    reels `eslint+tsc` temiz; `ffprobe` 3/3; 3 videonun 4 karelik sheet'inde altyazı kırpması/taşma
    yok, alt bilgi 1:1 okunur; yasak terim 0. Tüm testler `TEST_DATABASE_URL` gerektirir; yerel
    makinede Postgres/Docker yok (456 test geçti, 383'ü ortam eksikliğinden setup hatası), CI
    Postgres servisiyle tam suite'i doğrular.
  - `d65b1db` `origin/main`'e push edildi ve uzak SHA doğrulandı. Canlı dağıtım CI arm64 onayı
    sonrası; mevcut 3'lü tampon (16/18/21 Aralık) bozulmadı, ilk UGC gönderisi ilk boş slotta
    (yaklaşık 23 Aralık) planlanacak ve panelden iptal edilebilecek.
  - Canlı dağıtım (14 Ara, patronun "sistem otomatik yüklesin" talebiyle): `d65b1db` + kayıt
    `3f2feb3` push sonrası CI `49343527754` (test + arm64) ve onaylı workflow_dispatch
    `49346417006` (test + arm64 + approve-oracle) başarılı. Onaylı ARM64 paketinin SHA256 ve
    build attestation'ı sunucuda doğrulandı; imaj `aisirket-web:oracle-3f2feb3…` yüklendi,
    `oracle-rollout.sh` ile önceki `3a6236a` imajı ve DB'si geri dönüş için korunarak yeni
    sürüm etkinleşti. Canlı doğrulama: web/worker/proxy healthy, `/health` ok, imaj revision
    `3f2feb3…`, worker `SOCIAL_AUTO_UGC_ENABLED=1`, imaj içinde 3 UGC MP4 ve 3 `UGC_REELS`;
    `social_posts` 12/13/14 planı korundu. Buffer dolu olduğu için yeni gönderi oluşmadı; ilk
    UGC REELS ilk boş slotta (yaklaşık 23 Ara 18:30 TSİ) onaylı taslak olarak planlanacak ve
    panelden iptal edilebilecek.

- 14 Aralık 2026 (WorkBuddy): **UGC ses güncellemesi + yeniden kullanılabilir skill (`0c2d88e`).**
  Patron `ugc-kafe.mp4`'i izleyip seslendirmeyi beğenmedi; "iş akışı skill olsun, diğerlerini de
  yapalım" dedi. `UgcTemplate` seslendirmeyi kaldırdı: `Audio` artık yalnızca
  `reels/public/music/warm-bed.mp3` dosyasını (volume 0.42, `musicStartSec` ile spot başına
  kaydırma) çalıyor. `ugcData.ts` alanları `hook`/`caption` yerine `hookBeats`/`beats`
  (`{atSec, text}[]`) oldu; her sahne 2 zamanlı altyazı satırı taşıyor ve mesaj tamamen
  altyazıyla veriliyor. `scripts/generate_music.py` stdlib ile 30 sn sıcak pad + arpeggio
  üretip ffmpeg `-18 LUFS` ile MP3'e yazıyor (601 KB, git içinde, telifsiz). Eski UGC TTS
  senaryoları `generate_voiceover.py`'den çıkarıldı; editoryal 5 Reels sesi korundu.
  Ekran alt bilgisi ve 3 Instagram açıklaması "seslendirme yok / müzik + altyazı" olarak
  güncellendi. 3 MP4 `--crf=24` ile yeniden render edildi; `qa_sheet.py` ile 3×4 kare ve 1:1
  footer crop kontrolü temiz, altyazı kırpması/taşması yok. Doğrulama: `test_social_auto`
  15/15, ruff/mypy temiz, reels `eslint+tsc` temiz, ffprobe 3/3 (1080×1920, h264+aac stereo).
  İş akışı `.workbuddy-ai/skills/butikai-ugc-reels/` altında skill olarak kaydedildi: SKILL.md,
  `references/workflow.md`, `scripts/generate_music.py`, `scripts/qa_sheet.py`,
  `assets/prompts.txt`; `quick_validate.py` "Skill is valid!" doğrulaması geçti. `0c2d88e`
  `origin/main`'e push edildi; onaylı CI `49351822242` ve Oracle dağıtımı sırada.
  - Canlı dağıtım (14 Ara, `0c2d88e`): onaylı CI `49351822242` (test + arm64 + approve-oracle)
    başarılı; SHA256/attestation doğrulanıp ARM64 imaj Oracle'a yüklendi, `oracle-rollout.sh` ile
    önceki `3f2feb3` imajı/DB'si geri dönüş için korunarak müzikli sürüm etkinleşti. Doğrulama:
    web/worker/proxy healthy, panel `/health` ok, imaj revision `0c2d88e…`, worker
    `SOCIAL_AUTO_UGC_ENABLED=1`, imaj içindeki 3 UGC MP4 boyutları 4.18/3.75/4.17 MB,
    3 `UGC_REELS` açıklamasında "seslendirme yok, müzik + altyazı" metni; `social_posts`
    12/13/14 zamanlaması korundu. Skill ayrıca `artifacts/skills/butikai-ugc-reels.zip`
    olarak paketlendi (9.5 KB) ve projeye kurulu durumda.

- 14 Aralık 2026 (WorkBuddy): **SITE-LEADS-01 — gelir hunisinin 5 P0 maddesi canlı (`83a5eea`).**
  Patron "devam et sıra sıra hallet" dedi; `artifacts/gelir-plani/butikai-gelir-buyume-2026.html`
  raporundaki P0 maddeleri tek tek uygulandı:
  - `54ee80b`: iletişim formu artık `data/leads.jsonl` dosyasına yazıyor; kilitli
    `/api/leads?key=` uç noktasını worker 15 dakikada bir okuyor, e-posta+konu
    parmakizinden tekil `Business`/`Lead`/onay bekleyen taslak açıyor. Yerel uçtan uca
    anahtarsız 404 / anahtarlı 200, e-posta taşıması başarısız olsa bile kayıt korundu.
  - `fa8d52e`: 3.900 ₺ AI Hazırlık Denetimi /fiyatlar sayfasına, ticari koşullara,
    SSS'ye ve WhatsApp ön mesajına eklendi; pricing-browser 3 ekran 27/27.
  - `97c560e`: gönderilmiş ilk WhatsApp taslaklarına 3. günde 2., 7. günde 3. dokunuş
    onaylı taslak; opt-out/yanıt/mükerrer koruması, otomatik gönderim yok. Canlı veride
    41 adayın 3. gün takibi için uygun olduğu doğrulandı.
  - `9ef834a`: paket + denetim düşüntüsünden tek sayfalık teklif metni,
    `/api/leads/{id}/proposals/from-plan`, yalnız %50 ve benzersiz referansla yazılan
    kapora (`finance_entries`); fiyatlar `pricing.ts` ile testte eşitleniyor.
  - `83a5eea`: Meta'nın 1 Ekim 2026 kuralına dayalı "1.000 servis mesajı dahil,
    üstü gerçek maliyet + %15 tampon" maddesi fiyat sayfası, SSS ve teklif şablonunda.
  - Doğrulama: 28 test, ruff/mypy, eslint/tsc/build temiz; pricing-browser 3 ekran
    30/30. Site `83a5eea` Oracle'a kuruldu (`/api/leads` 404/200, 6 genel sayfa 200),
    onaylı CI `49383666338` panel imajı `83a5eea` dağıtıldı; worker
    `SITE_LEADS_SYNC_ENABLED=1`, `SITE_LEADS_URL`, `SITE_LEADS_KEY` dolu,
    `fetch_leads()` canlıda 0 taleple bağlantı kurdu, `/health` ok. Önceki `0c2d88e`
    imajı/DB'si geri dönüş için saklandı. `/etc/aisirket/production.env` yedeği
    `production.env.before-site-leads`. Hukuki teyit ve ilk gerçek lead hâlâ açık.

- 14 Aralık 2026 (WorkBuddy): **P1 hazır, dağıtım bekliyor.**
  - `PARTNER-CASE-01`: `backend/partnership.py` + `partnership_api.py`; 3 ortaklık
    türü, komisyon aralığı 2.000–5.000 ₺, benzersiz onay bekleyen taslak,
    opt-out ve iletişim bilgisi kontrolleri; vaka şablonu doğrulanmamış
    sayıları gizler, UGC'yi örnek tanıtım olarak etiketler. `tests/test_partnership.py` 5/5.
  - `REVENUE-UI-01`: `backend/revenue.py` + `revenue_api.py`, `web/revenue.js`,
    `web/index.html` "Gelir" sekmesi, `migrations/versions/0026_revenue_tracking.py`.
    Onaylı aylık tahsilat değil; kapora yalnız teklife bağlı referansla sayılır.
    `tests/test_revenue.py` 3/3; ilgili 16 test, Ruff/mypy temiz; Chromium'da
    6 KPI, huni, kanal/teklif/aday tabloları doğrulandı, sayfa hatası 0.
  - `NICHE-UGC-01` bloker: Gemini Nano Banana promptları `PROMPTS.txt` içinde,
    kullanıcı görselleri bekleniyor; görsel üretimi yapılmadı.
  - Üretim dağıtımı bu turda yapılmadı; migration 0026 canlı veritabanında
    henüz uygulanmadı.

- 15 Aralık 2026 (WorkBuddy): **P1 dağıtıma hazır `9b3adf7`.**
  - `web/workforce.js`: çekmece yenileme yarışı düzeltildi; çekmece içine dokunma/odak
    sonrası 1,5–4 sn koruma, otomatik reload (`force`) etkilenmez. CI'daki
    "element was detached from the DOM" Hafıza sekmesi hatası hedefi.
  - `PARTNER-CASE-01` (5 test) ve `REVENUE-UI-01` (3 test) kodları commit'lendi;
    ilgili 16 test, Ruff temiz. Canlıda panel hâlâ `83a5eea`, migration `0025`.
  - Sıradaki: CI `49405118806` yeşilse onaylı ARM64 paketi Oracle'a kur,
    `alembic upgrade head` (0026), `/health` + Gelir sekmesi canlı doğrulaması.

- 16 Aralık 2026 (WorkBuddy): **Sosyal otomasyon + Yorum Asistanı canlı `98c9668`.**
  - `SOCIAL-STORY-01`: haftalık feed slotları `approved_at` dolu taslak olarak yazılıyor
    (onay beklemeden yayın); yeni günlük hikâye slotları (11:30 / 20:00 TSİ, 1080×1920 JPEG,
    `media_type=STORIES`) otomatik onaylı üretiliyor; `publish_step` caption'sız STORIES
    konteyneri gönderiyor; `normalize_asset` 9:16 kabul ediyor.
  - `SOCIAL-AI-IMG-01`: `backend/image_gen.py` Gemini görsel üretimi (anahtar yalnız
    `/app/.env` içinden, `gemini-3.1-flash-lite-image`); başarısızlıkta Pillow gradyanı,
    429'da 6 saat bekleme; AI görselde "YAPAY ZEKÂ GÖRSELİ" etiketi. Ücretsiz katman
    görsel kotası dolu (`429 RESOURCE_EXHAUSTED`) olduğu için 16/17 Ara hikâyeleri tasarım
    kartı olarak üretildi; kota açılınca ek kod gerekmeden AI görsele geçer.
  - `REVIEW-ASSIST-01`: site içi `/yorum-asistani` + `/api/review/{health,demo,generate,lead}`;
    `auto|claude|gemini|mock`, görünür "Demo modu", IP başına günlük 30 / genel 300 sınırı,
    4 TL paket, erken erişim formu CRM'e; Gemini birincil `gemini-3.5-flash-lite`, 503/429/
    zaman aşımında kısa tekrar + yedek `gemini-3.1-flash-lite` (32 sn bütçe).
  - `REVIEW-SEO-01`: `scripts/generate-seo.js` 10 sektör × 4 şablon = 40 statik SEO sayfası
    (`public/seo/yorum-asistani/`), sitemap + footer bağlantısı.
  - Doğrulama: `tests/test_image_gen.py` (7) + `tests/test_social_stories.py` (12) +
    `tests/test_social_auto.py` geçti, Ruff/mypy temiz; `npm run lint`, `tsc --noEmit`,
    `npm run build` temiz; `tests/browser_acceptance.py` (CI'da eski başlık ve kaldırılmış
    onay kutusu beklentileri güncellendi) ve `tests/review-browser.mjs` PASS (yerel + canlı).
  - Canlı: genel site `98c9668` healthy, `/api/review/health` provider gemini mode live,
    canlı üretim `mode=live` 3 cevap 2,4 sn, yedek modele geçiş geçici konteynerde doğrulandı;
    panel imajı/worker `98c9668` (CI `49869943143` onaylı ARM64), `/health` ok, worker
    `image_gen.load_config()` enabled True; `social_posts` id 16 (17 Ara 11:30) ve 17
    (17 Ara 20:00) STORIES onaylı, id 12 REELS 16 Ara 18:30 published.
  - Açık: Gemini görsel kotası (faturalandırma), canlı cevapların bazen 40 kelime altında
    kalması, bellek içi sayaçlar, 17 Ara ilk gerçek hikâye yayını ve ilk gerçek erken erişim talebi.

- 18 Aralık 2026 (WorkBuddy): **Satış hattı otomatik gönderimi açıldı, günlük sınır kaldırıldı (`438f245`).**
  - Patron önce "mailler otomatik gitsin" dedi: `sales_pipeline_state.auto_paused` temizlendi
    (neden: son 19 gönderimin 4'ü bounce, %21 > %20). İlk açılışta inbox'ın eski örnekle hattı
    yeniden duraklattığı görüldü; `check_auto_pause` artık yalnız `updated_at` sonrasındaki
    gönderimleri sayıyor (`test_resume_does_not_repause_on_stale_sample`).
  - Patron "kota olmasın, müşteri buldukça göndersin" dedi: `OUTREACH_DAILY_LIMIT=0` artık
    sınırsız (`outreach.daily_limit()` → `None`); `reserve_send`, `send_block`, `draft` (bekleyen
    taslak tavanı) ve panel metinleri buna göre güncellendi; compose varsayılanı 0, Oracle
    `production.env` içine `OUTREACH_DAILY_LIMIT=0` eklendi.
  - Yeni testler: `test_daily_limit_zero_is_unlimited`,
    `test_unlimited_daily_limit_has_no_pending_draft_cap`, `test_resume_does_not_repause_on_stale_sample`;
    Ruff/mypy temiz; CI `50347691140` yeşil; onaylı ARM64 `50350219049` Oracle'a kuruldu.
  - Canlı kanıt (18 Ara 20:47): imaj `438f245`, `/health` ok, worker `OUTREACH_DAILY_LIMIT=0`,
    `daily_limit None`, `check_auto_pause False`, durum `auto_paused=false auto_send=true kill=false`;
    40 onaylı e-posta taslağı hazır (bounce/opt-out/alıcısız 0); `send_block=outside_window`
    (pencere hafta içi 11:30–17:00 TSİ → ilk otomatik gönderim Pazartesi 21 Ara 11:30).
  - Koruma devam: 3–9 dk aralık, son 20 gönderimde bounce >%20 otomatik duraklatma + patrona mail.
- Faz 15 (ANIM-01) kısmi. Animasyon Stüdyosu departmanı eklendi: iki kanal
  (yabancı İngilizce seri, yerli oyun esinli Türkçe), Piper yerel TTS, 2D render
  motoru, patron onaylı gizli YouTube yüklemesi ve panel görünümü. Yerel Windows
  üzerinde gerçek Türkçe deneme videosu üretildi. Oracle stüdyo imajı ve YouTube
  OAuth bağlantısı bekliyor. Ayrıntı: STUDIO.md.
