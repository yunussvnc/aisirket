# Güvenlik

Parolalar rastgele salt ile scrypt kullanılarak saklanır. Patron oturumu imzalı,
süreli, HttpOnly ve SameSite=Strict çerez kullanır. JSON API patron gerektirir ve
şirket kimliği ile sorgulanır. Yerel Compose profili güvenilir makine içindir.
Canlı yayın öncesinde HTTPS, oturum iptali, hız sınırı, bağımlılık taraması ve
tenant bütünlüğü testi gerekir.
