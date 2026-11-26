# AI Company OS

V7.0 için geliştirilen yerel şirket paneli. Patron oturumu, Atlas ve organizasyon,
PostgreSQL üzerinde kalıcı hedef kuyruğu ve etiketli mock görev yürütme bulunur.

## Bulut geliştirme ortamı

`bash scripts/start-cloud.sh` çalıştırın. Betik gerekirse yerel patron parolasını ve
oturum anahtarını `.env` dosyasına üretir, PostgreSQL, web ve worker süreçlerini
başlatır ve veritabanı sağlık kontrolünü yapar. Kullanıcı adı varsayılan olarak
`patron`; yerel parola `.env` içindeki `BOSS_PASSWORD` alanındadır.

## Docker Desktop

`.env.example` dosyasını `.env` olarak kopyalayın. Uzun ve rastgele parola ile
oturum anahtarı tanımlayın. `docker compose up -d --build --wait` çalıştırın.
Panel yerel makinede 8000 numaralı portta dinler. İlk açılışta Alembic şemayı uygular
ve başlangıç kayıtlarını ekler. `docker compose down` servisleri durdurur ve veriyi
volume içinde saklar.

## Geliştirme testleri

Python 3.12 ile `python -m venv .venv` ve `python -m pip install -r requirements.txt`
kullanın. İkinci komutu sanal ortamı etkinleştirdikten sonra çalıştırın.
`TEST_DATABASE_URL` değerini, geçici test veritabanı oluşturup silebilen bir
geliştirme PostgreSQL rolünün SQLAlchemy bağlantı dizesi olarak belirleyin.
`python -m pytest -q`, `ruff check .`, `mypy backend` ve `node --check web/app.js`
komutları doğrulamaları yürütür.

## Tarayıcı testi

Playwright erişilebilirken `node tests/browser-smoke.cjs` çalıştırın. Test,
çalışan Compose uygulamasında `[YEREL TEST]` etiketli bir hedef oluşturur.
İsteğe bağlı `BROWSER_EXECUTABLE_PATH` ile Chromium ikili dosyasını seçebilirsiniz.

## Yerel Ollama denemesi

Varsayılan Compose akışı mock planlayıcıyı kullanır. Doğrudan çalıştırılan worker
için, aynı makinede 11434 numaralı portta Ollama ve kurulu bir model varsa
`OLLAMA_MODEL` değerini kurulu model etiketiyle belirleyin. Yerel sağlayıcı
zaman aşımında, HTTP hatasında veya geçersiz planda worker mock plana döner.

## İşletme keşfi

Patron panelinde şehir ve sektör seçerek örnek keşif yapabilir veya UTF-8 CSV
aktarabilirsiniz. CSV için `name,category,city` zorunludur. İsteğe bağlı alanlar
`district,address,phone,website,rating,reviews_count,external_id,source_url`.
Manuel kayıt için `POST /api/businesses`, kaydedilen işletmeye ait bir HTML
anlık görüntüsünü incelemek için `POST /api/businesses/{id}/html` kullanılır.
İnceleme yalnızca verilen HTML içeriğini analiz eder.

SerpAPI isteği varsayılan olarak kapalıdır. Doğrudan çalıştırılan API sürecinde
`SERPAPI_ENABLED=1` ve güvenli şekilde sağlanan `SERPAPI_API_KEY` ile etkinleşir.
Canlı kullanımdan önce kota, erişim maliyeti ve veri saklama koşulları doğrulanmalıdır.

## Satış ve CRM

Panelden manuel veya CSV işletmesini CRM'e alın. Kanban üzerinden iş kategorisine
uygun taslak oluşturun, kapsamı ve örnek taban fiyatı inceleyin ve karar verin.
Bu fiyatlar pilot örneğidir. Onay, yerel kayıt durumunu değiştirir.

## İşletme demosu

İşletme kartında restoran, berber veya güzellik merkezi şablonunu seçip
önizleyin veya tek HTML dosyası içeren ZIP alın. Demo işletme adı ve şehrini
kullanır. Örnek kapsam, gerçek hizmet ve fiyat bilgisiyle karıştırılmamalıdır.

## İş ve freelance fırsatları

`POST /api/opportunities` ile ilan başlığı, kaynak bağlantısı ve gerekli
becerileri saklayın. `POST /api/opportunities/{id}/match` uç noktasına CV'nizdeki
becerileri gönderin. Yanıt eşleşen ve eksik becerileri, 0–100 puanı ve düzenlenebilir
başvuru taslağını içerir.

## Bütçe ve tahsilat

`PUT /api/finance/budget` ile kuruş cinsinden limit belirleyin.
`POST /api/finance/entries?kind=reserved` ile benzersiz referanslı rezervasyon
oluşturun, `POST /api/finance/reservations/{id}/resolve?kind=expense` veya
`kind=released` ile kapatın. Tahsilatı `kind=payment` olarak kaydedin.
`GET /api/finance` potansiyel teklif değerini ve tahsilatı ayrı gösterir.

## Otomatik operasyon

`PUT /api/operations/schedule` ile `instruction` ve en az 60 saniye olan
`interval_seconds` değerini verin. Acil durdurma için
`PUT /api/operations/stop` ile `{"stopped": true}` gönderin. Durdurulan
işin geç sonucu kaydedilmez. Çalışmaya başlamış yerel çağrının süreci,
kendi zaman aşımına kadar devam edebilir.

## EVREN

Ayarları Git dışında kalan yerel `.env` dosyasına girin. Örnek dosya anahtar
değeri içermez. `python -m backend.evren` ile salt okunur model, kota ve şart
bilgilerini kontrol edin. Ücretsiz çağrı koşulları için EVREN_ANALYSIS.md
dosyasına bakın. Varsayılan kurulum mock ile açılır. Doğrulanmış ayarlar için
kurulum komutundaki Compose dosyalarına `-f infra/compose.evren.yaml` ekleyin.
Bu ek, worker'a yerel `.env` dosyasını salt okunur bağlar. Patron panelinde
Atlas hedefi altındaki model kullanımı ve departman görevi kayıtları ayrı görülür.
