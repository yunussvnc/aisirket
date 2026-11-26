# Maliyet kontrolü

Mevcut worker deterministik mock yürütür. Model API'si çağrılmadı. Ücretli model
kullanımından önce rezervasyon, işlem başına sınırlar ve bütçe denetimi gerekir.

## EVREN sıfır CR kapısı

`EVREN_ENABLED=true` tek başına çıkarımı açmaz. Ücretli erişim kapalı,
model adı açıkça seçilmiş ve güncel, en çok 24 saatlik sıfır-CR onayı
olmalıdır. İstek başına 800 çıktı tokenı istenir, giriş 4000 UTF-8 baytıyla
sınırlanır ve 8000 üzerinde bildirilen toplam token reddedilir. HTTP
zaman aşımı ve yanıt boyutu sınırı uygulanır. İş başına tek sağlayıcı
denemesi PostgreSQL'e önceden yazılır. Zaman aşımında veya proses kaybında
yeniden deneme yapılmaz, kullanım bilinmiyorsa boş kalır.

Canlı maliyet ve kota formatı henüz doğrulanmadı. Token telemetrisi sağlayıcının
döndürdüğü veridir. Güncelliğini yitiren fiyat veya şart doğrulaması ile
ücretsiz çağrı açılmamalıdır.
