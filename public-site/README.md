# ButikAI genel web sitesi

Next.js 16.5 / React 19 tanıtım sitesi; AI Company OS yönetim panelinden ayrıdır.
Yayındaki `butikai-app.vercel.app` projesinin kaynakları Vercel deployment
`dpl_2NjZzZcbv1ZRRHqdupoXmgCM3QDU` üzerinden 4 Aralık 2026'da kurtarıldı.
Deployment metadata kaynak commit'i `ffb980d5e3f39354ff7766973ffc1742d0b5140c`
olarak bildiriyordu; Vercel projesinin GitHub bağlantısı yoktu. Bu klasör artık
`yunussvnc/aisirket` içinde sürümlenir. Gerçek `.env` dosyası indirilmedi.

## Geliştirme ve doğrulama

```
npm ci
npm run dev
npm run lint
npm run build
npm start -- --hostname 127.0.0.1 --port 3092
```

Python Playwright kurulu bir ortamdan, e-posta kimlik bilgisi OLMAYAN yerel
üretim sunucusuna karşı `python tests/browser_acceptance.py` çalıştırılır.
Başarı/hata arayüzü ağ taklidiyle denenir; gerçek SMTP gönderimi sayılmaz.
Gerçek gönderim ayrıca kendi alıcı adresinde kabul edilmelidir.

Örnek siteler: `python scripts/build_client_sites.py` ardından
`python scripts/export_examples.py` önizlemeleri `public/ornekler` altına kopyalar.
`/ornekler` galerisi yalnız 6 kurgu sektör demosunu listeler. Salon önizlemeleri
`/ornekler/<slug>` adresinde listelenmez, X-Robots-Tag ve meta ile noindex kalır;
bağlantı yalnız ilgili işletmeye gönderilir.

Ana sayfa sahne motoru için aynı sunucuya karşı `node tests/home-cine-browser.mjs`
çalıştırılır (Chrome gerekir). Sahne fotoğrafları `public/scenes`, künyeleri
`src/config/scene-credits.json`; fontlar ve OFL lisansları `public/fonts` altındadır.

## E-posta

Genel adres: `yunusemree.sevinc@gmail.com`. İletişim ve veri silme sayfaları
aynı yapılandırmayı kullanır. Yalnız sunucuya `GMAIL_ADDRESS` ve
`GMAIL_APP_PASSWORD` uygulama şifresi verildiğinde Gmail SMTP465/TLS kullanılır.
Alternatif olarak mevcut Resend yapılandırması desteklenir; Gmail önceliklidir.
`CONTACT_TO_EMAIL` sabit sunucu ayarıdır, ziyaretçi alıcı seçemez; ziyaretçi
adresi yalnız Reply-To olur. Sırları NEXT_PUBLIC değişkenlerine koymayın.
Taşıyıcı yoksa 503; başarısızlıkta taslak korunur, başarı taklidi yapılmaz.
IP başına 5/15 dakika ve tek süreç toplam 15/15 dakika sınırı var; çoklu
replikada ortak sayaç gerekir. Belirsiz SMTP hatası otomatik yeniden denenmez.

## Oracle ve alan adı

`deploy/compose.yaml` ayrı proje ve ağ kullanır; site yalnız 127.0.0.1:8092'ye
açılır. `SITE_MAIL_ENV` yalnız site için seçilmiş Gmail anahtarlarını içeren,
root600 dosyaya işaret etmelidir; AI OS'nin tüm ortamını bu servise vermeyin.
`SITE_RELEASE`, `PUBLIC_SITE_URL`, `SITE_DOMAIN`, `ORACLE_LAN_IP` gereklidir.
Üretim Docker çıktısı `standalone/server.js` ile çalışır.

Alan adı alınmadan `edge` profili açılmaz. Alan adı DNS A kaydı Oracle IP'sine
yönlendirilir; OCI güvenlik listesinde TCP80/443 izinleri ayrıca kontrol edilir.
`docker compose --profile public up -d` yalnız bu siteyi yayınlar. Caddy,
Oracle LAN adresine bağlanır; Tailscale443/özel panel ve Funnel8443 Instagram
yollarına dokunmaz. İstemcinin X-Real-IP başlığı proxy tarafından değiştirilir.
Alan adı değişince PUBLIC_SITE_URL build arg ile yeniden derleme gerekir;
NEXT_PUBLIC değerleri üretim derlemesine gömülür.

Geri dönüş: önceki `SITE_RELEASE` ve aynı alana ait önceki build ile yalnız
website servisini yeniden oluşturun; mevcut sertifika volume'lerini silmeyin.
Genel erişimi kapatmak için yalnız bu Compose projesinin `edge` servisini durdurun.
Alan adı satın alma ve otomatik yenileme somut fiyat onayından sonra yapılır.

## Yorum Asistanı (`/yorum-asistani`)

Küçük işletmeler için çoklu kaynak yorum kutusu + marka sesiyle cevap taslağı.
Sayfa site içindedir; başlık ve alt bilgi site şablonunu kullanır, gövde koyu sıcak
paletle (14px köşe, ince kenarlık, tek vurgu rengi) 900px ve 600px kırılımlarında çalışır.

Uç noktalar (hepsi yalnız sunucu tarafında çalışır):

- `GET /api/review/health` — aktif sağlayıcı, mod (`live`/`demo`), anahtarların var/yok durumu, modeller ve limitler.
- `POST /api/review/demo` — ücretsiz örnek cevaplar; hiçbir API anahtarı kullanmaz (her zaman mock).
- `POST /api/review/generate` — gerçek model veya mock; IP başına günlük 30 istek (varsayılan),
  tüm site için günlük 300 istek üst sınırı, %80 kullanımda `X-RateLimit-Warning: true` ve uyarı.
  Yanıt meta'sında tahmini maliyet (`estimated_cost_usd`), token sayısı ve kalan hak döner.
- `POST /api/review/lead` — erken erişim formu; site talepleriyle aynı `data/leads.jsonl` dosyasına
  yazılır ve worker tarafından CRM'e aktarılır (konu: `Yorum Asistanı — Erken Erişim`).

AI katmanı (`src/lib/review-ai.ts`):

- `REVIEW_AI_PROVIDER=auto|claude|gemini|mock` (varsayılan `auto`). Anahtar yoksa otomatik mock/demo moduna düşer
  ve arayüzde "Demo modu" uyarısı görünür; anahtar eklenince aynı arayüz gerçek modele geçer.
- Claude: `https://api.anthropic.com/v1/messages` (`anthropic-version` başlığı, `system` ayrı alan),
  varsayılan model `claude-haiku-5-5` (`REVIEW_CLAUDE_MODEL`).
- Gemini: `generativelanguage.googleapis.com/v1beta` `generateContent`, varsayılan model
  `gemini-3.5-flash-lite` (`REVIEW_GEMINI_MODEL`). Birincil model 429/5xx veya zaman aşımı verirse
  kısa beklemeyle bir kez daha denenir, sonra yedek modele geçilir: `gemini-3.1-flash-lite`
  (`REVIEW_GEMINI_FALLBACK_MODEL`, `none` ile kapatılır). Toplam deneme bütçesi 32 sn; hepsi
  başarısız olursa yanıt demo moduna düşer (`meta.fallback: "provider_error"`).
- Anahtarlar yalnız sunucu ortamından okunur (`REVIEW_ANTHROPIC_API_KEY` / `REVIEW_GEMINI_API_KEY`);
  istemciye, yanıta veya loga yazılmaz. Model yanıtındaki code fence ve fazla metin toleransla temizlenir.
- Sistem istemi: iade/indirim/kargo/teslim tarihi sözü yok, müşteri suçlanmaz, yorumla aynı dil, 40–90 kelime,
  cevaplar yorum sırasında, yalnız `{"replies":[...]}` JSON'u. Marka sesi metni kopyalanmaz.
- Yorum metinleri saklanmaz, loglanmaz, analitiğe gönderilmez; sayaçlar yalnız gün + adet tutar
  (bellek içi; süreç yeniden başlayınca sıfırlanır).

SEO sayfaları: `scripts/generate-seo.js` (10 sektör × 4 şablon = 40 sayfa) `public/seo/yorum-asistani/`
altına statik HTML üretir; `npm run build` önce bu betiği çalıştırır. Her sayfada benzersiz title, description,
canonical, örnek yorum + cevap ve ana siteye CTA vardır; sitemap'e otomatik eklenir.
**Bu sayfalar içerik iskeletidir; örnek yorum ve cevaplar kurgudur.** Yayında gerçek sektör içeriğiyle
değiştirilmesi veya genişletilmesi gerekir. Yeni sayfa eklemek için `src/config/review-seo.json` düzenlenip
`npm run seo:reviews` çalıştırılır.

Yerel kabul: sunucu açıkken `node tests/review-browser.mjs` (Chrome gerekir).
