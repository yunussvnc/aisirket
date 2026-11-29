# Otonom İş Gücü — Teslim ve Dağıtım Uygunluk Raporu

Dal: `feature/autonomous-workforce`. Taban: güncel `main` (`3b15959`, Codex'in
sanal ofis + EVREN birleştirmesi) dalın atasıdır. Bu dalda main birleştirmesi,
üretim dağıtımı, gerçek API çağrısı ve ücretli işlem **yapılmadı**. Patron
kararıyla main birleştirmesi, Oracle dağıtımı ve gerçek EVREN testi Codex'tedir.

## Çalışma yöntemi
Her faz: geliştirme (Sonnet alt ajanı) → otomatik testler → bağımsız denetim
(ayrı Opus alt ajanı) → düzeltme → yeniden denetim → commit. Alt ajanlar
`model=sonnet` / `model=opus` parametresiyle istendi; servis edilen model
sürümü bu oturumdan doğrulanamaz. Orkestratör (bu oturum, `claude-opus-5-5`
olarak doğrulandı) her birleşimde testleri bağımsız yeniden çalıştırdı.
Ayrıntılı bulgu geçmişi: [REVIEW_REPORT.md](REVIEW_REPORT.md).

## Faz durumu

| Faz | Kapsam | Durum |
| --- | --- | --- |
| 1 | Ajan kimliği, yetki, kişiye özel görev | Kabul |
| 2 | Atlas orkestrasyonu (LLM planlayıcı + MOCK yedeği) | Kabul |
| 3 | Departmanların gerçek şirket verisiyle çalışması | Kabul |
| 4 | Çalışanlar arası kalıcı mesajlaşma, döngü sınırları | Kabul |
| 5 | Dijital toplantı odası ve ortak karar | Kabul |
| 6 | Çalışan kalıcı hafızası (PostgreSQL) | Kabul |
| 7 | Çoklu AI sağlayıcı gateway | Kabul |
| 8 | Planlı 7/24 operasyonlar (varsayılan kapalı) | Kabul |
| 9 | Yetki kontrollü araç yürütme, SerpAPI, Firecrawl | Kabul |
| 10 | Sanal ofis entegrasyonu | Kabul |
| Son kapsamlı denetim | Mimari + güvenlik, f0db590 | ACCEPT (Kritik/Yüksek 0); Orta/Düşük bulgular 549fe4b'de kapatıldı |

## Test sonuçları (549fe4b)
- pytest: **398 test + 155 alt kontrol geçti** (yerel PostgreSQL 16, Python 3.13).
- Ruff ve mypy (27 backend dosyası) temiz; `node --check` tüm `web/*.js`.
- `alembic check` taze veritabanında fark yok; 0012'ye geri alma veriyle doğrulandı.
- Chromium smoke (taze veritabanı): eski tüm akışlar + otonom hedef, personel
  etkinleştirme, MOCK rapor, onay, hafıza, toplantı, planlı işler, 390 px mobil.
- Son denetçi kara kutu: oturum gerektiren 74 `/api` yolunun tamamı oturumsuz 401;
  21 şirketler arası deneme 404/422; acil durdurma 7 farklı adımda askıda iş
  veya rezervasyon bırakmadı; `build_prompt` 300 bulanık girdide ≤12.000 bayt.

## Özellik sınıflandırması

**GERÇEK (bugün gerçek veritabanı verisiyle çalışır)**
- Görev kuyruğu üzerinden orkestrasyon, sınırlar, mesajlar, mutabakat/taramalar.
- 25 ajan profili, yetkiler, insan-yalnız işlemler; etkinleştirme/personel ataması;
  çalışan başına model, bütçe ve araç kısıtı; kalıcı hafıza.
- Toplantı durum makinesi ve patron kararları.
- Planlı işler: veritabanından sabah ve gün sonu raporları; araştırma/finans
  hedefleri; haftalık toplantı (hepsi varsayılan kapalı).
- İç okuma araçları: CRM, keşif, fırsatlar, finans, katalog, API kullanımı,
  görüşmeler (kişisel veri gizlenir), hafıza. İç taslak araçları: aday taslağı,
  teklif taslağı (onay bekler), rapor.
- Departman veri bağlamı; kayıtlı durumlardan türetilen sanal ofis; acil durdurma.

**GERÇEK ama yalnız sahte HTTP ile test edildi (varsayılan kapalı)**
- LLM gateway: EVREN, NVIDIA NIM, Gemini, Groq, OpenRouter, Ollama; circuit
  breaker, kota, eşzamanlılık, ücretsiz model zorunluluğu.
- SerpAPI `web.search` ve Firecrawl `web.fetch` (SSRF korumalı, günlük kota).

**MOCK (açıkça etiketli)**
- Sağlayıcı yokken ajan çıktıları, deterministik Atlas planı, toplantı turları,
  entegrasyonsuz araştırma çıktıları. MOCK hiçbir zaman `verified` olmaz.

**UYGULANMADI / ENTEGRE DEĞİL**
- Dış işlem yürütme: e-posta, WhatsApp, müşteriyle temas, reklam, satın alma,
  başvuru, GitHub yazma, n8n. Patron onayı yalnız kararı kaydeder.
- Playwright ve GitHub okuma araçları; onaylı toplantı kararlarından otomatik iş;
  sağlayıcı sağlık kontrolü için API rotası; anlık push (yalnız yoklama);
  vektör hafıza.
- Gerçek LLM ile canlı doğrulama: EVREN canlı çıkarımı henüz başarılı değil
  (Codex'in kontrollü testi bekleniyor).

## Oracle ARM64 dağıtım uygunluğu
- **Bağımlılık:** `requirements.txt` ve `Dockerfile` değişmedi; yeni paket yok.
- **Kaynak:** boşta worker döngü başına ~7 küçük sorgu, danışma kilidi 0;
  `/api/workforce/office` ~20 sorgu; arayüz sekme başına 15 sn'de bir yoklar.
  2 OCPU / 10 GB için uygundur.
- **Migration:** `alembic upgrade head` (0013 → 0019). Yalnız ekleme: 16 yeni
  tablo, eski tablolara yalnız boş bırakılabilir sütun (`provider_usage` +3,
  `tasks.meeting_id`). Önce yedek alın.
- **Migration numarası:** main'de 0013+ yok; main yeni migration alırsa birleştirme
  öncesi yeniden numaralandırma gerekir (WORKFORCE_API.md, "Migrasyon zinciri").
- **Güvenli varsayılanlar:** tüm planlı işler kapalı; dış işlem yürütülmez;
  sağlayıcı yapılandırılmazsa MOCK; `AI_TRUST_ENV` kapalı; Ollama yalnız loopback;
  `PAID_API_ENABLED=false` zorunlu.
- **Yapılandırma:** sağlayıcı ayarları yalnız ayrılmış yapılandırma dosyasındadır (worker'a salt okunur
  bağlanan `evren.env`, root:1000 0640, kapsayıcıda `/app/.env`; yerelde proje `.env`). Compose
  `environment:`, `production.env` ve süreç ortamı okunmaz; dosyaya `GROQ_*` gibi satırlar eklenerek yeni sağlayıcı
  açılır. `evren.env` içinde `EVREN_ENABLED=false` olduğu sürece EVREN kapalı
  kalır. Gerçek sağlayıcı açmadan önce şirket günlük token bütçesi
  (`PUT /api/token-budgets/0`) tanımlanmalıdır; tanımsızsa ajanlar MOCK kullanır.
- **Saat dilimi:** `python -c "import zoneinfo; zoneinfo.ZoneInfo('Europe/Istanbul')"`
  imajda çalışmalı; aksi hâlde yalnız zamanlama etkinleştirme 422 döner.
- **Geri alma:** worker'ı durdur → `scripts/workforce-rollback-prepare.sql` →
  `alembic downgrade 0012` → main `3b15959` sürümünü dağıt.

## Açık riskler ve sonraki işler
- Ücretsiz katman Gemini/Groq/NIM için patron beyanına dayanır (24 saatlik
  `*_FREE_VERIFIED_UNTIL`); yalnız OpenRouter model adıyla zorlanır.
- Entegrasyon kotaları dağıtım geneli (şirket başına değil).
- Dış işlem adaptörleri ve gerçek veri kaynakları bağlandıkça departman
  çıktıları MOCK'tan gerçeğe geçer; bu bağlantılar ayrı onay ister.
