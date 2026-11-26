# AI Company OS Oracle dağıtım raporu

26 Kasım 2026 · ai-company-server · Amsterdam

## Kurulum durumu

Faz 1 engelli. `ubuntu@152.70.62.56` için TCP/22 normal çalışma ortamında
ve onaylı dış sandbox testinde `Connection refused` döndürdü. SSH banner'ı
ve host anahtarı alınamadı. Güvenilir host parmak izi bekleniyor. Yüklenen
özel anahtar bu çalışma sırasında indirilmedi, açılmadı veya sunucuya gönderilmedi.

Faz 2–7 sunucuda yürütülmedi. İşletim sistemi, disk, mimari, internet, Docker,
migration, HTTPS, servis izleme, yeniden başlatma ve geri yükleme henüz Oracle
VM üzerinde doğrulanmadı. Sunucuda değişiklik yapılmadı.

## Yönetim paneli ve servisler

Oracle VM üzerinde çalışan panel veya servis doğrulanmadı. Planlanan kurulum
dizini `/opt/ai-company-os`. Geçerli HTTPS sertifikası hazır olana kadar yönetim
erişimi için loopback ve SSH tüneli kullanılacak. PostgreSQL ile FastAPI iç ağda
kalacak. İlk kurulumda ücretli sağlayıcılar, gerçek otomasyon ve dış iletişim kapalı
kalacak.

## Doğrulanmış sürüm ve testler

GitHub `main` SHA'sı `6d665daec7e459372232258f58ac3d75cb93eae3`.
[GitHub Actions koşusu](https://github.com/yunussvnc/aisirket/actions/runs/45851001810)
bu SHA için test ve native ARM64 işlerinin geçtiğini gösteriyor. PostgreSQL,
FastAPI, worker, scheduler, HTTPS, yedek geri yükleme, rollback ve Chromium
testleri CI ortamında geçti. `approve-oracle` işi atlandı. Onaylı canlı
paket bu koşuda oluşturulmadı.

Yerel arayüz geliştirmeleri çalışma ağacında duruyor. Bu teslimde sunucuya
veya GitHub'a aktarılmadı. Mevcut Compose profilleri okundu ve değişiklikler
korundu.

## Kapasite ve maliyet

Beyan edilen kapasite 4 OCPU, 24 GB RAM ve 100 GB disk. Gerçek CPU, bellek ve
disk kullanımı SSH engeli nedeniyle ölçülemedi. 31 gün kesintisiz çalışan
4 OCPU ve 24 GB VM, 2.976 OCPU-saat ve 17.856 GB-saat tüketir. Oracle'un
yayımladığı 1.500 OCPU-saat ve 9.000 GB-saat sınırlarıyla bu şekil 7/24
Always Free kullanımına uygun görünmüyor. 100 GB disk tek başına 200 GB
toplam limit içinde kalır. Hesabın diğer diskleri ve ücret durumu konsolda
kontrol edilmeli. Sunucu şekli değiştirilmedi, yeni kaynak oluşturulmadı.

[Oracle Always Free limitleri](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

## Entegrasyonlar, güvenlik ve yedekler

Bu VM üzerinde aktif sağlayıcı yok veya henüz doğrulanmadı. Yerel geliştirme
ortamında EVREN ve SerpAPI anahtarlarının salt okunur doğrulaması daha önce geçti.
Bu anahtarlar Oracle VM'ye aktarılmadı. NVIDIA canlı desteği bu sürümde
doğrulanmadı. Sağlayıcı çağrısı, müşteri mesajı veya CR harcaması yapılmadı.

SSH parola ve root ayarları, firewall ve çıkış politikası değişmedi.
Oracle yedekleri henüz kurulmadı. Üretim hedefinde korumalı günlük PostgreSQL
yedekleri için `/var/backups/aisirket` kullanılabilir. Saklama süresi disk
kullanımı ve doğrulanmış geri yükleme testiyle belirlenecek.

## Devamı engelleyen noktalar

1. Oracle Console'da instance `Running`, public IP ve VNIC eşleşmesi
   ile TCP/22 erişimi doğrulanmalı. Güvenilir konsolda SSH servisi ve dinleme
   durumu kontrol edilmeli. SSH erişimi yönetici kaynağıyla kısıtlanmalı.
2. Konsol üzerinden üretilen ED25519 sunucu parmak izi ağ üzerinden alınan
   anahtarla karşılaştırılmalı.
3. 7/24 ücretsiz hedef için shape ve mevcut kota teyit edilmeli. Gerekirse
   2 OCPU ve 10 GB seçeneğine geçiş ayrıca onaylanmalı.
4. Canlı paket için `oracle-production` onayı ve doğrulanabilir paket
   gerekir. Kurulum ve güncelleme komutları [Oracle kılavuzunda](../../ORACLE_DEPLOYMENT.md).

## Güvenilir SSH anahtarı sonrası tekrar

Oracle Console'dan sağlanan ED25519 açık anahtarının SHA256 değeri eşleşti.
Sabit anahtarla TCP/22, normal ve onaylı ağ ortamlarında tekrar denendi ve
`Connection refused` döndü. SSH el sıkışması ve kullanıcı kimlik doğrulaması
başlamadı. Özel anahtar indirilmedi. Windows alternatif paketi hazırlandı.
[Windows kurulum kılavuzu](ORACLE_WINDOWS_FALLBACK.md)

Alternatif pakette PowerShell betiği ayrıştırıcıyla, Bash betiği
`bash -n` ile kontrol edildi. Mevcut Linux ortamında salt okunur ön kontrol
GitHub HTTPS 200 aldı ve ARM64 olmayan makinede kurulum aşaması reddedildi.
ZIP bütünlüğü doğrulandı. Windows veya Oracle üzerinde kurulum çalıştırılmadı.
