# Windows üzerinden Oracle kurulumu

Bulut çalışma ortamında Oracle TCP/22 bağlantısı reddedildi. Bu paket,
Windows makinenizin çalıştığını bildirdiğiniz SSH yolunu kullanır. SSH host
anahtarı Oracle Console'dan alınan ED25519 anahtarına sabitlenmiştir.
Yalnızca SSH istemcisi kimlik doğrulaması yapar. Özel anahtar Windows'taki
kendi dosyanızdan erişimi kısıtlanmış bir geçici dizine kopyalanır ve betik
çıkarken bu dizin silinir. Yüklediğiniz özgün dosya olduğu yerde kalır.

## Salt okunur bağlantı ve kapasite kontrolü

ZIP'i Windows'ta açın, PowerShell'de o dizine gidin. Betikler aynı dizinde kalmalıdır.

```powershell
.\oracle-windows.ps1 -Mode Check
```

Anahtar İndirilenler klasöründe farklı bir konumdaysa `-KeyPath` verin.
Bu adım sunucuya bağlanıp işletim sistemi, CPU, bellek, disk ve GitHub
HTTPS erişimini ölçer. Host anahtarı uyuşmazsa oturum açılmaz.

SSH ilk bağlantı ve el sıkışması için 20 saniye bekler ve bağlantı kurmayı
en fazla üç kez dener. Kurulmuş oturumda 15 saniyelik yanıtsızlık sonrası
canlılık isteği gönderir; üç yanıtsız istekten sonra bağlantıyı kapatır.
Bu ayarlar uzak komutu yeniden çalıştırmaz. Zaman aşımı sonrası kurulumu veya
güncellemeyi yinelemeden önce sunucudaki checkout SHA'sını, çalışan web/worker
imajlarının sürümünü ve servis sağlığını kontrol edin; bağlantının kopması
uzak işlemin tamamlanmadığını göstermez. Sabit host anahtarı doğrulaması korunur.

## Onaylı ilk kurulum

Oracle Console'da Home Region, aylık A1 OCPU/RAM ve toplam disk kotasını
doğrulayın. Sunucu hâlâ 4 OCPU ve 24 GB ise bu betik kurulum yapmaz.
Ücretsiz 7/24 hedefi için önerilen 2 OCPU ve 10 GB şekline geçişi Oracle
Console'da ayrıca onaylayın. Mevcut 100 GB boot diskini değiştirmek gerekmez,
hesaptaki toplam Always Free disk payını kontrol edin.

GitHub Actions'ta **Test ve Oracle ARM64 paketi → Run workflow** ile
istediğiniz `main` commit'inde `approve_oracle` seçin. Ortam incelemesi
varsa tamamlayın. Çalışmanın **Artifacts** bölümünden `oracle-arm64-approved`
paketini Windows'a indirin ve açın.

```powershell
.\oracle-windows.ps1 -Mode Install -ApprovedBundle 'C:\Yol\oracle-arm64-approved' -FreeQuotaChecked
```

Kurulum Ubuntu paketlerini günceller, Docker ve Compose kurar, saati
Europe/Istanbul yapar ve GitHub attestation ile SHA ve ARM64 imajını doğrular.
Sunucuda GitHub CLI kimlik doğrulaması gerekirse `ubuntu` hesabıyla
`gh auth login` yapın ve aynı komutu tekrar çalıştırın. Onaylı paket dışında
SSH özel anahtarı, yerel .env veya API anahtarı sunucuya aktarılmaz.

Üretim hesabı, veritabanı parolası ve oturum anahtarı sunucuda üretilir.
Panel yalnızca sunucu loopback arayüzünde HTTPS ile açılır. İlk erişimde
aşağıdaki tünel komutu genel TLS sertifikasını isteğe bağlı olarak alır.
Özel TLS anahtarı sunucuda kalır.

```powershell
.\oracle-windows.ps1 -Mode Tunnel -CertificatePath 'C:\Yol\aisirket-tunnel.pem'
```

Başka bir terminalden doğrulayın.

```powershell
curl.exe --cacert 'C:\Yol\aisirket-tunnel.pem' https://localhost:8443/health
```

HTTPS yönetim paneli için geçerli bir alan adı ve sertifika hazırlandığında
[Oracle dağıtım kılavuzunu](../../ORACLE_DEPLOYMENT.md) izleyin. Paneli önceden public
IP'ye açmayın. Yönetici parolasını güvenilir konsoldan
`/etc/aisirket/production.env` içindeki `BOSS_PASSWORD` alanından alın.
Parolayı sohbet veya loglarla paylaşmayın.

Bu alternatif paket için yerel sözdizimi, başlatma kontrolü ve uygunsuz
mimariyi engelleyen ön kontrol doğrulanır. Windows'ta gerçek SSH oturumu ve
Oracle VM üzerinde paket kurulumu ayrıca denenmelidir.

## Çalışan Oracle kurulumu için EVREN güncellemesi

GitHub'dan güncel `oracle-windows.ps1` ve `oracle-windows-bootstrap.sh`
dosyalarını aynı klasöre indirin. Bu sürüme ait `oracle-arm64-approved`
artifact dosyasını ayrı bir klasöre açın ve PowerShell'de şunu çalıştırın.

```powershell
.\oracle-windows.ps1 -Mode Upgrade -ApprovedBundle 'C:\Yol\oracle-arm64-approved' -FreeQuotaChecked
```

Güncelleme `production.env` dosyasını root:root 0600 olarak tutar. İlk
geçişte önceki EVREN ayarlarını ayrı `/etc/aisirket/evren.env` dosyasına
taşımak üzere kopyalar. Ayrı dosya zaten varsa içeriğini korur ve yalnızca
izinlerini root:1000 0640 olarak düzeltir. Worker bu ayrı dosyayı salt okunur
bağlar. Süresi dolmuş sıfır CR onayını güncelleme yenilemez.

Mevcut veritabanı silinmez. Aday sürüm veritabanının ayrı kopyasında denenir.
Hazırlık hatasında önceki imaj ve veritabanı açılır. Başarılı geçişten sonra
sağlık kontrolünü SSH tünelinden yenileyin. Önceki EVREN zaman aşımı, görevde
açık biçimde `EVREN · Zaman aşımı · MOCK plana geçildi` olarak görünür.
