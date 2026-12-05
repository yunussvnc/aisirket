# ButikAI müşteri önizlemeleri

Atlas'ın kullanıcı tarafından paylaşılan 4 Aralık aday listesindeki 10 işletme.
Bu koleksiyon tasarım önerisidir; işletmelerin resmî web sitesi veya onayı değildir.

Üretim: `.venv/Scripts/python.exe scripts/build_client_sites.py` (depo kökünde).
Yerel inceleme: `.venv/Scripts/python.exe scripts/serve_client_sites.py`.
Sunucu yalnız loopback'te çalışır ve videolar için HTTP 206 parçalı istekleri destekler.
Adres: http://localhost:8766/ . Vercel proje kökü `client-sites`, statik çıktı `public`.

Bilgiler `clients.json` içinde kaynaklarıyla tutulur. Fotoğraf/video lisans ve kaynakları
`public/assets/credits.json` içinde; tüm fotoğraf ve videolar temsili Pexels materyalidir.
Gerçek salon fotoğrafı, kesin hizmet listesi, fiyatlar, çalışma saatleri ve işletme
yetkili onayı yayımdan önce tamamlanır. Taslak randevu aracı veri saklamaz veya mesaj
göndermez. İletişim numaraları kullanıcı listesindendir; WhatsApp üyeliği doğrulanmadı.

Bu klasör ayrı bir statik pakettir. Mevcut ButikAI sitesi veya özel paneli değiştirmez.
Canlı dağıtım ve müşteriye gönderim henüz yapılmadı. Gerçek kabul sonuçları
`ACCEPTANCE.md` ve `review/` içinde; Taste Skill görünüm denetiminin açık bulguları
işlev testlerinden ayrı raporlanır. Atlas şirket hafızasına aktarım,
sunucu bağlantısı sağlandığında ayrıca doğrulanmalıdır; yerel proje hafızası ayrıdır.
