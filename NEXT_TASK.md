# Sıradaki iş

Yeni oturumda önce `HANDOFF.md`, `WORKFORCE_RELEASE_REPORT.md`, `NEXT_TASK.md`
ve `REVIEW_REPORT.md` oku. Tamamlanan işleri tekrar yapma.

## Durum (29 Kasım 2026)
- Otonom iş gücü Faz 1-10 `main`de (PR #2, `fb31f6f`) ve **Oracle üretimine
  dağıtıldı** (HANDOFF.md). Native ARM64 CI ve yerel doğrulamalar geçti.
- Dağıtım sonrası kontrollü kabul yapılmadı: panelde otonom hedef akışı üretimde
  henüz denenmedi. Üretimde sağlayıcı yapılandırılmadığı için çalışanlar MOCK çalışır.

## Sıradaki işlemler
1. SSH anahtarını yenile: sohbete yüklenen `ssh-key-2026-11-26` anahtarı yerine
   Oracle Console'dan yeni çift üret, sunucuda `authorized_keys`i güncelle.
2. Üretimde MOCK kabul: panelden (SSH tüneli) Kadıköy hedefini ver, Elif/İrem'i
   etkinleştir, MOCK etiketli sonucu ve patron onayını doğrula. Üretim verisi
   ekler; patron onayı gerekir.
3. Gerçek EVREN: ayrı patron onayıyla tek, minimal çıkarım (EVREN_CLAUDE_REVIEW.md);
   ücretsiz dönem 1 Aralık 2026'da bitiyor, önce fiyat/şart GET kontrolü.
   Sağlayıcı ayarları yalnız sunucudaki `evren.env` dosyasında tutulur.
4. Gerçek veri kaynakları (SerpAPI/Firecrawl) ve dış işlem adaptörleri ayrı onayla.

## Kurallar
Ücret, canlı dağıtım ve dış iletişim patron onayı ister. Force push yok.
Üretim verisi silinmez; eski veritabanı, imaj ve yedekler saklanır.
