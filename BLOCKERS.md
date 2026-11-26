# Sınırlar

Uzak depo başlangıçta boştu. Yerel commit'i göndermek ayrı patron onayı gerektirir.
Canlı model ve harici platform entegrasyonları doğrulanmadı. Uygun fazda var olan
kimlik bilgisi bağları kontrol edilmeli. Canlı dağıtım ve ücretli işlemler onay bekler.

- EVREN canlı doğrulaması BLOCKED. Resmî OpenAPI adresinde bulut proxy
  tüneli 403 döndürdü. EVREN alan adı taslağa eklendi. Çalışan ortamda
  erişim ve yerel .env anahtarı henüz mevcut değil. Model fiyatı,
  ücretsiz bitiş tarihi, token kotası ve şart kabulü doğrulanmadı.
- İlk 10 gerçek işletme BLOCKED. İzinli CSV veya çalışan SerpAPI erişimi yok.
  PostgreSQL, izin ve 10 kayıt sınırı testleri sentetik veride çalıştırıldı.

- Son yeniden denemede EVREN proxy engeli devam etti. Gerçek Atlas
  çıkarımı, model kıyası ve gerçek departman sonucu BLOCKED.
- Hetzner canlı kurulumuna başlanmadı. Ayrı VPS satın alma ve dağıtım
  onayı bekleniyor.
