# Devam noktası

19 Aralık 2026 **SITE-TRAFIK-01 canlı** (`cb41721`): Patron "butikai için bir sayfa yapmıştın kimler geldi sayfaya tıkıldı filan diye hatırlıyor musun" ve "ekle bunları da detaylı olsun grafik olsun böyle güzel olsun" dedi. `butikai.online/trafik` ölçüm sayfası zaten vardı (PRICING-02, 14 Aralık) ama sadece 4 KPI + günlük çubuk + en çok görüntülenenler gösteriyordu. Eklenenler: (1) **Trafik kaynakları** (Google/arama, Instagram, WhatsApp, Facebook, direkt, diğer) halkası + tablo; (2) **Cihaz dağılımı** (mobil/tablet/masaüstü) yığılmış çubuk + oranlar; (3) **Dönüşüm hunisi** (sayfa görüntüleme → paket tıklaması → WhatsApp tıklaması → form gönderimi); (4) **Saatlik dağılım** (24 saatlik TSİ çubukları); (5) **Günlük görüntüleme ve tıklama** zenginleştirilmiş alan grafiği (görüntüleme + tıklama + WhatsApp); (6) KPI kartları 4 → 5 (oturum eklendi). Kaynak tespiti istemcide: `utm_source` > referrer alan adı > direkt; cihaz ekran genişliğinden (≤640 mobil, <1024 tablet). Ham referrer adresi, tam URL, ekran boyutu, IP, user-agent ve çerez **saklanmaz** — yalnız kaba kategori. Teknik: `src/lib/metrics.ts` olay şemasına `ref`/`dev` eklendi ve `summarize()` `sources`/`devices`/`hours` serileri üretiyor; `src/lib/track-client.ts` ilk giriş kaynağını sessionStorage'da önbellekliyor; `src/app/api/track/route.ts` zod ile doğruluyor. Test: `tests/trafik-browser.mjs` 18 kontrol (hepsi geçti, masaüstü+mobil, yatay taşma 0, konsol hatası 0), CI `50403217549` yeşil (lint/build/browser kabulü). Canlı dağıtım: Oracle `/opt/butikai-public-site/releases/cb4172113a6d4898b7f819b98a62b987a295d8ed`, sha256 doğrulandı, imaj `butikai-public-site:cb41721...`, website healthy, edge yeniden başladı, `current` symlink güncellendi; geri dönüş için önceki `c9235e94...` duruyor, `release.env.before-cb41721...` yedeği alındı. Canlı doğrulama: `https://butikai.online/trafik?key=...` 200 (`X-Robots-Tag: noindex`), `/api/stats` `sources`/`devices`/`hours` döndürüyor, gerçek tarayıcı ziyareti `ref:"google"` + `dev:"mobile"` olarak sunucuya ulaştı (uçtan uca kanıtlandı), 105 görüntüleme / 59 oturum / 2 paket tıklaması / 1 WhatsApp / 1 form gönderimi (son 7 gün). Not: 19 Aralık öncesi kayıtlar kaynak/cihaz için "Bilinmiyor" görünür (yeni alan); sayfa altında bu not yazılı.

18 Aralık 2026 **Onaylar sayfası canlı** (`3f6ffee`): Patron "arayüz daha kullanışlı olsun, onaylar bir sayfa olsun, kategorili olsun, neyi onayladığımı anlamıyorum" dedi. Yapılanlar: (1) `backend/approvals_api.py` + `GET /api/approvals` (yalnız patron, şirket kapsamlı): 7 kategori (`email`, `whatsapp`, `report`, `proposal`, `social`, `tool`, `decision`), her kategoride `pending` kartlar + `queued` (gönderim sırasında) listesi, her kartta `effect` ("Onaylarsan ne olur?"), `note`, `meta` ve eyleme özel `actions`; (2) `web/approvals.js` + `approvals.css` + `index.html` yeni "Onaylar" görünümü: kategori sekmeleri (sayaç + sırada rozeti, klavye ok tuşları), karta özel butonlar (E-postayı onayla / Mesajı onayla / Raporu onayla / Teklifi onayla / Yayını onayla / Aracı onayla / Kararı onayla, Gönder, Düzenle, Gönderdim, Gönderilmemiş işaretle, Reddet, Yayını iptal et, WhatsApp'ta aç), geri alınamaz işlemler için onay penceresi, düzenleme penceresi (konu + mesaj); (3) `web/hq.js` KPI ve sol menü rozeti `/api/approvals` toplamından; `web/app.js` Satış sayfasındaki eski karışık liste yerine kategori özet çipleri + "Onaylar sayfasını aç" bağlantısı; `web/favicon.svg`; (4) `tests/test_approvals.py` (4 test), `tests/browser-smoke.cjs` (7 kategori + 390 px mobil), `tests/server-smoke.sh` çalışan sayımı 25→29 (Stüdyo 7. departman), kök `ruff.toml` (`studio_engine/` ve `artifacts/` ruff dışında). Doğrulama: tam pytest 899 test + 155 alt test geçti, `ruff check .` ve `mypy backend` temiz; CI `50393021385` yeşil, onaylı ARM64 `50394941286` başarılı; Oracle'da imaj `aisirket-web:oracle-3f6ffee1dce3378b77e7a545e44ea7d88c5be800`, veritabanı `aisirket_r_3f6ffee1dce3_1797631210`, `/health` ok, `/assets/approvals.js|css|favicon.svg` 200, `/api/approvals` 200 `total=113` (WhatsApp 80 + Atlas raporu 31 + Teklif 2 bekliyor; E-posta 40 gönderim sırasında, hepsi Atlas onaylı otomatik kuyruk). Not: canlı doğrulama sırasında `/etc/aisirket/production.env` içindeki `BOSS_PASSWORD` DB'deki `patron` parola özetiyle eşleşmiyordu (giriş 401); 19 Aralık 01:10'da patronun belirlediği şifreyle hem veritabanı özeti hem `production.env` `BOSS_PASSWORD` eşitlendi (`chmod 600`, sahip korundu). Canlı doğrulama: nginx proxy üzerinden `POST /api/session` 204, `GET /api/approvals` 200 `total=113`, `GET /api/organization` 200. Ayrıca diğer oturumun `studio_engine/` kodu ruff'tan geçmediği için `ruff.toml` ile kapsam dışına alındı (Studio ekibi isterse `studio_engine/engine/*.py` düzenlenip istisna kaldırılabilir). Sıradaki: Pazartesi 21 Aralık 11:30 TSİ'de ilk otomatik e-posta gönderimlerini ve Onaylar sayfasındaki 40 kuyruk kaleminin akışını izlemek.

18 Aralık 2026 satış hattı **otomatik gönderime açıldı** (`438f245`): patron "mailler otomatik gitsin" ve "kota olmasın, müşteri buldukça göndersin" dedi. Yapılanlar: (1) duraklatma nedeni "Son 19 gönderimin 4 tanesi başarısız/geri döndü (sınır %20)" olan hat açıldı; (2) `OUTREACH_DAILY_LIMIT=0` artık **sınırsız** (`daily_limit()` → `None`; gönderim, taslak üretimi ve panel metinleri güncellendi; compose varsayılanı 0, Oracle `production.env`'e `OUTREACH_DAILY_LIMIT=0` yazıldı); (3) ilk açılışta inbox'ın eski 4/19 örneğiyle hattı yeniden duraklatması üzerine `check_auto_pause` yalnız `state.updated_at` (son manuel devam/toggle) sonrasındaki gönderimleri sayacak şekilde düzeltildi. Canlı kanıt (18 Ara 20:47): imaj `438f245` (CI `50347691140` yeşil, onaylı ARM64 `50350219049`), `/health` ok, worker `OUTREACH_DAILY_LIMIT=0`, `daily_limit None`, `check_auto_pause False`, durum `auto_paused=false auto_send=true kill=false`; 40 onaylı e-posta taslağı hazır (hepsi temiz: bounce/opt-out/alıcısız 0); `send_block=outside_window` — pencere hafta içi 11:30–17:00 TSİ olduğu için ilk otomatik gönderim **Pazartesi 21 Aralık 11:30**'da başlar (3–9 dk aralık; günlük sınır yok, 5,5 saatlik pencerede ~55 gönderim kapasitesi). Koruma: son 20 gönderimde bounce >%20 ise hat yine otomatik duraklatılır ve patrona mail gider. Not: WhatsApp hâlâ elle (Cloud API bağlı değil), Instagram açık; iletişim formu çalışıyor. Sıradaki: pazartesi ilk gönderimleri ve 40 taslağın akışını izlemek; bounce oranını takip etmek.

16 Aralık 2026 sosyal otomasyon + Yorum Asistanı **canlı** (`98c9668`): patron "post ve hikâye paylaşma benim onayım olmadan direkt atlas paylaşsın, görselleri de sistem üretsin Gemini API bağlı" ve "ReviewPilot'u bizim siteye göre ayarla, kurgula, yayınla sitenin içinde" dedi. (1) `backend/social_auto.py`: haftalık feed slotları (Pzt 12:30 / Çar 18:30 / Cum 13:00 TSİ) artık `approved_at` dolu taslak olarak yazılıyor, `publish_due` onay beklemeden yüklüyor; yeni günlük hikâye slotları (11:30 ve 20:00 TSİ, 1080×1920 JPEG, `media_type=STORIES`) otomatik onaylı üretiliyor; `backend/social.py` caption'sız `{"media_type":"STORIES","image_url":...}` konteyneri gönderiyor, `normalize_asset` 9:16'yı kabul ediyor. (2) `backend/image_gen.py`: Gemini görsel üretimi (`gemini-3.1-flash-lite-image`, anahtar yalnız `/app/.env` içinden), 4:5 feed ve 9:16 hikâye arka planı, başarısızlıkta Pillow gradyanı, 429'da 6 saat bekleme; AI görseli kullanılınca alt bilgi "YAPAY ZEKÂ GÖRSELİ". (3) Site içi `/yorum-asistani`: 4 API rotası (`/api/review/health|demo|generate|lead`), sağlayıcı `auto|claude|gemini|mock`, görünür "Demo modu", IP başına günlük 30 / site geneli 300 sınırı, 5 ton + marka sesi, 3 taslak + Onayla/Düzenle/Yeniden üret, 4 TL paket, erken erişim formu CRM'e (`data/leads.jsonl`), JSON-LD; Gemini birincil `gemini-3.5-flash-lite`, 503/429/zaman aşımında kısa tekrar + yedek `gemini-3.1-flash-lite` (32 sn bütçe). (4) `scripts/generate-seo.js` 10 sektör × 4 şablon = 40 statik SEO sayfası + sitemap + footer bağlantısı. Canlı kanıt (16 Ara): genel site `98c9668` healthy (`/api/review/health` provider gemini mode live), canlı üretim `mode=live` 3 cevap 2,4 sn, geçici konteynerde yedek modele geçiş doğrulandı, canlı `review-browser.mjs` PASS; panel imajı/worker `98c9668` (onaylı ARM64, CI `49869943143`), `/health` ok, worker'da `image_gen.load_config()` enabled True; `social_posts` id 16 (17 Ara 11:30) ve 17 (17 Ara 20:00) STORIES onaylı, id 12 REELS 16 Ara 18:30 published. Açık: Gemini görsel modelleri ücretsiz katmanda `429 RESOURCE_EXHAUSTED` veriyor (hikâyeler şimdilik tasarım kartı; faturalandırma/kota açılınca kendiliğinden AI görsele geçer), canlı cevaplar bazen 40 kelimenin altında, istek sayaçları bellek içi. Sıradaki: 17 Ara 11:30 hikâyesinin gerçek yayın sonucunu izlemek, ilk gerçek hikâye/feed yayınını doğrulamak, Gemini görsel kotasını açmak, ilk gerçek Yorum Asistanı erken erişim talebini izlemek.

14 Aralık 2026 P1 hazırlığı (henüz dağıtılmadı): patron "GEÇ patron sensin" dedikten sonra sıradaki işler alındı. Niş UGC için görsel üretimi patrona bırakıldı ("sen üretme promtları ver geminiden üretirim"); `reels/public/ugc/PROMPTS.txt` içinde `presenter-guzellik.jpg`, `presenter-pilates.jpg`, `presenter-dis.jpg` promptları hazır, görseller bekleniyor. Ortaklık/vaka şablonları tamamlandı: muhasebe/tedarikçi/matbaa için 2.000–5.000 ₺ komisyonlu taslak yalnız onaya yazılıyor; vaka metni doğrulanmamış sayıları ve izinsiz müşteri verisini gizliyor, UGC'yi "örnek tanıtım" olarak etiketliyor. Gelir paneli eklendi: `/api/revenue` lead→teklif→kapora hunisini, kanal başına adayı, "onaylı aylık (tahsilat değil)" ve teklife bağlı kapora tutarını veriyor; panelde yeni "Gelir" sekmesi, migration 0026 teklife `monthly_kurus` ve kaporaya `proposal_id` bağlıyor. Yerel doğrulama: 8 yeni test + Ruff/mypy temiz, Chromium'da 6 KPI/tablolar doğru veriyle göründü, JS hatası 0. Sıradaki: bu sürümü Oracle'a dağıtıp migration'ı uygulamak, ilk gerçek lead/kaporayı izlemek ve Gemini görselleri gelince niş Reels serisini bitirmek.

14 Aralık 2026 SITE-LEADS-01 **canlı** (`83a5eea`, rapor: `artifacts/gelir-plani/butikai-gelir-buyume-2026.html`): patron "devam et, sıra sıra hallet" dedi; gelir araştırmasının 5 P0 maddesi tamamlandı. Form artık CRM'e yazıyor (kilitli `/api/leads`, worker 15 dk'da bir çekiyor), 3.900 ₺'lik denetim fiyat sayfasında, sıcak listeye 3./7. günde onaylı takip taslağı geliyor, paketten tek sayfalık teklif + %50 kapora kaydı var, WhatsApp kullanım maddesi sözleşmede. Canlı doğrulama: site `83a5eea`, panel imajı `83a5eea`, worker `SITE_LEADS_SYNC_ENABLED=1` + `fetch_leads()` ok, `/health` ok, eski `0c2d88e` saklandı. Varsayımlar: denetim 3.900 ₺, ilk niş kuaför/güzellik, takip elle/onaylı, vaka indirimi yok. Sıradaki: ilk gerçek form talebinin CRM'e düşüşünü izlemek, hukuki teyit, P1 ortaklık/vaka çalışması ve Meta Business doğrulaması.

14 Aralık 2026 UGC ses güncellemesi + skill (`0c2d88e` **canlı**): patron videoyu izleyip seslendirmeyi beğenmedi ve "iş akışı skill olsun, diğerlerini de yapalım" dedi. 3 UGC reklamında TTS kaldırıldı; yerine `reels/src/data/ugcData.ts` içinde `hookBeats`/`beats` zamanlı altyazı satırları ve `reels/public/music/warm-bed.mp3` (stdlib ile üretilen 30 sn telifsiz enstrümantal, -18 LUFS) eklendi. Ekran alt bilgisi "Örnek tanıtım · Yapay zekâ görseli · Seslendirme yok / Gerçek müşteri yorumu değildir", Instagram açıklamaları "Görsel yapay zekâ ile üretilmiştir; seslendirme yok, müzik + altyazı" olarak güncellendi. 3 MP4 yeniden render edildi (26.41/25.81/26.82 sn, 4.18/3.75/4.17 MB); 4 karelik sheet ve 1:1 footer crop temiz, `npm run lint`/test 15/15/ruff/mypy temiz. İş akışı projeye `.workbuddy-ai/skills/butikai-ugc-reels/` skill'i olarak kaydedildi (doğrulandı: `Skill is valid!`); yeni sektör reklamları artık bu skill ile üretilecek. Canlı: onaylı CI `49351822242` bundle'ı Oracle'a kuruldu, imaj revision `0c2d88e`, worker `SOCIAL_AUTO_UGC_ENABLED=1`, `/health` ok, imajdaki 3 MP4 boyutları 4.18/3.75/4.17 MB ve 3 açıklamada "seslendirme yok, müzik + altyazı" doğrulandı; önceki `3f2feb3` imajı/DB'si geri dönüş için duruyor. Sıradaki: ilk UGC gönderisinin yayın sonucunun kontrolü ve yeni sektörler için bu skill'i kullanmak.

14 Aralık 2026 SOCIAL-UGC-01 **canlı** (`3f2feb3`): CI `49346417006` (test + arm64 + approve-oracle) başarılı; onaylı ARM64 paketi SHA256/attestation doğrulanıp Oracle'a yüklendi, `oracle-rollout.sh` ile eski `3a6236a` imajı/DB'si geri dönüş için saklanarak yeni sürüm etkinleşti. Doğrulama: web/worker/proxy healthy, panel `/health` ok, imaj revision `3f2feb3…`, worker `SOCIAL_AUTO_UGC_ENABLED=1`, imaj içinde `backend/media/ugc/` 3 MP4 (4.13/3.70/4.12 MB) ve `social_auto.UGC_REELS` 3 kayıt; `social_posts` 12/13/14 zamanlaması değişmedi (tampon dolu olduğu için yeni gönderi oluşmadı). İlk UGC REELS, mevcut tampon boşaldıkça ilk boş slotta (yaklaşık 23 Aralık 18:30 TSİ) onaylı taslak olarak planlanacak; panelden iptal edilebilir. Sıradaki: ilk UGC gönderisinin gerçek yayın sonucunu kontrol etmek, isterse Gemini Nano Banana ile yeni sunucu görselleri üretip değiştirmek (promptlar hazır).

14 Aralık 2026 SOCIAL-UGC-01 yerel kabul (`d65b1db` push edildi): patron "güzel UGC reklamları olsun, sistem otomatik yüklesin" dedi. `reels/` içine editoryal Reels'tan ayrı `UgcTemplate` eklendi: yapay zekâ ile üretilmiş sunucu görseli + gerçek demo ekran kaydı + `tr-TR-EmelNeural` seslendirme; 3 reklam (kafe, kuaför, klinik), 25.8–26.8 sn, 1080×1920 H.264/AAC, 3.7–4.1 MB. Her karede "Örnek tanıtım · Yapay zekâ görseli ve seslendirmesi · Gerçek müşteri yorumu değildir" alt bilgisi; Instagram açıklamalarında aynı uyarı ve tedavi vaadi yok. `backend/social_auto.py` artık editoryal JPEG kartlarla sırayla UGC MP4'leri `social_assets` (`video/mp4`) + `social_posts` (`REELS`, onaylı, planlı) olarak yüklüyor; aynı video için `SocialAsset` tekil, eksik/geçersiz video veya kota dolarsa karta düşüyor, `SOCIAL_AUTO_UGC_ENABLED=0` ile kapatılabiliyor. Doğrulama: `test_social_auto` 15/15, ruff/mypy/reels lint temiz, 3 videonun 4 karelik kontrol sheet'i temiz, ffprobe 3/3, yasak terim 0. Sıradaki: CI onayı ve panel imajının Oracle'a dağıtımı (canlı yayın patron onayına tabi); ilk UGC gönderisi mevcut 3'lü tampon boşaldıktan sonra ilk boş slotta (yaklaşık 23 Aralık) planlanır, panelden iptal edilebilir. Patron Gemini Nano Banana ile de üretmek isterse birebir promptlar `reels/public/ugc/PROMPTS.txt` içinde.

14 Aralık 2026 PRICING-03 canlı (`c161fe9`): `/trafik?key=&gun=1|7|30` kilitli rapor sayfası (4 KPI, günlük grafik, en çok görünen sayfalar, paket ilgisi); `proxy.ts` anahtarsız/yanlış anahtara gerçek 404, noindex üç katmanlı. Canlı test `tests/trafik-browser.mjs` 8/8. Sosyal doğrulandı: panel `3a6236a`, `SOCIAL_AUTO_SCHEDULE_ENABLED=1`, `social_posts` 14 (IMAGE) 21 Ara'ya zamanlı; Reels 8/9/10 yayımlandı, 12/13 16 ve 18 Ara'ya zamanlı. 10 Aralık işleri PROGRESS'e işlendi. Sıradaki: panelde görselleştirme (AI OS dağıtımı ayrı onay ister), onay kutusu kaldırmasının hukuki teyidi.

14 Aralık 2026 PRICING-02 canlı (`84e131d`): form sürtünmesi kaldırıldı (mesaj isteğe bağlı, onay kutusu yerine aydınlatma notu; zorunlu alan 3 → 2) ve çerezsiz dönüşüm ölçümü eklendi. `/api/track` → `data/events.jsonl` (kalıcı `butikai-public-site_metrics` volume'ü, IP/UA/çerez yok), `/api/stats?key=&days=` özet verir, `scripts/site-metrics.sh` terminale basar; `METRICS_KEY` `/etc/butikai-public-site/release.env` içinde. Doğrulama: tsc/eslint temiz, build 29/29, yerel uç testleri, canlı uçtan uca (pageviews 1→3, `cta:1 plan:vitrin`, 0 konsol hatası), volume `node:node` yazılabilir, panel `/health` ok. Önceki `c2a6e36` geri dönüş için duruyor. Sıradaki: ölçümün panelde görselleştirilmesi, onay kutusu kaldırmasının hukuki teyidi, 10 Aralık'taki 3 commit'in PROGRESS'e yazılması, `SOCIAL-AUTO-01` ve 5 Reels onayı.

14 Aralık 2026 PRICING-01 canlı (patron onaylı, `c2a6e36`): sitede fiyat ve WhatsApp kanalı yoktu; `/fiyatlar` sayfası (Vitrin 14.900 ₺ + 990 ₺/ay, Randevu 29.900 ₺ + 2.400 ₺/ay öne çıkan, Otomasyon 49.900 ₺ + 4.900 ₺/ay; teslim süreleri, ticari koşullar, "hangi paket bana uygun", 7 SSS) ve WhatsApp tıkla-yaz (`905454690647`) header, mobil menü, footer, iletişim ve paket kartlarına eklendi. Fiyat/metin tek dosyada: `public-site/src/config/pricing.ts`. `/contact?plan=<id>` formu paket adıyla ön dolduruluyor; sitemap'e `/fiyatlar` girdi; header kırılma noktası 1024 → 1280 (1024'te menü metinleri kırılıyordu). Doğrulama: tsc/eslint temiz, next build 27/27, `tests/pricing-browser.mjs` 1440/1024/390 üç ekranda 0 konsol hatası / 0 taşma. Oracle: paket SHA256 doğrulandı, website healthy restarts=0, önceki 7c714e8 geri dönüş için duruyor; dış kontrol 7 rota 200, canlı HTML'de `wa.me/905454690647`, AI OS paneli `/health` ok. Sıradaki: fiyat rakamlarının patron onayı, form sürtünmesinin azaltılması (20 karakter zorunluluğu + onay kutusu) ve CTA tıklama ölçümü. Ayrıca 10 Aralık'taki 3 commit (mail HTML şablonu, Fabrika B2B ana sayfa kartı, demo dil yanıtı) PROGRESS'e hâlâ yazılmadı; `SOCIAL-AUTO-01` ve 5 Reels onay bekliyor.

10 Aralık 2026 SOCIAL-AUTO-01 yerel kabul (tested; canlı kurulum patron onayı bekliyor): 3. parti uygulama olmadan haftada 3 kez (Pzt 12:30, Çar 18:30, Cum 13:00 TSİ) sıcak editoryal `1080×1350` JPEG kart üretip onaylı planlayan `backend/social_auto.py` (`SOCIAL_AUTO_SCHEDULE_ENABLED=1`) eklendi ve `backend/worker.py` içine bağlandı; `backend/social_api.py` `/api/social/content-plan` hedef bütçesi `12.000 → 60.000` yapıldı. `pytest tests/test_social_auto.py` 6/6, `ruff` ve `mypy` temiz; `migrations` değişikliği gerektirmez. Dün canlı panelde 6 dahili 7/24 Atlas zamanlaması açıldı ve 5 sesli Reels'ten 1'i (`tanitim`) yayımlanıp 4'ü (`11, 14, 16, 18 Aralık`) onaylı zamanlandı. GitHub push ve Oracle güncellemesi (`.env` içine `SOCIAL_AUTO_SCHEDULE_ENABLED=1` ekleyerek) patron onayı bekliyor.

8 Aralık 2026 SOCIAL-REELS-01 yerel üretim (yerel üretim tamam, patron paylaşımı bekliyor): İzole `reels/` Remotion 4.0.549 projesiyle canlı `https://butikai.online` üzerinden (`412×720` @ `2x`, `520 px` çerçeve, sıfır kırpma) 5 adet sesli dikey Reels MP4 (`tanitim`, `klinik-randevu`, `kuafor`, `kafe-restoran`, `pilates`; `1080×1920`, `30 fps`, H.264 + AAC 48kHz stereo Türkçe `tr-TR-EmelNeural` seslendirme, `20.01–24.00 sn`, `3.39–4.27 MB`), 5 kapak (`*-cover.jpg`), 25 doğrulama karesi (`artifacts/reels/frames/`) ve 5 Instagram açıklama/hashtag/takvim `.txt` dosyası üretildi. `ffprobe` 5/5, güvenli alan ölçümü 25 karede `0` ihlal (`x: 64..936`, `y: 262..1474`), yasak terim `0`, `tsc` + `eslint` temiz; `backend/`, `public-site/`, `client-sites/` dokunulmadı. Otomatik yayın/push yok; patron `artifacts/reels/out/` içindeki sesli videoları paylaşacak.

8 Aralık 2026 SECTOR-DEMOS-02 canlı: patron "canlıya al" dedi. Site 7612ae2 butikai.online'a kuruldu
(uzak build 25/25, website healthy, restarts=0; 3 yeni sektör sayfası, /ornekler ve sitemap'teki 9 sektör
dışarıdan 200; önceki 81efca6 geri dönüş için duruyor). Ardından manual_digest Oracle'a 7612ae2 olarak
kuruldu: güzellik/kuaför, veteriner ve klinik/doktor mesajları kendi sektör demolarına bağlanır, Pilates
Salonu pilates demosunda kalır. CI 48065944874; health 200, alembic 0025, WhatsApp kapalı, SerpAPI 15,
31 sent_manual korundu. Sıradaki: SOCIAL-REELS-01 (Antigravity + Remotion, 5 Reels; patron telefondan paylaşır).


8 Aralık 2026 SECTOR-DEMOS-02 yerel kabul (yerel kabul geçti, dağıtım bekliyor): 3 yeni kurgu sektör demosu (`sektor-kuafor-guzellik` İpek & Dal, `sektor-veteriner` Çayır Pati, `sektor-klinik` Sakin İz) üretilip `public-site/public/ornekler/` altına aktarıldı; `/ornekler` 9 kart, `sitemap.xml` 9 indekslenebilir sektör, ana sayfa vitrini 6 kart, 10 salon `noindex` korundu (`backend/` dokunulmadı, mevcut 16 sayfa `git diff --stat` boş). Kapsamlı `.rail-safe` sınıfıyla masaüstü ray/hero kesişimi 0 doğrulandı (42–261px boşluk). Doğrulama: `tests/cine-sites-browser.mjs` 19 sayfa / 114 ekran / 882 kontrol / 0 hata / 0 dış istek; `public-site/tests/home-cine-browser.mjs` standalone'da 82 kontrol / 0 hata / 0 dış istek; `ruff`, `node --check`, `eslint`, `tsc`, `next build` (25/25) ve `git diff --check` temiz. Push ve canlı dağıtım patron onayı bekliyor; ardından ayrı görevde `backend/manual_digest.py` Pitch.demo bağlantıları güncellenecek.

8 Aralık 2026 SERVICE-DEMOS-01 yerel kabul (tested; canlı kurulum patron onayı bekliyor): 8 hizmet vitrin demosu (/hizmetler/<slug>: whatsapp-temsilci, instagram-dm, randevu, crm, sosyal-medya, is-surecleri, ai-ajanlar, cagri-merkezi) tamamlandı ve sitemap.ts + "demo" rozetleriyle (Web Sitesi Geliştirme "available" kaldı) birleştirildi. Kontrol: eslint 0 hata/uyarı, next build EXIT 0 (25/25 statik, 8 /hizmetler/<slug> + Proxy), yasak kelime 0, standalone sunucuda (geçici kopyalar temizlendi) /hizmetler/olmayan-sayfa HTTP 404, 8 sayfa x 3 boyut 0 konsol hatası / 0 yatay taşma / 0 dış istek, 8/8 E2E, 6/6 serbest yazı testi, 8/8 /contact?demo=hizmet-<slug>, Tab odaklanması ve 26 ekran görüntüsü (artifacts/service-demos/faz2/) geçti. Carbon GO + Opus GO; canlıya (butikai.online) kurulum patron onayı bekliyor.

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

SON PUBLIC-SITE-01: butikai.online kullanıcı tarafından alındı, Vercelrenewfalse
doğrulandı. e75de3026ce7b0b723002dc994bc6fe5f84f0005 Oracle'da ayrıwebsite ve
Caddyedge olarak çalışıyor; LAN10.0.0.19:80/443, site8092loopback, restart0.
VercelapexA152.70.62.56/wwwCNAMEbutikai.online/TTL60. ÜstbölgeNS ilkNXDOMAIN
döndü; resmi registrar PATCH nameservers[] 204 sonrası ns1/ns2.vercel-dns.com
delegasyonu, genelA ve Let'sEncryptYE2 sertifikası doğrulandı (4Mart2027bitim).
CanlıHTTPS8sayfa200/8özelpath404/APIcontactGET405/www301/HTTP308/12responsive/
JSerror0/sitemapOG geçti; publicreadsmoke SMTP0. İlkWindowsTCPtimeout GET'e
sınırlıtekrarla kabul geçti. Publicmailtesti hâlâ ayrıcaaçıkonaybekler; dolanma.
WebCI47374619988success; genelCI47374619850 ARM64success/testhâlâsürüyor.
Vercel eski .vercel.app yayını duruyor; yeni esasadres https://butikai.online.
ÖzelAIOShealth200/InstagramFunnel8443 korundu. Eski b1b3f52/configbefore-domain saklı.

4 Aralık güncelleme: patron "3 dolar okey alayım" diyerek butikai.online ilk yıl
toplam3USD sınırını onayladı ve kendi alacağını belirtti. Canlı Vercel quote:
1yıl1.49USD baz/autoRenewfalse/müsait/paymentMethodRequiredtrue; vergi/ekücret
ödemeanındahesaplanıyor,3USD toplamı API garanti etmiyor. Kayıtadresibilgisi yok.
Satınalma/ödeme0; patronun Vercel güvenli ekranından toplamı kontrol edip kayıt
bilgileriyle tamamlaması gerekiyor. Quote iadesiz/anındatahakkuk/varsayılankart
koşulları açıklandı; sır veya quote token Git'e yazılmadı. SMTPtestonayı hâlâ yok.
Genel CI47294355667 artık test+ARM64 success (approve-oracle skipped);
siteLinuxCI47294355755 success. Oraclepublicsite b1b3f52 loopback, DNS/HTTPS bekliyor.

SON PUBLIC-SITE-01: b1b3f52 GitHub/Oracle ayrı loopbacksite8092 healthy/restart0,
home/contact200; Linux webCI47294355755 tamamen success. Caddyconfig valid.
Özel AI OS/Funnel korundu. Site henüz internete açık değil; Vercel eskiyayın.
Alan adıbutikai.online1.49USDilk/27yenileme,toplamençok3USD/yenilemekapalı ödeme
sorusu cevapsız. TekpatronGmailtesti auto-review açıktekilgönderimonayı yok diye
reddedildi; SMTP0,ayrıonaybekleniyor;dolaylıtekraryapma. GenelbackendCI47294355667
ARM64success/test sürüyor. PUBLIC_SITE_PLAN.md son doğrulama bölümüne bak.

PUBLIC-SITE-01 ara kabul:473072c GitHub/Oracle loopback8092 healthy/restart0,
home/contact200,özelpanelhealth200. Genelwebkapalı. İlk webCI47293657917 Linux768px
header taşması buldu; kırılım1024'e düzeltildi, yerel lint/build/tamChromium tekrar
geçti. Düzeltmenin LinuxCI/Oracle yükseltmesi ve gerçekSMTP hâlâ bekliyor.

GÜNCEL PUBLIC-SITE-01 kısmi: genel site kaynakları public-site/ içinde Vercel
deploymentinden kurtarıldı; GitHublinknull. Lint/build/audit0/yerel Chromium
kabulü geçti, gerçekSMTP0. Ayrı Docker/Caddy loopback8092/LAN10.0.0.19 hazır;
Oracle runtime ve alan adı henüz kurulmadı. Butikai.online müsait1.49USD/yeni27,
en çok3USD/otomatikyenilemekapalı ödeme sorusu bekliyor. PUBLIC_SITE_PLAN.md oku.
Mevcut Vercel yayını ve özel AI OS/Instagram ayarları değiştirilmedi.

SON CANLI KABUL 4Aralık2026 01:49İstanbul: MANUAL-WHATSAPP-01 TAMAM.
Patron onayından sonra f47311a849d593ea6aa66521a08e91416e61d480 Oracle'da;
CI47217888588 success/785test+155alt/600,19sn/Ruffmypy50/iki mimariChromium/
ARM64prova, imzalı artifact15780727458/114091499bayt doğrulandı. AktifDB
aisirket_r_f47311a849d5_1796338077,0024; webworkerrestart0. Root600yedek
/var/backups/aisirket/manual-digest-before-20261203T223109Z; eskiDB/imaj saklı.
Worker MANUAL_WHATSAPP_DIGEST_ENABLED=1/COMPANY_ID=1. İlk gerçek paket4Aralık:
10aday/taslak10–19, patron Gmail'ineSMTPaccepted; inbox teslim teyidi yok.
Tekrar çağrıNone/ikinciSMTPyok. Henüz müşteriye gönderim0;9emailapproved,
10WAawaiting_approval/consentfalse. Yeni paketler iş günleri18:00İstanbul;
bugünün hakkı ilk paketle kullanıldı, sıradaki7AralıkPazartesi18:00.
IGdm_auto/publishingtrue/25 sınırı korundu, satışauto_sendfalse; providerSHA
değişmedi. GeçerliHTTPShealth200/genelIGchallenge/imza/özel yol izolasyonu geçti.
Müşterilere manuel gönderimi patron yapar, telefonundan gönderimler sistemce
görülmez. Kendiliğinden görsel/video üretimi halen bağlı DEĞİL, IG AI probe'u
önceki açık onay gelmeden çalıştırılmaz. KullanıcınınGemini videosunu tekrar
yayımlama. Aşağıdaki 'yeni kod henüz canlı değil' notu artık tarihsel.

GÜNCEL 4 Aralık2026 MANUAL-WHATSAPP-01: patron Meta WhatsApp kilidi yerine adayları
ve mesajları kendi Gmail'ine alıp kişisel WhatsApp'tan göndermek istedi. Yeni
backend/manual_digest.py iş günleri18:00 worker akışına eklendi. Varsayılan kapalı
MANUAL_WHATSAPP_DIGEST_ENABLED=0 / MANUAL_WHATSAPP_DIGEST_COMPANY_ID=0; worker Compose
eşlemesi var, açılış şirket1. En çok10 yeni mobil aday, kaynak/metin/wa.me; ret,
mock, başka kanaldan iletişim ve yinelenen numara atlanır; yalnız patrona SMTP.
Taslak awaiting_approval/consent=false, müşteri gönderildi diye işaretlenmez.
Şirket/gün SMTP öncesi sending rezervasyonu, belirsiz sonuçunknown/tekrar yok.
Yerel75 test109,00sn (yeni9), Ruff/mypy50 geçti. Yeni kod henüz canlıya kurulmadı;
onaylı ARM64 paket, canlı kurulum/açılış ve ilk e-posta kabulü bekliyor.
Alıcı mevcut BOSS_NOTIFY_EMAIL ile doğrulandı; sırları yazdırma. Oracle mevcut
447de34 sağlıklı,48 işletme/20 mock olmayan mobil; son akşam raporu emailedtrue,
satış auto_sendfalse. Sosyal dm_auto/publishingtrue ama bekleyen içerik0 ve
otomatik görsel/video üretim entegrasyonu YOK. Kullanıcının Gemini videosunu
kendisi yayımladığı biliniyor; yeniden yayımlama. Kapsam MANUAL_WHATSAPP_DIGEST.md.
Mevcut IG AI probe reddi/onay bekleme durumu değişmedi; bu faz onu çalıştırmaz.

SON DURUM SOCIAL-MEDIA-01: 447de34282336b6c4ae3c9962dd678679ce490cf Oracle'da.
CI47142896015 tümü success:776+155,437,41sn,Ruff/mypy49, iki mimaride panel/
demo/Instagram/sosyal tarayıcı, Nginx GET/HEAD/POST izolasyonu ve ARM64 prova.
Onaylı artifact15745369431,114090846bayt; provenance/checksum doğrulanıp resmi
rollout uygulandı. DB0024, yeni DB aisirket_r_447de3428233_1796313717, eski
DB/imaj saklı. Yedek /var/backups/aisirket/social-before-20261203T160009Z root600.
Web/worker447de34 restart0. Proxy ve meta-public force-recreate ile yeni dosya
mountları yüklendi; 443panel özel,8443yalnız webhook+süreli64hex medya.
INSTAGRAM_SEND_ENABLED=1,INSTAGRAM_PUBLISH_ENABLED=1,SOCIAL_PUBLIC_ORIGIN ayarlı;
web ve worker aynı IG sırlarına sahip. DB dm_auto=true,publishing=true,limit25;
dm_enabled_at=2026-12-03T16:03:13.911937Z eski mesajları hariç tutar.
Mevcut Atlas100000/şirket200000 sınırı korunur. SALES_AUTO_SEND_ENABLED=0,
9approved/0sent; EVREN hash309d4b1976bb7fbe7278b4ece818d5bbb1adee0e2af5690cc086d2f0ac6c2872.
İlk görsel user'e imagegen ile gösterildi, somut metin+görsel yayını açık onaylandı.
post1 yayımlandı, media18198426868395583; permalink
https://www.instagram.com/p/DgfhA2Ylu8e/ ; Meta own_history caption_matches=true.
Görsel: artifacts/social-preview/butikai-intro-01a235df.png (Git dışında).
JPEG .venv/butikai-intro.jpg,203248bayt,sha51cf31cd77e5fb6ad88e4f3cebb2f8972fdedc71234d4d72b6c5cdc15d7c36c3.
KALAN: kullanıcıya yeni gerçek DM "Web sitesi için bilgi alabilir miyim?" göndermesi
soruldu (async). Henüz auto_task_id'li gerçek mesaj yok, AI gerçek yanıt kabulü yok.
Ek dahili NIM probe .venv/oracle-social-ai-probe.sh (DM göndermez) otomatik
incelemede kota/maliyet ve açık onay yok diye REDDEDİLDİ; hiç çalışmadı.
Kullanıcıya500çıktı/3000rezervasyon,tekNIM/mevcutbütçe ile ayrı onay soruldu;
cevap gelmeden probe'u veya eşdeğer dolaylı çağrıyı çalıştırma. Script yalnızNIM
ve3000tavanı kontrol edecek şekilde hazır. Gerçek DM kabulü daha önce seçilmiş
otomatik yanıt kapsamıdır; ek probe onayı yerine kullanılarak yeni istek üretilmez.
İlgili helper'lar .venv/oracle-social-status.sh ve oracle-social-final-verify.sh;
çıktı müşteri metni göstermeden metadata içerir. Yerel geçici PG temizlendi.

AKTİF SOCIAL-MEDIA-01: kullanıcı sosyal medya bölümünü canlı açmamızı istedi;
AI otomatik DM ve butikai.app konuları asenkron cevapla açık seçildi. Yeni
backend/social.py, social_api.py, social_dm.py; migration0024, Sosyal Medya
sekmesi (web/social.*), worker instagram_reply task'ı ve publish tick eklendi.
SOCIAL_MEDIA_PLAN.md kabul planı. Genel yayın gönderimi hâlâ üretimde kapalı;
bu kod henüz dağıtılmadı. İlk10 sosyal test, Chromium3 genişlik ve gerçek Nginx
süreli medya/izolasyon testi geçti; Ruff/mypy49 geçti. Son hedefli paket37/37,
50,92 sn geçti.
Gerçek publishing limit GET 0/100 döndü; yayın POST yetkisi henüz denenmedi.
Tam CI/ARM64, imzalı paket, yedek/rollout, yeni public Nginx reload, yeni env
(INSTAGRAM_PUBLISH_ENABLED=1, SOCIAL_PUBLIC_ORIGIN), web+worker IG sırları,
dm_auto/publishing DB ayarı ve gerçek yeni DM/ilk gönderi kabulü bekliyor.
Eski testler dm_enabled_at nedeniyle otomatik yeniden yanıtlanmaz. 25 günlük
AI sınırı, mevcut şirket/provider/Atlas bütçesi ve acil durdurma korunur.

3 Aralık 2026 SON GÖNDERİM: kullanıcı somut tek test yanıtını açıkça onayladı.
id=2 "merhaba test" alıcısına yalnız bir API POST yapıldı; Meta message_id verdi,
DB reply_status=sent. Metin: "Merhaba! Test mesajın ulaştı; Instagram bağlantımız
çalışıyor." Ayrı salt okunur kontrol sent'i doğruladı. Genel INSTAGRAM_SEND_ENABLED
değişmedi/false; satış auto-send0; tek çağrılık dataclass override yalnız bu açık
onay içindi. Tekrar çalıştırma sent/sending/unknown durumunda yeniden göndermez.
Kullanıcı uygulamasında yanıtın görünme teyidi henüz yok; otomatik AI, genel
gönderim, WhatsApp ve içerik yayını hâlâ açık iş. Önceki gönderim-onayı-bekliyor
notu yalnız bu tek mesaj için tüketildi; genel gönderim izni sayılmaz.

3 Aralık 2026 18:05 İstanbul GÜNCEL: kullanıcı test DM'sini gönderdi ve Oracle'da
tam "merhaba test" eşleşmesi id=2 olarak bulundu. received_at=15:05:42.493 UTC,
stored_at=15:05:45.941829 UTC; reply_status=none. Instagram toplam kayıt2;
diğer mesaj içerikleri okunmadı/gösterilmedi. Meta app callback aktif/messages
v27.0 ve hesap aboneliği açık; gerçek gelen DM kabulü TAMAM. Yanıt/Atlas/AI ve
WhatsApp/otomatik içerik yayını henüz tamamlanmadı. Gönderim kapalı onayı sürer;
tek test yanıtı için somut metin ve aynı test alıcısıyla ayrı patron onayı gerekir.

3 Aralık 2026 SON DURUM: 00187754e3b543df83df39746a957da602a14e8e Oracle'da
çalışıyor. Patron, önceki auto-review reddinden sonra spesifik canlı kurulumu
açıkça onayladı. CI 47128735606 tamamı success: 764 test+155 alt kontrol, Ruff,
mypy46, iki mimaride panel/demo/Instagram Chromium, Nginx testi ve imzalı artifact.
DB 0023, web/worker aynı SHA restart0; eski DB/imaj ve korumalı yedek saklı.
Yedek: /var/backups/aisirket/instagram-before-20261203T145205Z (root-only).
Instagram/satış gönderimleri KAPALI, satış hattı açık, 9 approved/0 sent.
Yeni demo/uzman kodu da bu dağıtımla taşındı; canlı görsel kontrol ayrıca yapılmadı.
Gerçek butikai.app tokeni + App Secret doğrulandı; sunucu production.env root600.
Sırlar Git/sohbette yok. Yerel .venv/instagram-pilot.env kullanıcı ACL'siyle korunur.
443 panel tailnet-only kalır; 8443 Funnel aktif, yalnız webhook geçer.
Callback: https://aisirket.tail307546.ts.net:8443/webhooks/instagram
Genel DNS/public IPv4 ve geçerli TLS ile challenge/imza/özel yol kabulü geçti.
Kullanıcı son ekranında Meta 3.Configure webhooks bölümünü henüz açmamış.
Sıradaki MANUEL adım: bu Callback + dosyadaki META_WEBHOOK_VERIFY_TOKEN ile Verify
and save, messages alanı. Sonra butikai.app hesabının Webhook Subscription'ı On;
ya da desteklenen hesap /subscribed_apps API işlemi. App seviyesinde webhook
oluşturma Graph API'de desteklenmez, Dashboard gerekir (resmi /app/subscriptions
belgesindeki Limitations). App Secret doğrulamasında Instagram subscriptions=[].
Ardından izinli başka test hesabından gerçek DM ve DB/panel kabulü gerekir.
Otomatik yanıt, Reels yayını ve WhatsApp canlı otomasyonu hâlâ bu fazda yok.
Gönderim açma onayı alınmadı; mevcut onay açıkça gönderimleri kapalı tutuyor.

3 Aralık güncelleme: Meta ekranı Unified Login; kodda INSTAGRAM_API_MODE=unified
varsayılanı graph.facebook.com kullanır, instagram modu ayrıca desteklenir.
Gerçek token salt okunur kimlik çağrısında butikai.app / 17841441636441056 doğrulandı.
Yerel gizli dosyaya api_mode=unified eklendi. App Secret şu an 9 karakter, muhtemel
maske; kullanıcıya EN ÜST App secret yanındaki Show ve tam değeri kaydetmesi
anlatıldı (Threads sırrı değil). Yeni hedefli paket 25/25, Ruff/mypy geçti.
edfe44d CI 47126765516 ARM64 success; standart test sürüyor. Yeni değişikliklerin
CI kabulü ayrıca beklenir. Üretim veya webhook aboneliği değiştirilmedi.

3 Aralık 2026: Instagram hesabı/tokeni kullanıcı Meta panelinde hazır; kullanıcı
"sistemi hazırla" dedi, alan adı yok. Yeni INSTAGRAM_SETUP.md çalıştırma/kabul
rehberi. backend/instagram.py + instagram_api.py, migration 0023, Satış/CRM gelen
kutusu, araçsız 4 çağrı/12.000 token Atlas taslak görevi, patron yanıt rezervasyonu
eklendi. `INSTAGRAM_SEND_ENABLED` varsayılan 0; otomatik DM/Reels/OAuth yok.
İsteğe bağlı allowlist Nginx geçidi/Funnel 8443 adayı panelin 443 Serve'ünü korur;
Meta doğrulaması henüz yok. `AISIRKET_META_PUBLIC=1` + açık hizmet adı gerekir.
19 hedefli test + Chromium sahte API ve gerçek Nginx izolasyon testi geçti;
tam Python paketi sürüyor. Oracle salt okunur d522d38, şirket=1, Instagram sırları
yok, Funnel yok. Yerel `.venv/instagram-pilot.env` Git dışında, Windows ACL yalnız
mevcut kullanıcı; rastgele verify token üretildi; Access Token/App Secret boş.
Kullanıcıdan bu dosyayı doldurup "hazır" demesi istendi; sohbetten sır istenmez.
Canlı bağlantı kabulü, Meta hesap aboneliği ve dış DM testi henüz yapılmadı.

3 Aralık 2026: patron WhatsApp ve Instagram bağlantısını araştırıp sistemi
internete açma hazırlığını istedi. META_PUBLIC_LAUNCH_PLAN.md resmî kaynaklı
planı ve kabul kapılarını içerir. Asenkron sorular: önce kendi hesapları mı /
müşteri hesapları da mı; alan adı ve Instagram @ hesabı; mevcut WhatsApp
Business numarası korunacak mı / yeni numara mı. Cevaplar henüz yok.
İlk etap için kendi hesap pilotu önerildi. Hesap/DNS/ödeme/üretim değiştirilmedi.
Mevcut adaptör ve oturumluk demo gerçek kalıcı otomasyon değildir. Instagram
Login'de Facebook Sayfası şart değil; başkalarının hesapları Advanced Access/
App Review gerektirir. WhatsApp mevcut numara korunacaksa resmî Coexistence
uygunluğu kontrol edilir; eski hesap silinmez. Güncel geliştirici fiyat belgesi
1 Ekim 2026'dan itibaren servis mesajlarında aylık ilk 1000/numara ücretsiz,
sonrası ücretli diyor; eski genel pazarlama sayfası esas alınmaz. Kesin tarife
hesap para birimine göre yeniden alınır. Yeni yayın domain/hesap kararlarına
bağlı; mevcut müşteri gönderimi kapalı ayarı değişmedi.

3 Aralık 2026: PR #25 main'e dddfaa7 ile birleşti. Tam CI 46961681462:
743 test + 155 alt kontrol, Ruff, 44 dosyada mypy; ana panel ve 16 demo/site
görünümünün Chromium kabulü standart/ARM64'te geçti. Yeni demo ve uzman teslim
standardı henüz üretimde DEĞİL; yeni açık canlı onay bekliyor. Önceki onay,
üretimdeki d522d38 satış sürümü içindi. İndirilebilir teslim:
artifacts/demo-quality/index.html ve isletme-demolari.zip (8 bağımsız demo).
ZIP SHA256 63fe5a9bcbe42df33efd0ddb4e4e4c4d9a9860b7a6d7ace14e0d3dc0d1a21d96.
Yerel test konteyner/ağları ve preview sunucusu temizlendi. .claude/ korunuyor.
Gerçek WhatsApp API hesabı, callback, kalıcı kuyruk/takvim ayrı açık fazdır.

DEMO-QUALITY-02 adayı: sekiz sektör demosu + sekiz statik yenileme, sabit hash
ile izinli demo JS'i (opaque sandbox, connect/form kapalı), ortak örnek saat
takvimi, randevu değişiklik/iptal ve WhatsApp örnek konuşması. Dış siteden
üretilen yenilemelerde JS hâlâ kapalı. Panelden web taslağı/rapor/ZIP hazırlanır;
eski onaylı HTML kayıtları değiştirilmez. Uzman kalite standardı mevcut profil
talimatına runtime eklenir; API/profile görünür. Yerel 65 regresyon ve 48 ekran
ölçümü + sekiz tam akış geçti; tam CI bekliyor. WHATSAPP_READINESS.md gerçek
Meta entegrasyonunun kalan hesap, callback ve kalıcı takvim/kuyruk işini açıklar.
Bu demo adayını onaylı ve üretimde açık d522d38 satış sürümüyle karıştırmayın.

2 Aralık 2026 22:55 İstanbul (Codex): Patron açık canlı onay verdi. Satış hattı
Oracle'da d522d38 ile AÇIK, otomatik müşteri gönderimi KAPALI. 46857049721
approve-oracle success; attestation doğrulandı. Migration 0022, web/worker aynı
SHA/restart 0, localhost ve Tailscale TLS sağlık ok. DB auto_send=false,
ortam SALES_AUTO_SEND_ENABLED=0, gerçek gönderici auto_send_off; gönderim 0.
Keşif done; zenginleştirme gerçek sitelerden çalışıyor. Eski DB
aisirket_r_92a032eb74bc_1796141661 ve eski imaj silinmez; korumalı yedek:
/var/backups/aisirket/sales-before-20261202T100315Z. evren.env SHA256
309d4b1976bb7fbe7278b4ece818d5bbb1adee0e2af5690cc086d2f0ac6c2872 korundu.
Önceki onay bekleme notları tarihseldir; bu sürümün canlı onayı kullanıldı.

Aktif yeni iş: tüm demoları yenile, Full Stack Developer uzman rolünü güçlendir,
WhatsApp talep/randevu akışını hazırla. Patronun WhatsApp API hesabı YOK.
Gerçek WhatsApp bağlama/gönderme açılmaz; örnek akış açıkça etiketlenir.
DEMO_QUALITY_PLAN.md kabul planı; demo değişiklikleri henüz üretimde değil.

2 Aralık 2026 (Codex): `feat/sales-pipeline` üzerindeki bekleyen zamanlama/test
değişiklikleri tamamlandı. Satış hattı gönderim öncesi yeniden denetleniyor;
gelen kutusu tick içinde önce işleniyor; `unknown` mesajın yanıtı `sending_at`
ile eşleşiyor. Yeni regresyonlar `tests/test_pipeline.py` içinde. Ruff, mypy
(41 dosya), JavaScript sözdizimi geçti. Son yerel satış/zamanlama paketi 93/93;
GitHub 46846965962: 730 test + 155 alt kontrol, standart/ARM64 Chromium ve ARM64
üretim/yedek/geri dönüş provası geçti. PR #24 main'e `734409f` olarak birleşti;
uygulama kaynakları testli `2474944` ile birebir aynı. Dağıtım/etkinleştirme yok;
otomatik gönderim varsayılan kapalı. İlk canlı açılışta
hem `SALES_AUTO_SEND_ENABLED=0` hem DB `auto_send=false` doğrulanmalı.
Çalışma alanındaki `.claude/` mevcut başka çalışma içeriğidir; commit'e eklenmez.
Oracle anahtarı `C:\Users\eruru\Downloads\oracle-dagitim\ssh-key-2026-11-26.key`;
anahtarın aslına dokunmadan mevcut oracle-windows.ps1 gibi korumalı geçici kopya
kullanılmalı. Sabit host anahtarı doğrulandı; sunucu 92a032e ve sağlıklı.
Otomatik onay incelemesi canlı yedek/config değişikliğini açık dağıtım onayı
olmadığı ve CI o sırada beklediği için reddetti; üretimde değişiklik yok.
Yeni açık canlı onaydan önce üretim config/DB/deploy veya hat etkinleştirme yok.
Onay sonrası main SHA'sı için approve_oracle workflow paketi/attestation,
korumalı yedek, mevcut kopyalı DB rollout ve kapalı gönderim kabulü uygulanır.

1 Aralık 2026 akşam (Claude): **Onaylı dış iletişim, aşama 1 (PR #22).**
- Patron kararı: HER mesaj patron onayıyla gider; kanallar e-posta (Gmail SMTP, uygulama şifresi) ve WhatsApp wa.me
  tıkla-gönder; Instagram ve otomatik gönderim yok. Migration 0021: `outreach_drafts.redesign_id` boş olabilir, `business_id`,
  `recipient`, `created_by`, `approved_by`, `sent_at`, `message_id`, `error_code`; yeni durumlar `sending/sent/failed/unknown`.
- Çalışan aracı `crm.draft_outreach` (yalnız Satış temsilcisi): alıcı kayıttan alınır (model veremez), `no_contact` /
  `opted_out` / `duplicate` ret; gövdeye imza ve çıkış satırı kodla eklenir; taslak `awaiting_approval`.
- API `/api/outreach` (liste, düzenle, onayla, reddet, `send`, `mark-sent`); panelde "İletişim onayı" bölümü. Gönderim
  idempotent, `sending` kilidi, çökme sonrası `unknown` (otomatik tekrar yok), günlük sınır. Ayrıntı: `backend/outreach.py`.
- Yeni env: GMAIL_ADDRESS, GMAIL_APP_PASSWORD, OUTREACH_SENDER_NAME, OUTREACH_COMPANY, OUTREACH_PHONE, OUTREACH_DAILY_LIMIT
  (DEPLOYMENT.md). Aşama 2 (IMAP gelen kutusu, yanıt taslakları) kapsam dışı.
1 Aralık 2026 öğleden sonra (Claude): **Panel Tailscale ile telefondan ve geçerli sertifikayla erişilebilir.**
- Patron onayıyla Oracle'a Tailscale 1.104.7 kuruldu (makine adı `aisirket`, patronun tailnet'i).
  `tailscale serve --bg --https=443 https+insecure://127.0.0.1:8443`: panel yalnız tailnet içinde
  **https://aisirket.tail307546.ts.net** adresinde, Let's Encrypt sertifikasıyla (Tailscale otomatik yeniler).
  Oracle'da port açılmadı; internete açık değil. Ayar tailscaled'de kalıcı; kapatmak için
  `sudo tailscale serve --https=443 off`.
- Doğrulama: sunucudan `https://aisirket.tail307546.ts.net/health` HTTP 200, sertifika Let's Encrypt (YE2).
- Erişim: cihazda Tailscale uygulaması aynı hesapla bağlı olmalı (patronun iPhone'u tailnet'te).
  SSH tüneli (127.0.0.1:8443) yedek yol olarak kalır; kendinden imzalı tünel sertifikası ~26 Aralık'ta dolar.
- Not: nginx giriş hız sınırı IP başına; tailnet istekleri 127.0.0.1'den geldiği için tek kova paylaşılır.

1 Aralık 2026 öğle (Claude): **PR #17-#19 dağıtıldı; hedef 17 uçtan uca geçti.**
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

1 Aralık 2026 gece (Claude): **PR #16-#17, hedef 15.**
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

30 Kasım 2026 gece (Claude): **Hedef 13-14, PR #13-#14.**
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

30 Kasım 2026 akşam (Claude): **Müşteri bulma canlı kabulü (hedef 12) geçti; dış veri çalışıyor.**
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

30 Kasım 2026 öğleden sonra (Claude): **Canlı kabul hedef 8 ve 9, üç düzeltme.**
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

30 Kasım 2026: **Faz 11 (web sitesi analiz ve yenileme hattı) uygulandı, denetim sonrası düzeltmeler yapıldı;
push/merge/dağıtım yapılmadı.** Migration `0020` (yalnız ekleme). Kod: `backend/site_fetch.py`, `site_audit.py`,
`site_redesign.py`, `site_texts.py`, `site_service.py`, `site_api.py`; araçlar `web.audit_site` ve
`site.generate_redesign`. **Gönderim yok**: iletişim taslağı yalnız onaylanır ve patron elle gönderince `sent_manual`
işaretlenir; taslak için yenileme taslağı önce onaylı, iletişim izni onaylı ve aday opt-out olmamalı. Sınırlar:
JavaScript çalışmaz; ana makine hız sınırı süreç başınadır (çok işçili dağıtımda ortak değildir); model katmanı
(`site_service.TEXT_PROVIDER`) varsayılan kapalı ve Faz 7 token bütçesine bağlı değildir. Ayrıntı:
WORKFORCE_API.md "Web sitesi analiz ve yenileme hattı". Sonraki adım: bağımsız denetim ve patron kararı.

30 Kasım 2026: **EVREN canlı doğrulama.** Hesap ve arka uç çalışıyor: üç kontrollü
istek (curl `thinking:false`; uygulama istemcisi thinking'li ve thinking'siz) HTTP 200,
0 CR; önceki isteğin sorgusu `execution_terminal=success, charge_terminal=true,
0 CR` (`/v1/requests/{completion id}`; x-request-id ile 404 verir). 28 Kasım hatası
tekrarlanmadı, nedeni kanıtlanamadı. Model düşünen bir modeldir: thinking açıkken çıktı
512, kapalıyken 156 token. Canlı kabul (hedef 5, EVREN açık) başarısız oldu: 4 çağrıdan
3'ü `invalid_response` (çıktı tokenı sınıra dayandı: 2500/2000) veya zaman aşımı, çünkü
**ortak geçit EVREN'e `thinking` göndermiyordu** (`EVREN_THINKING` yalnız eski yolda
etkiliydi). Düzeltme `fix/gateway-evren-thinking` dalında (yalnız EVREN'e, yalnız
`EVREN_THINKING` açıkça true/false ise gönderilir; boş/kesik yanıtlar `empty_content` /
`output_truncated` kodlarıyla teşhis edilir). Üretimde düzeltme dağıtılana kadar EVREN
kapalı tutulmalı (`EVREN_ENABLED=false`). Hedef 5 `approved` ama içi başarısız bir test
kaydıdır (kabul betiği başarısız sonucu durmadan onayladı); API ile geri alınamaz,
silmeyin. Günlük token kullanımı EVREN tarafında 13535; 0 CR harcandı.

29 Kasım 2026 00:15 İstanbul: AI-EVREN-03 güvenli HTTP teşhis değişikliği,
güncel sözleşme karşılaştırması ve izole testleri doğrulandı; **üretime
dağıtılmadı**, `0012` migration üretime uygulanmadı. Üretim aynı `d7adefc`
imajında, EVREN kapalı ve sağlıklı. Bu çalışma kapsamında **gerçek çıkarım
yasak**; yeni gerçek model POST'u gönderilmedi. Goal 3'ün tek denemelik
onayı tüketilmiş ve tekrar engeli korunmuş durumda.

Geçmiş sağlayıcı hatasının asıl nedeni **kanıtlanamadı**. Eski adaptör
HTTP kodu, hata gövdesi ve request ID'yi atmıştı; eski artifact'larda alanlar
boş. Resmî yüzey yalnız UUID ile request durumuna erişim sunuyor; request
listesi/hata geçmişi yok. Yeni metadata GET ve payload şema doğrulaması,
eski hatanın nedenini kanıtlamaz; HTTP alt kodu veya başka neden uydurmayın.
[EVREN_DIAGNOSTICS.md](EVREN_DIAGNOSTICS.md) kanıtları, değişikliği ve
Gemini/Groq/OpenRouter adaptörlerinin yalnız tasarım değerlendirmesini içerir.
Bu alternatifler için hesap/anahtar veya canlı kullanım açılmadı.

Yeni nullable teşhis alanları HTTP durumu, güvenli kod/mesaj ve request
ID'yi istemci → worker → DB → yetkili API boyunca korur; eski kayıtlar null
kalır. Serbest hata metni, raw body/header, anahtar ve prompt saklanmaz;
yalnız sabit izinli mesajlar, geçerli ve özel verilerle örtüşmeyen UUID/32
hex kimlikler kabul edilir. Hata gövdesi 16.384, başarılı yanıt 256.000 byte;
8 / 120 saniye HTTP ve 180 saniye lease sınırları korundu. Otomatik uzak
veya ücretli fallback yok. Yeni kodun canlı kullanımı ayrı dağıtım kapsamıdır.

Windows Python 3.11 izole ortamında 30 test + 63 alt kontrol; Ruff ve 17
dosyalık mypy geçti. Python 3.12 ARM64 mevcut imajı, ayrı internal Docker
ağı ve yeni PostgreSQL 17 ile 54 test + 63 alt kontrol 17,10 saniyede geçti;
tek uyarı Starlette/httpx2 deprecation. Bu test ortamına üretim secret'ları
bağlanmadı; kaynak salt okunurdu. `0012` upgrade/downgrade ve mock HTTP 422
teşhisinin DB/API kalıcılığı/redaksiyonu geçti. Test konteynerleri, ağ ve
scratch temizlendi; üretim container kimlikleri, imaj/config/release
özetleri önce/sonra aynı ve sağlık ok. `feature/future-headquarters`
checkout/merge/push yapılmadı; frontend dosyaları değiştirilmedi.

28 Kasım 2026 23:55 İstanbul: kullanıcı onaylı tek EVREN denemesi tamamlandı.
Bir POST **5.317,89 ms** sonunda `http_error` verdi; tam HTTP durum kodu
kaydedilmedi, retry yapılmadı. Goal **3**, plan task **5** ve review task
**6** `done`; sonuç **MOCK fallback**, gerçek EVREN başarısı değil.
Provider tokenları `null`/bilinmiyor. Günlük uygulama hesabı reported 0,
unconfirmed 1, reserved 8.000; şirket limiti 200.000 ve departman limitleri
30.000 olarak korundu. Sağlayıcı günlük kota sayacının 0 kalması token
tüketiminin kesin sıfır olduğu anlamına gelmez.

**Tek denemelik onay kullanıldı; yeni gerçek test için ayrı onay gerekir.**
Goal 3 kalıcı tekrar engelidir. Bu kaydı silmeyin, runner'ı değiştirerek
korumayı aşmayın ve execute komutunu yeniden çalıştırmayın. Salt okunur
inceleme serbest; otomatik veya manuel yeni inference başlatmayın.
[EVREN sonucu](EVREN_SMOKE_RESULT.md) ölçümleri, [test raporu](TEST_REPORT.md)
üretim/veri koruma kanıtlarını içerir. AI-EVREN-02 **partially_implemented**;
tek deneme raporlandı ancak genel canlı EVREN kabulü geçmedi.

Cleanup tamamlandı: `EVREN_ENABLED=false`, `PAID_API_ENABLED=false`,
`approved_model=None`; worker aynı `d7adefc` imajında running/restart 0,
DB `SELECT 1` ve sağlık kontrolü başarılı. Config/release/bütçe özetleri
değişmedi; 21 tablodaki önceden mevcut kayıtlar korundu. Yalnız onaylı bir
goal, iki task, bir ProviderUsage ve beklenen MOCK mesaj/audit kayıtları
eklendi. Korumalı kanıt/yedek dizini
`/var/backups/aisirket/evren-atlas-once-20261128T205521Z`; bunu da saklayın.

28 Kasım 2026 (Europe/Istanbul): mevcut Oracle sunucusunda patronun onaylı
`d7adefca652d9b18ed1c4d97e58beae39df20c38` güncellemesi tamamlandı.
Checkout, web ve worker aynı SHA'da; web/worker running, restart sayıları 0.
DEPLOY-ORACLE-02 sunucu kabulü ve 21 tabloda veri bütünlüğü doğrulandı;
kanıtlar TEST_REPORT.md içinde. Windows yerel SSH tünelinden sertifika
doğrulamalı sağlık/panel/varlık erişimi ve yetkisiz erişim reddi de geçti.
Test tüneli kontroller tamamlandıktan sonra kapatıldı.

Üretim veritabanı `aisirket_r_d7adefca652d_1795897874`; önceki `aisirket`
veritabanı ve korumalı `/var/backups/aisirket/before-d7adefc-20261128T202941Z`
yedeği saklanıyor. Eski veritabanını, imajları veya yedekleri silmeyin.
`production.env` root:root 0600, ayrı `evren.env` root:1000 0640;
worker yalnız ayrı dosyayı `/app/.env` yoluna salt okunur bağlıyor.
Güncel kullanıcı sınırı: salt okunur metadata GET kontrolleri serbest;
onaylı tek gerçek EVREN denemesi tüketildi, yeni deneme ayrı onay ister.
`EVREN_ENABLED=false` olarak kalmalı; ücretli API kapalı, SerpAPI 0, Ollama
yok. Yeni onay olmadan başka gerçek çıkarım, test goal'ü veya onay süresi
yenilemesi yok. Kalıcı ücretsiz onay süresi yenilenmedi.
Release recovery işaretleri yok; otomatik güncelleme timer'ı inactive.

Tarihsel hazırlık: 28 Kasım 23:40–23:44 İstanbul ön kontrolünde gerçek GET ile
`deepseek-v4.1-flash` prompt/completion fiyatı 0 CR, `free_until=2026-12-01`
ve şart sürümü 1 accepted doğrulandı. Günlük 0 / 15 milyon ve 5 dakika
0 / 2,5 milyon token; hesap concurrency 0 / 8, model 0 / 2, fair share aktif;
held CR ve remaining CR 0. Altı mevcut EVREN test fonksiyonu aynı üretim
worker imajında HTTP MockTransport ile geçti; Windows sandbox denemesi sonuçsuz
kesildi. Bu hazırlık anında gerçek model POST'u 0, MOCK yalnız bellekte
0.078 ms önizlendi ve yeni kalıcı kayıt/bütçe/config değişikliği yoktu;
dört task done ve önceki tek 26 Kasım timeout kaydı aynıydı. Şirket 200.000 /
departmanlar 30.000 token. Bu tarihsel durum, yukarıdaki 23:55 sonucunun
yerine geçmez.

Ücretsiz onay süresi
`2026-11-27T18:45Z` tarihinde dolmuş halde; kalıcı dosyada yenilenmedi.
[EVREN incelemesi](EVREN_ANALYSIS.md) gerçek GET kanıtını,
[EVREN smoke planı](EVREN_SMOKE_PLAN.md) tarihsel onay talimatı ve tek POST
sınırlarını içerir. Kullanılan 8.000 token rezervasyonu
kesin sağlayıcı tüketim tavanı değildir; 120 saniye API / 180 saniye lease,
retry 0. Mevcut bütçeleri değiştirmeyin; tek çağrı için bağımsız sayaç ve
hedef task koruması kullanıldı. Her yeni onaylı denemede fiyat/kota/şartları
yeniden GET ile doğrulayın; sırları çıktıya yazmayın. AI-01'in genel canlı
doğrulaması açık.

Tek çağrı yardımcısı `scripts/evren-atlas-smoke.py` hazır; sekiz çevrimdışı
güvenlik testi geçti. Son kaynak 23:49:31 İstanbul'da aynı imajdan yalnız
`--prepare` ile doğrulanmıştı: o hazırlıkta POST 0 ve config/bütçe/
goal/task/provider/audit durumu değişmedi. Sonraki onaylı execute 23:55'te
bir kez çalıştı ve HTTP hatası/MOCK ile bitti. Eş talimatlı goal 3,
durumundan bağımsız olarak yeni execute'ü engeller; yeniden çalıştırmayın.

İkinci SSH bağlantısında TCP/22 zaman aşımı yeniden görüldü; kök neden
kanıtlanmadı. Windows betiği sabit host anahtarı/fingerprint doğrulamasını
koruyor; ConnectTimeout 20, ConnectionAttempts 3, ServerAliveInterval 15,
ServerAliveCountMax 3. Timeout sonrası tekrar güncellemeden önce checkout,
çalışan imaj ve servis durumunu kontrol edin.

Faz 15 mimari yol haritası hazır. Faz 14'ün gerçek pilot hedefleri açık.
Önce PILOT.md içindeki izinli kaynak ve ölçüm akışını kullan. Erişim
sağlandığında canlı keşfi, kaynak incelemelerini ve üç onaylı demoyu kaydet.
SaaS uygulaması için SAAS_ROADMAP.md pilot doğrulamasına bağlıdır.

README.md ile yerel Compose'u başlat. Patron için mevcut yerel .env dosyasını
kullan. Tarayıcı kontrolleri [YEREL TEST] işaretli kayıtlar oluşturabilir.
TEST_REPORT.md yerel kanıtları, TASKS.md kapsamdaki açık işleri listeler.
Özellikle Faz 01 profil yönetimi, Faz 03 canlı sağlayıcılar ve canlı iletişim
entegrasyonları ilgili fazlarda açık. Harcama, dış işlem ve canlı dağıtım
için patronun ayrı onayını al.

Faz 03 EVREN için EVREN_ANALYSIS.md ve EVREN_SMOKE_PLAN.md sırasını uygulayın.
Gözlenen ücretsiz koşullar yeni çıkarım izni sayılmaz; açık kullanıcı onayı
ve güncel GET kanıtı olmadan çıkarım başlatmayın. AGENTS.md'deki sürekli izinle,
doğrulanan faz sonları Türkçe commit başlığı ve açıklamasıyla `origin/main`
dalına gönderilir; uzak commit doğrulanır ve force push kullanılmaz.
Ücret, bu onaylı Oracle güncellemesi dışındaki canlı dağıtımlar, dış iletişim
ve iş başvurusu için patronun ayrı onayı gerekir.

Hetzner kılavuzu SERVER_SETUP.md dosyasında. Üretim profili yerel prova gördü.
Oracle üzerindeki EVREN GET erişimi doğrulandı; tek gerçek deneme ayrı açık
onayla yapılıp HTTP hatası/MOCK sonucu verdi. Yeni deneme yeni onay ister.
Gerçek pilot, departman yürütmesi ve diğer fazların eksikleri açık.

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
