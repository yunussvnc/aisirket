# Güvenlik

Parolalar rastgele salt ile scrypt kullanılarak saklanır. Patron oturumu imzalı,
süreli, HttpOnly ve SameSite=Strict çerez kullanır. JSON API patron gerektirir ve
şirket kimliği ile sorgulanır. Yerel Compose profili güvenilir makine içindir.
Canlı yayın öncesinde HTTPS, oturum iptali, hız sınırı, bağımlılık taraması ve
tenant bütünlüğü testi gerekir.

## Yerel güvenlik doğrulaması

Şirket sınırları ikinci kullanıcı ile API seviyesinde test edildi. Uygulama
paneli içerik güvenlik politikası ve önbellek başlıkları kullanır. İşletme HTML
analizi yalnızca verilen metni işler. İlan bağlantıları sunucudan ziyaret edilmez.
Mevcut bağımlılıklar pip-audit ile tarandı. Canlı sağlayıcı webhook'ları
ve harici bir güvenlik değerlendirmesi açık kalemlerdir.
