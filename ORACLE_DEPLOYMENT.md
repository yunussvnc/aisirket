# Oracle Cloud Always Free ARM64 kurulumu

Hedef **VM.Standard.A1.Flex**, **2 OCPU**, **10 GB RAM**, **Canonical Ubuntu 24.04
LTS aarch64** ve **50 GB boot volume**. Oracle profili, mevcut Hetzner
profilini ayrı bırakır. Bu kılavuzdaki canlı işlemler patronun ayrı onayından
sonra uygulanır.

## 1. Oracle Console ekranları ve maliyet kontrolü

1. Oracle Cloud Console'a girin. Üstteki bölge seçicisinden hesabın
   **Home Region** bölgesini seçin. Always Free depolama ve compute için ev
   bölgesini kullanın.
2. **Governance & Administration → Limits, Quotas and Usage** sayfasında
   **Compute** ve **Block Volume** hizmetlerini seçin. A1 OCPU/RAM kullanımını,
   kullanılabilir quota ve availability domain değerlerini inceleyin.
   **Billing & Cost Management → Cost Analysis** bölümünde başka A1
   kaynakları olup olmadığını ve aylık kullanımı kontrol edin.
3. **Storage → Block Storage → Boot Volumes** ve **Block Volumes** ekranlarında
   ayrılmış diskleri toplayın. Ayrılmış fakat bağlı olmayan diskler de hesaba
   dahil edilir. **Boot Volume Backups** ve **Volume Backups** toplamını kontrol
   edin.
4. Oracle'un 26 Kasım 2026'da erişilen sayfasında ayda **1.500 OCPU-saat ve
   9.000 GB-saat**, ev bölgesinde **200 GB toplam boot ve block volume** ve
   **5 volume yedeği** yer alıyor. 31 günlük ayda 2 OCPU ve 10 GB, 1.488 OCPU-saat ve 7.440 GB-saat
   kullanır. 12 GB seçilirse RAM tüketimi 8.928 GB-saate çıkar.
   10 GB RAM seçeneği 1.560 GB-saat boşluk bırakır, 12 GB seçeneği
   72 GB-saat bırakır. Her iki seçenekte CPU payı 12 OCPU-saattir. Konsol hesabınız için farklı limit veya
   ücret gösterirse kaynak oluşturmayın. Ücretsiz hesabı ücretli plana
   yükseltmeyin ve kapasite yoksa ücretli shape seçmeyin.
5. Depodaki ön kontrol, konsoldan alınan değerleri toplam sınırla karşılaştırır.

   ```bash
   # Ay günü, diğer A1 OCPU-saat, diğer A1 GB-saat, mevcut disk GB, yeni boot GB, RAM GB
   bash scripts/oracle-quota.sh 31 0 0 0 50 10
   ```

   **Compute → Instances** sayfasındaki kullanılabilirlik ayrıca kontrol
   edilmeli. Oracle, atıl Always Free makinelerini geri alabilir. Uygulama
   restart politikası OCI kapasitesini veya 7/24 sunucu tahsisini garanti etmez.

[Oracle Always Free kaynakları](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

## 2. Onaydan sonra ağı ve VM'yi hazırlama

1. **Networking → Virtual Cloud Networks** altında ev bölgesinde mevcut
   uygun VCN'yi ve public subnet'i seçin. Internet Gateway ve subnet'in
   internet rotasını kontrol edin. Yeni ağ gerekiyorsa ek ücretli bileşen
   seçmeden kurulum sihirbazını inceleyin.
2. **Networking → Network Security Groups** altında TCP 22'yi yalnızca
   yönetici IP bloğuna, HTTPS için TCP 443'ü gereken kaynaklara açın.
   ACME HTTP-01 kullanılacaksa TCP 80'i sertifika sürecine göre açın.
   PostgreSQL 5432 ve FastAPI 8000 dışarıya açılmaz.
3. **Compute → Instances → Create instance → Edit image and shape** ekranında
   **Canonical Ubuntu 24.04 LTS (aarch64)**, **Ampere / VM.Standard.A1.Flex**,
   **2 OCPU** ve **10 GB** seçin. Boot diskini **50 GB** bırakın.
4. **Add SSH keys** bölümüne yalnızca yerel **açık** SSH anahtarını yükleyin.
   Özel anahtar kendi cihazınızda kalır. **Review** ekranında bölge, shape,
   kota ve ücretsiz uygunluğu yeniden denetleyin. **Create** ayrıca onay
   gerektirir. Kapasite hatasında başka uygun availability domain'i inceleyin.
5. DNS alan adını IP'ye yönlendirin, geçerli HTTPS sertifikası hazırlayın ve
   Ubuntu'ya SSH ile bağlanın. `uname -m` için `aarch64`,
   `lsb_release -rs` için `24.04`, `nproc` için 2 ve
   `free -h` için yaklaşık 10 GB kontrol edin. `df -h /` ile disk alanını
   inceleyin. Docker Engine ve Compose 2.24.4+ kurun ve
   `sudo systemctl enable --now docker` çalıştırın. Docker erişimi ayrıcalıklıdır.

## 3. GitHub Actions ve patron onayı

- **Settings → Environments → New environment** altında
  `oracle-production` ortamını oluşturun. Koruma kuralı kullanılabiliyorsa
  **Required reviewers** olarak `yunussvnc` ekleyin, Deployment branches
  bölümünde yalnızca `main`e izin verin. Onayı veren tek hesap sizseniz
  **Prevent self-review** seçeneğinin kendi çalıştırmanızı kilitleyeceğini
  dikkate alın. Kural yoksa bile yayın işi yalnızca bu hesap
  `main` üstünde manuel çalıştırıp kutuyu işaretlediğinde yürür.
- **Actions → Test ve Oracle ARM64 paketi → Run workflow** ekranında
  `main` seçin. `approve_oracle` kutusunu sadece dağıtmak istediğiniz SHA
  için işaretleyin. Ortam koruması varsa **Review deployments** adımını
  ayrıca tamamlayın.
- Test işi PostgreSQL, Ruff, mypy ve Chromium çalıştırır. Native
  `ubuntu-24.04-arm` işi ARM64 imajını derler, Chromium ve üretim Compose
  testlerini çalıştırır ve test paketini kaydeder. Onay işi, GitHub'ın kısa ömürlü
  OIDC kimliğiyle imaj arşivi için provenance üretir ve ayrı
  `oracle-arm64-approved` paketini yayınlar. GitHub Actions'ta SSH anahtarı,
  OCI anahtarı veya SSH sunucu erişimi kullanılmaz.
- Sunucuya bildirim veya SSH bağlantısı otomatik açılmaz. Patron,
  onaylı paketi sunucudan kendisi çeker. ARM runner veya attestation özelliği
  hesabınızda kullanılamazsa akışa devam etmeyin.

## 4. Onaylı sürümü yükleme ve başlatma

Sunucuda güncel Docker Compose, Git ve `gh attestation verify` destekleyen
GitHub CLI gerekir. Gerekiyorsa `gh auth login` ile kendi oturumunuzu açın.
`/opt/aisirket` içinde onaylı workflow SHA'sını checkout edin. Var olan
checkout veya volume'lerde yıkıcı değişiklik yapmayın.

```bash
cd /opt/aisirket
gh run download <onaylı-run-id> --repo yunussvnc/aisirket \
  --name oracle-arm64-approved --dir /opt/aisirket-releases/<sha>
bash scripts/oracle-release.sh /opt/aisirket-releases/<sha>
```

`oracle-release.sh` checksum, GitHub imzası, iş akışı, `main` ref'i,
checkout SHA'sı, imaj revision etiketi ve ARM64 mimarisini kontrol eder.
`/etc/aisirket/production.env` değerlerini [sunucu kılavuzu](SERVER_SETUP.md)
uyarınca ayarlayın. Oracle profili için şu alanı da ekleyin.

```ini
ORACLE_APP_IMAGE=aisirket-web:oracle-ONAYLI_TAM_SHA
# DB parolasında URI özel karakteri varsa URL kodlanmış değer gerekir.
ORACLE_POSTGRES_URI_PASSWORD=
```

Dosyayı koruyun ve gerçek sırları terminal çıktısına basmayın. İlk
canlı dağıtım için onay aldıktan sonra şu komutları çalıştırın.

```bash
export AISIRKET_TARGET=oracle
bash scripts/server-compose.sh config --quiet
bash scripts/server-compose.sh up -d --no-build --wait --wait-timeout 120
bash scripts/server-compose.sh ps
curl --fail --silent --show-error https://<alan-adı>/health
```

Üretim profili Nginx HTTPS, PostgreSQL volume, FastAPI readiness ve worker
restart politikasını kullanır. Scheduler worker'ın parçasıdır. Patron panelinde
iş alımını durdurma ve sürdürme davranışını denetleyin. Yedek hedefinde dosya
alanı ve güvenli ayrı kopya planlayın.

```bash
AISIRKET_PRODUCTION=1 bash scripts/backup.sh /var/backups/aisirket/pilot.dump
AISIRKET_PRODUCTION=1 bash scripts/restore-check.sh /var/backups/aisirket/pilot.dump
```

İkinci komut ayrı veritabanında geri yükleme provası yapar. Geri dönüş için
önceki onaylı SHA ve imajla şema uyumunu kontrol edin. Gerekiyorsa yedeği ayrı
veritabanına dönün ve doğrulamadan sonra bağlantı hedefini değiştirin.

## 5. Onaylı paketlerden otomatik güncelleme ve geri dönüş

İlk canlı sürüm çalıştıktan sonra systemd servisini root olarak çalıştırın. Bu servis root:root 0600 olan üretim dosyasını okur ve onaylı paketleri almak için sunucuda root hesabına ait GitHub CLI oturumu kullanır. Kurulum dizini farklıysa servis dosyasındaki çalışma ve komut yollarını buna göre düzenleyin.
Docker grup üyeliği ayrıcalıklıdır. GitHub Actions'a SSH veya OCI anahtarı
yükleme gerekmez.

```bash
sudo install -m 0644 infra/systemd/aisirket-oracle-update.service /etc/systemd/system/
sudo install -m 0644 infra/systemd/aisirket-oracle-update.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now aisirket-oracle-update.timer
systemctl list-timers aisirket-oracle-update.timer
```

Zamanlayıcı saatlik kontrol eder. Yalnızca patronun onay işinin başarıyla geçtiği
`main` paketlerini ve mevcut sürümün ardılı olan commit'leri alır.
İmzayı, SHA'yı ve mimariyi doğrular. Uygulama ve worker durduktan sonra
PostgreSQL'i yeni bir veritabanına kopyalar. Migrasyonlar kopyada çalışır.
Aday sürüm hazır olmazsa önceki imaj ve veritabanı açılır. Başarısız SHA
yeniden denenmeden önce operatör incelemesine alınır. Anahtar veya ücretli çağrı
otomatik etkinleştirilmez.

Aktif imaj ve veritabanı seçimi `/var/lib/aisirket/oracle-release.env`
dosyasına atomik yazılır. Sonraki yedekler aktif veritabanını okur. Eski
veritabanı, yerel imaj ve indirilen paketler saklanır. Disk koşulu geçmezse
sürüm değişmez. Saklanan verileri doğrulanmış yedek ve ayrı onay olmadan silmeyin.
Güncelleme kısa bakım kesintisi oluşturur. Yeni sürüm açıldıktan sonra gelen
yazılar eski veritabanına kendiliğinden taşınmaz. Bu nedenle sonradan yapılan
manuel geri dönüşte yeni veriler ayrıca uzlaştırılır.

İlk kurulumdaki Compose ve systemd dosyalarının kendisi, işletim checkout'unda
ayrı operatör incelemesiyle güncellenir. Otomatik yol imzalı uygulama imajını
dağıtır ve mevcut altyapı ayarlarını kullanır.

## 6. EVREN salt okunur, doğrudan bağlantı

Bu adımı **Oracle sunucusunda** ve deployment onayından sonra çalıştırın.
İlk komut anahtar gerektirmeden OpenAPI'ye bağlanır. İkinci komut yalnızca
model, kota ve şart GET isteklerini çalıştırır. TLS doğrulaması açıktır,
HTTP proxy değişkenleri yok sayılır ve anahtar yalnızca korumalı env dosyasından
okunur. Normal kurulum `EVREN_ENABLED=false` ve `PAID_API_ENABLED=false` ile başlar.

```bash
AISIRKET_TARGET=oracle bash scripts/server-compose.sh run --rm --no-deps \
  --entrypoint python worker -m backend.evren --direct --openapi-only
AISIRKET_TARGET=oracle AISIRKET_EVREN_WORKER=1 bash scripts/server-compose.sh \
  run --rm --no-deps --entrypoint python worker -m backend.evren --direct
```

EVREN anahtarı ikinci adımda `/etc/aisirket/evren.env` dosyasına yerel olarak eklenir. Bu dosya `root:1000 0640`, `production.env` ise `root:root 0600` kalır.
Şart kabulü, çıkarım, gerçek CR harcaması veya ücretli çağrı bu komutların
kapsamında değildir.
