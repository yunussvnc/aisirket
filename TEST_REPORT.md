# Test raporu

Python 3.12 ve PostgreSQL 17 üzerinde `pytest -q` altı test yürüttü.
Altısı geçti. Migrasyonlar bağımsız test veritabanlarında yükseltildi,
geri alındı ve tekrar yükseltildi. Starlette, AnyIO için bir deprecation
uyarısı verdi. Ruff, mypy, pip check ve JavaScript sözdizimi kontrolü geçti.

Ayrı Docker Compose HTTP kontrolünde panel varlıkları, giriş, organizasyon,
emir, worker sonucu ve çıkış doğrulandı. PostgreSQL dökümü ayrı bir veritabanına
geri yüklendi ve 25 çalışan kaydı okundu.

Chromium ve Playwright ile patron giriş, 6 departman, 25 profil, emir gönderme,
mock görev sonucu ve çıkış doğrulandı.

Bağımlılık CVE taraması, canlı entegrasyonlar ve V7.0
E2E A–F senaryoları henüz yürütülmedi.

Faz 03 Ollama yönlendirme güncellemesinde sekiz pytest testi geçti. Başarılı
ve 503 yanıtları taklit edildi. Gerçek Ollama servisi kullanılmadı.

Faz 04'te 10 pytest testi geçti. PostgreSQL'de migrasyon, kaynak kaydı,
CSV doğrulama, telefonla mükerrer kontrolü ve HTML bulgularının yeniden
hesaplanması doğrulandı. SerpAPI adaptörü HTTP simülasyonuyla test edildi.
Ruff, mypy ve JavaScript sözdizimi kontrolü geçti.
Chromium'da panelden mock keşif, puan gösterimi ve aynı aramada mükerrer
kaydın engellenmesi de doğrulandı.

Faz 05 başlangıcında 11 pytest testi geçti. Yeni CRM testi adayın tekilleşmesini,
fiyat doğrulamasını, patron kararını ve opt-out sonrası engellemeyi kapsadı.

Faz 05 kabul akışında 11 pytest testi, Ruff ve mypy geçti. Testler katalog,
önerilen teklif, onay, yinelenen karar ve iletişim kapatma kurallarını kapsıyor.
Chromium'da CSV aktarımı, CRM’e ekleme, taslak ve patron onayı geçti.

Faz 06'da 12 pytest testi geçti. Üç şablon için oturum kontrolü, HTML kaçışlama,
sandbox, ZIP içeriği ve geçersiz şablon doğrulandı. Ruff ve mypy geçti.
Chromium'da 375 px genişlikte demo başlığı ve yatay taşma kontrolü geçti.

Faz 07'de 13 pytest testi geçti. İş fırsatında oturum, kaynak URL, tekilleştirme,
beceri puanı ve eksik beceriyi taslağa eklememe doğrulandı. Ruff ve mypy geçti.

Faz 08'de 14 pytest testi geçti. Eşzamanlı iki rezervasyondan yalnızca bütçeye
sığan işlem kabul edildi. Tekrar, limit düşürme, gider ve tahsilat ayrımı doğrulandı.

Faz 09'da 15 pytest testi geçti. Gelen mesaj, onay bekleyen taslak, izin
reddi, mock gönderim, tekrar ve opt-out doğrulandı.

Faz 10'da 16 pytest testi geçti. Boş kuyruk, süre dolunca tek hedef,
acil durdurma, geç sonucun reddi ve yeniden başlatma doğrulandı.

Faz 11 Chromium geçişinde tema, fırsat kaydı ve eşleştirme, finans özeti,
acil durdurma, sürdürme ve onaylı mock görüşme akışı geçti.

Faz 12'de 17 pytest testi ile şirket izolasyonu, yetkisiz kaynak erişimi,
yanıt başlıkları ve önceki regresyonlar geçti. Ruff ve mypy geçti. pip-audit
ilk taramada iki pakette 14 kayıt bildirdi. FastAPI, Starlette ve pytest
güncellendiğinde aynı tarama bilinen açık bildirmedi. İzlenen kaynaklarda
hedefli anahtar deseni kontrolü ve .env dosyasının Git dışı olması doğrulandı.

Faz 13'te ayrı Compose projesi yerel TLS sertifikası güven zincirine eklenerek
doğrulandı. HTTPS sağlık yanıtı, Secure oturum ve 25 çalışan listesi geçti.
Yedek ve geri yükleme betikleri ayrı veritabanında 25 kayıt döndürdü.

Faz 14'te 18 pytest testi geçti. Rapor, kaynaklı fakat incelemesi eksik
kaydı ayrı saydı ve mock kaydın pilot incelemesine alınmasını engelledi.
Sentetik veri yalnızca geçici test veritabanında kullanıldı.
Ruff ve mypy geçti. Faz 15 teslimi mimari yol haritasıdır.

Faz 03 yeniden çalışmasında değişikliklerden önce 18 test geçti. Yeni
migrasyonlarla 24 PostgreSQL ağırlıklı pytest testi, Ruff ve mypy geçti.
EVREN endpoint, 429/kota, zaman aşımı, yönlendirme, 503, geçersiz JSON ve
kullanım kaydı HTTP simülasyonunda doğrulandı. Mevcut bütçe ve acil
durdurma regresyonları geçti. Pilot CSV ve SerpAPI testleri izin, kaynak,
10 kayıt sınırı ve bekleyen inceleme durumunu doğruladı. Canlı çağrı yapılmadı.
Son Chromium koşusunda patron akışı ve yeni Atlas kullanım bölümü geçti.
Compose ayarları, Git dışı .env ve çalışan ağa ilişkin engel yeniden
kontrol edildi.

Hetzner hazırlığında ilk yeni migration testi, anonim constraint'lerin
downgrade sırasında silinememesi nedeniyle başarısız oldu. Kısıtlar
adlandırıldı. Son PostgreSQL regresyonunda 25 pytest testi, Ruff, mypy
ve JavaScript sözdizimi kontrolü geçti. Departman modeli HTTP simülasyonunda
çalıştırıldı. Şirket ve departman token sınırları, bilinmeyen kullanıma
rezervasyon ve UTC gün devri doğrulandı.

Ayrı üretim Compose projesinde güvenilir yerel TLS sertifikasıyla patron
oturumu açıldı. Worker prosesi sonlandırıldığında Docker yeniden başlattı.
Acil durdurmada bekleyen görev PostgreSQL'de kaldı ve sürdürme sonrası
tamamlandı. Yedek ayrı veritabanına dönüldü ve 25 çalışan kaydı okundu.
Bu prova yerel ortamda yapıldı.
Son Chromium koşusunda günlük token bütçesi bölümü ve patron akışı geçti.

Oracle hazırlığı öncesinde onaylı iki commit için gizli bilgi taraması,
25 pytest testi, Ruff, mypy ve Chromium yeniden geçti. Sonraki yerel
değişikliklerde 26 pytest testi, Ruff ve mypy geçti. Actionlint ve Compose
yapılandırma kontrolleri geçti. Oracle profilinin dört servisi ARM64 ve
yeniden başlatma politikasıyla doğrulandı. Mevcut üretim profili derleme
ayarlarını korudu. Kota hesaplayıcısı geçerli ayı kabul etti, CPU ve disk
aşımını reddetti. Python, PostgreSQL, Nginx ARM64 manifestleri ve CPython
3.12 psycopg-binary ile mypy ARM64 wheel dosyaları doğrulandı.
Yerel ARM64 build x86_64 üzerinde exec format hatası verdi. Gerçek
Oracle veya GitHub ARM64 koşusunda henüz test yürütülmedi.
