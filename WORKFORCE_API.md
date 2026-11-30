# İş Gücü ve Sanal Ofis API Sözleşmesi

Tüm uç noktalar patron oturum çerezi ister (`401` aksi hâlde) ve yalnız
oturumdaki şirketin verisini döndürür (başka şirket kaynağı `404`).
Gerçek zamanlılık şu an **yoklama** ile sağlanır (önerilen 10–15 sn, sekme
görünürken). Hiçbir uç nokta tahmini ilerleme yüzdesi üretmez.

## Hedefler

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| POST | `/api/workforce/goals` | `{instruction, max_agent_calls?≤30, max_messages?≤200, token_budget?≤500000, max_tool_calls?≤20 (varsayılan 6)}` → `201 {id}` |
| GET | `/api/workforce/goals` | Son 50 hedef: `id, instruction, status, plan_source, items` |
| GET | `/api/workforce/goals/{id}` | Sınırlar, kullanım, iş öğeleri, sentez raporu |
| GET | `/api/workforce/goals/{id}/messages` | Hedefin tüm şirket içi mesajları |
| POST | `/api/workforce/goals/{id}/cancel` | Patron iptali; kuyruk/çalışan görevler iptal, hedef `stopped`, aksi `409` |
| POST | `/api/workforce/goals/{id}/decision` | `{decision: approved\|rejected, note?}`; yalnız `awaiting_approval` iken, aksi `409` |

Acil durdurma: çalışan iş öğesi olan hedef `stopped` olur (eksik sonuç onaya
sunulmaz); yalnız kuyrukta bekleyen hedefler durdurma kaldırılınca sürer.

Hedef durumları: `planning`, `running`, `needs_staffing`, `synthesizing`,
`awaiting_approval`, `approved`, `rejected`, `failed`, `stopped`.

İş öğesi: `id, key, title, instruction, skill, department, employee_id, employee,
status, depends_on[], parent_id, depth, output, output_source (MOCK/…),
verified, review_status, review_note, tokens_used, completed_at`.
Durumlar: `blocked` (bağımlılık bekliyor), `unstaffed` (etkin çalışan yok),
`queued`, `running`, `done`, `failed`, `cancelled`.

## Ajanlar

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| GET | `/api/workforce/agents` | 25 profil + `metrics` |
| GET | `/api/workforce/agents/{id}` | Profil, `state`, `current_item`, `history` (30), `messages` (50), `metrics` |
| PUT | `/api/workforce/agents/{id}/active` | `{active}`; yalnız patron. Etkinleşince personel bekleyen işler atanır |
| PUT | `/api/workforce/agents/{id}/budget` | `{daily_token_limit}`; yalnız patron |

`metrics`: `completed, failed, open, accepted, success_rate (null=veri yok),
tokens_today, calls_today` (UTC günü).

`GET /api/workforce/agents/{id}` ayrıca `memory_count` ve `verified_memory_count`
döner (arşivli ve süresi dolmuş kayıtlar sayılmaz).

### Çalışan hafızası (Faz 6)

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| GET | `/api/workforce/agents/{id}/memories` | En yeni 100 arşivsiz kayıt: `id, kind, content, source, source_ref, verified, consent_confirmed, goal_id, work_item_id, created_at, expires_at` |
| POST | `/api/workforce/agents/{id}/memories` | `{kind: business_rule\|company_fact\|customer_fact, content (1-1000), consent_confirmed?}`; yalnız patron (`memory:write`); `source=PATRON`, `verified=true`; 201 |
| DELETE | `/api/workforce/agents/{id}/memories/{memory_id}` | Yumuşak silme (`archived=true`); yalnız patron |

Hatalar: `customer_fact` için `consent_confirmed=true` yoksa 422; içerik API
anahtarı desenlerinden (`sk-`, `Bearer `, `AIza`, `gsk_`, `nvapi-`) birini
içeriyorsa 422; başka şirketin çalışanı/kaydı 404; oturum yoksa 401. Görev
özetleri (`task_summary`) otomatik yazılır, API ile eklenemez. MOCK kaynaklı
kayıtlar `verified=false` kalır.

### Toplantı odası (Faz 5)

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| POST | `/api/workforce/meetings` | `{topic (1-300), agenda[] (en çok 8 x 200), participant_ids?, goal_id?, max_rounds? (1-3, varsayılan 2), token_budget? (1000-200000, varsayılan 30000)}`; 201 `{id}`. Yalnız patron (`meetings:decide`). Varsayılan katılımcılar: Atlas (başkan) + etkin departman müdürleri. |
| GET | `/api/workforce/meetings` | Son 50 toplantı: `id, topic, status, goal_id, round, rounds_done, max_rounds, source, created_by, created_at, concluded_at` |
| GET | `/api/workforce/meetings/{id}` | Özet alanlarına ek: `agenda, summary, note, participants[{employee_id,name,role}], turns[{round, turns[{id,employee_id,employee,content,source,created_at}]}], decisions[{id,kind,content,owner_employee_id,owner,due_hint,requires_patron,status}], usage{agent_calls,max_agent_calls,tokens_used,tokens_reserved,token_budget}` |
| POST | `/api/workforce/meetings/{id}/cancel` | Çalışan görevleri iptal eder; yalnız patron; bitmiş toplantıda 409 |
| POST | `/api/workforce/meetings/{id}/decisions/{decision_id}` | `{status: approved\|rejected}`; yalnız `requires_patron` veya `approval_required` maddeler için, `open` iken bir kez; aksi 409 |

`status`: `scheduled, running, concluded, cancelled, failed`. Her tur kaydının
`source` alanı `MOCK` (model çağrısı yok; metin `[MOCK] ... toplantı görüşü`),
sağlayıcı etiketi (örn. `GROQ`) veya `SISTEM` (atlanan/başarısız tur) olur.
`MOCK` kaynaklı tutanakta tek madde vardır: "Patron incelemesi"
(`approval_required`, `requires_patron=true`).

Hatalar: pasif çalışan 422 (hiçbir zaman eklenmez/etkinleştirilmez); başka
şirketin çalışanı, hedefi, toplantısı veya kararı 404; oturum yoksa 401.
Onaylanan karar hiçbir iş öğesi, mesaj veya dış işlem oluşturmaz.

### Planlı operasyonlar (Faz 8)

Zamanlamalar şirket başına altı tür için vardır ve **varsayılan kapalıdır**:
`morning_report`, `daily_lead_research`, `daily_opportunity_research`,
`eod_department_reports`, `weekly_finance_review`, `weekly_strategy_meeting`.
Hepsi yalnız patrondur (`schedules:write`); oturum yoksa 401, bilinmeyen tür 404.

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| GET | `/api/workforce/schedules` | `[{kind, label, enabled, hour, minute, weekday, timezone, max_agent_calls, token_budget, last_run_at, next_run_at}]` |
| PUT | `/api/workforce/schedules/{kind}` | `{enabled, hour (0-23), minute (0-59), weekday? (0=Pazartesi..6), max_agent_calls? (1-30), token_budget? (0-200000)}`; haftalık türlerde `weekday` zorunlu, günlüklerde verilemez; geçersiz değer 422; açılınca `next_run_at` hesaplanır |
| GET | `/api/workforce/schedules/{kind}/runs` | Son 30 kayıt: `{id, period_key, status (created\|skipped\|failed), goal_id, meeting_id, report, note, created_at}` |
| POST | `/api/workforce/schedules/{kind}/run-now` | Anında çalıştırır (anahtar `manual-<UTC dakika>`); **kapalı zamanlamada da çalışır** (açık patron işlemi; zamanlamayı etkinleştirmez); aynı zamanlama için iki manuel çalıştırma arasında en az 10 dakika olmalı, aksi halde 409 ("Bu zamanlama için manuel çalıştırmalar arasında en az 10 dakika olmalı"); acil durdurmada `skipped` kayıt |

Dönem anahtarı yerel takvime göredir (`2026-11-29` / `2026-W48`); dönem başına en
çok bir kayıt vardır ve kaçırılan dönemler doldurulmaz. Rapor türleri LLM
çağrısı yapmaz; araştırma/finans türleri normal hedef, strateji türü normal
toplantı oluşturur (bütçe, acil durdurma ve patron onayı geçerlidir). Önceki
çalışmadan açık hedef/toplantı sürüyorsa yeni dönem `skipped` olur.
`weekly_finance_review` hedefi, sistem kayıtlarındaki finans ve token rakamlarını "Kayıtlı veriler" bloğu olarak
talimata ekler ve canlı veri uydurma yasağını taşır; `eod_department_reports` departman token toplamına
toplantı/Atlas çağrılarını (ProviderUsage) ayrıca gösterir ve "Genel Müdürlük (Atlas)" satırı ekler.

**Eski tek talimatlı zamanlayıcı** (`PUT /api/operations/schedule`) Faz 8 zamanlamalarıyla değiştirilmiştir: şirkette
herhangi bir Faz 8 zamanlaması etkinken eski zamanlayıcı hedef oluşturmaz (dönem atlanır, `legacy_schedule_skipped`
olayı loglanır); hepsi kapanınca eski davranış sürer. Boşta worker döngüsü ve mutabakat taramaları, yapılacak iş yoksa
danışma kilidi almaz.

`GET /api/workforce/office` yanıtına `schedules: [{kind, enabled, next_run_at}]` ve `legacy_suppressed` eklenir.

**Eski zamanlayıcı görünürlüğü:** `GET /api/operations` yanıtında `legacy_configured`, `legacy_suppressed` ve
`suppressed_by` (etkin Faz 8 türleri) bulunur. Faz 8 zamanlaması etkinken `PUT /api/operations/schedule` `409`
verir; eski zamanlayıcı tanımlıyken bir Faz 8 zamanlamasını açmak `409` verir, `replace_legacy: true` ile
eski zamanlayıcı açıkça temizlenir (`legacy_schedule_replaced` loglanır).

### Araçlar ve entegrasyonlar (Faz 9)

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| GET | `/api/workforce/tools` | Araç kaydı: `[{id, title, access (read\|write\|external), requires_approval, executes, provider, arguments, human_action, integration{provider, configured, status (internal\|configured\|not_configured\|not_integrated), daily_limit?, calls_today?}}]` |
| GET | `/api/workforce/tool-calls?goal_id=&status=` | Son 100 araç çağrısı (şirket kapsamlı): `id, goal_id, work_item_id, employee_id, employee, tool, access, status, arguments, result_summary, source, error_code, follow_up_item_id, created_at, finished_at`; başka şirketin `goal_id` değeri `404`, geçersiz `status` `422` |
| POST | `/api/workforce/tool-calls/{id}/decision` | `{status: approved\|rejected}`; yalnız patron (`tools:approve` insan-yalnız işlemdir); yalnız `awaiting_approval` iken, aksi `409`; yabancı şirket `404` |

Departman veri bağlamı satırları (`done`/`SYSTEM`, `arguments={"context": true}`) `/tool-calls` listesinde
yalnız `?context=true` ile görünür ve `tool_usage`/`tool_calls_today` sayaçlarına ve hedefin araç sınırına
sayılmaz. `PUT /api/workforce/agents/{id}/tools` `{denied: [araç kimlikleri]}` (yalnız patron,
`permissions:write`) bir rol aracını çalışan için açıkça yasaklar (`profile.forbidden`); bilinmeyen araç `422`,
yabancı şirket `404`; çalışan ayrıntısı `denied_tools` listesini içerir. Parametre adı key/token/secret/password
içeren değerler içeriğine bakılmadan `[gizlendi]` saklanır.

Hedef ayrıntısına `limits.max_tool_calls` ve `tool_usage{tool_calls, denied, pending_approvals}`
eklenir (`usage` alanı değişmedi). Çalışan ayrıntı/listesindeki `tools`, çalışma anında hesaplanan
etkin araçlardır (güncel rol kataloğu ∪ kayıtlı liste − yasaklı − insan-yalnız işlemler);
`metrics.tool_calls_today` bugünkü araç çağrı sayısıdır.

Erişim sınıfları:
- `read`: `crm.read_leads`, `discovery.read_businesses`, `opportunities.read` (isteğe bağlı `skills` ile
  gerçek beceri eşleştirme), `finance.read_summary`, `sales.read_catalog` (hizmet kataloğu ve asgari fiyatlar),
  `finance.api_usage` (bugünkü sağlayıcı bazlı token kullanımı), `support.read_conversations` (müşteri
  görüşmeleri; opt-out hariç, e-posta/telefon gizli), `memory.read`, `web.search` (SerpAPI), `web.fetch` (Firecrawl); `playwright.read` ve `github.read`
  listelenir ama adaptörü yoktur (`not_integrated`).
- `write` (yalnız dahili taslak/kayıt; dış etkisi yok): `crm.create_lead_draft` (yalnız şirketin mevcut
  işletmesinden CRM adayı; işletme uydurulmaz, onay gerektirmez), `crm.draft_proposal` (teklif `awaiting_approval`
  olarak oluşur; müşteriye dönük kayıt olduğu için `requires_approval=true`, patron mevcut teklif karar
  uç noktasıyla karar verir), `reports.write` (doğrulanmamış `report` hafızası), `discovery.save_results`
  (SerpAPI sonuçlarını `source=serpapi` işletme olarak kaydeder; tekrarlar mevcut `save_listings` ile atlanır).
- `external` (asla çalıştırılmaz; her biri `requires_approval=true`): `email.send`, `whatsapp.send`,
  `crm.contact_customer`, `ads.publish`, `purchase.create`, `application.submit`, `github.write`,
  `n8n.trigger`. Çağrı `awaiting_approval` olarak kaydedilir ve patrona `escalation` mesajı gider.
  **Onay yalnız kararı kaydeder** (`approved`/`rejected`); yürütme adaptörü henüz yoktur, hiçbir dış
  işlem yapılmaz. Gerçek yürütme gelecekteki entegrasyon fazının işidir.

Araç çağrısı durumları: `requested`, `running`, `done`, `failed`, `denied` (yetkisiz/geçersiz/sınır/kota; sabit
neden `result_summary` içinde, `error_code` kodu), `awaiting_approval`, `approved`, `rejected`,
`not_integrated` (entegrasyon bağlı değil/kapalı).

Ajan protokolü: model çıktısı isteğe bağlı `tool_requests: [{tool, arguments}]` (en çok 2 / iş öğesi) içerir.
Her istek için çalışanın etkin aracı, parametre şeması, hedefin `max_tool_calls` sınırı ve derinlik
(`max_depth`) denetlenir. Okuma/yazma araçları `tool_call` görevi olarak kuyruğa girer (kilit+rezervasyon /
işlem dışı çağrı / kilit+kayıt); sonuç, aynı çalışana ait `<anahtar>.t1` alt işine (`depth+1`) `[ARAÇ …]`
girdisi olarak verilir ve ajan yeniden çalışır. Araç sonucu gelene kadar hedef sentezlenmez. MOCK sağlayıcı
asla araç istemez. Acil durdurma sırasında dönen araç sonucu atılır (`failed/cancelled`), hiçbir kayıt yazılmaz.

#### Entegrasyon yapılandırması (ortam değişkenleri; gerçek değer yazmayın)

```
SERPAPI_ENABLED=0          # 1 = etkin
SERPAPI_API_KEY=           # yalnız sunucu ortamında; log/DB/yanıtlara yazılmaz
SERPAPI_DAILY_LIMIT=0      # günlük çağrı kotası; 0 = kapalı (varsayılan)
FIRECRAWL_ENABLED=0
FIRECRAWL_API_KEY=
FIRECRAWL_DAILY_LIMIT=0
```

Entegrasyon yalnız `*_ENABLED=1`, anahtar ve `*_DAILY_LIMIT>0` varsa çalışır; aksi halde çağrı
`not_integrated` olur ve ajan çıktısında eksik entegrasyonu belirtmelidir (veri uydurulmaz). Kota
`integration_usage` tablosunda gün+sağlayıcı bazında atomik sayılır; dolunca `denied/quota_exhausted`.
SerpAPI: 10 sn zaman aşımı, yönlendirme izlenmez, yanıt ≤1 MB. Firecrawl: `POST /v1/scrape`
(`formats:["markdown"], onlyMainContent:true`); URL yalnız `https`, ≤2048 karakter (saklanan parametre
≤1500), kimlik bilgisi/yerel ad/sabit IP/özel ağ yasak; içerik 8000 karaktere kısaltılır, yalnız özet ve URL saklanır.

## Web sitesi analiz ve yenileme hattı (Faz 11)

Akış: işletmenin web adresi → güvenli çekim ve deterministik analiz (`site_audits`) → yalnız sayfadan çıkarılan olgularla
yenileme taslağı + before/after raporu (`site_redesigns`) → onaya bağlı iletişim taslağı (`outreach_drafts`).
Tüm uç noktalar patron oturumu ve şirket kapsamı gerektirir (oturum yoksa 401, başka şirketin kaydı 404).
Hiçbir şey işletmeye gönderilmez; **gönderim uygulanmamıştır**.

| Uç nokta | Anlam |
| --- | --- |
| `POST /api/businesses/{id}/site-audit` | İşletmenin `website` adresini çeker ve analiz eder. Adres yoksa 422. Aynı işletme için 10 dakikadan yeni denetim varsa yeniden kullanılır (200, `reused: true`; ağa çıkılmaz; `failed` denetimler yeniden kullanılmaz), yoksa 201. |
| `GET /api/site-audits?business_id=` · `GET /api/site-audits/{id}` | Liste (özet) / ayrıntı (bulgular + olgular). |
| `POST /api/site-audits/{id}/redesign` | Yalnız `status=fetched` denetimden yenileme taslağı üretir (201, `awaiting_approval`; aksi 409). |
| `GET /api/site-redesigns/{id}` | Üstveri. |
| `GET /api/site-redesigns/{id}/preview` · `/report` | HTML; demo önizlemesiyle AYNI başlık: `Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'`. |
| `GET /api/site-redesigns/{id}/export.zip` | `index.html`, `rapor.html`, `bulgular.json`. |
| `PATCH /api/site-redesigns/{id}/decision` `{status: approved\|rejected, note?}` | Patron kararı (`redesigns:decide`, insan-yalnız). |
| `POST /api/site-redesigns/{id}/outreach-draft` `{channel: email\|whatsapp, consent_confirmed}` | İletişim taslağı (201, `awaiting_approval`). Yenileme taslağı `approved` değilse, aday `opted_out` ise veya `consent_confirmed` true değilse 409. Gövde her zaman gönderen yer tutucusu ve çıkış (opt-out) satırı içerir. Aday kaydı yoksa oluşturulur (izleme/çıkış için). |
| `GET /api/outreach-drafts[?redesign_id=]` · `GET /api/outreach-drafts/{id}` | Taslaklar. |
| `PATCH /api/outreach-drafts/{id}/decision` `{status: approved\|rejected\|sent_manual}` | Patron kararı (`outreach:decide`, insan-yalnız). `approved` → `sent_manual` yalnız patron mesajı kendisi gönderdikten sonra işaretlenir; aday çıkmışsa veya izin yoksa 409. |

`POST /api/leads/{id}/opt-out` artık bekleyen/onaylı iletişim taslaklarını da `rejected` yapar.
`HUMAN_ONLY` kümesine `outreach:decide` ve `redesigns:decide` eklendi: hiçbir ajan bunları yapamaz, etkin araçlara girmez.

**Güvenli çekici (`backend/site_fetch.py`).** Yalnız http/https, port 80/443, kullanıcı bilgisi ve IP literal'i yok;
ad yalnız genel IP'lere çözülmelidir (loopback, özel, link-local/169.254.169.254, CGNAT, multicast, ayrılmış, IPv4-eşlemeli
ve gömülü IPv6 reddedilir); bağlantı çözülen IP'ye sabitlenir (`Host` ve TLS SNI gerçek ad), bir çalıştırmada ad bir kez
çözülür (DNS rebinding'e karşı). En çok 3 yönlendirme, her sıçramada şema/ad/IP yeniden doğrulanır, https→http reddedilir.
8 sn bağlanma / 15 sn toplam süre, 1 MB sınır (akışta kesilir), yalnız `text/html` / `application/xhtml+xml`, çerez yok.
`/robots.txt` (UA `AICompanyOS-SiteAudit` veya `*`) yasaklıyorsa durum `robots_blocked` olur ve sayfa çekilmez;
robots 429/5xx ise güvenli tarafta kalınır (`robots_unavailable`); 401/403/404 robots.txt yok sayılır. Toplam 15 sn gerçek duvar saati sınırıdır (bekçi iş parçacığı istemciyi kapatır; DNS çözümlemesi de iş parçacığında sınırlıdır); ağ çağrısı açık veritabanı işlemi ve danışma kilidi dışında yapılır. Ana makine başına 10 sn'de bir çekim (süreç belleğinde: çok işçili/çok süreçli dağıtımda ortak DEĞİLDİR, yalnız denetim yeniden kullanımı ve süreç başı sınır korur), çalıştırma başına en
çok 8 istek. Durumlar: `fetched`, `failed`, `robots_blocked`, `blocked_url`; hata kodları `error_code`/`error_message`.
UA: `AICompanyOS-SiteAudit/1.0 (+bilgi: patron iletişim)`. Ham HTML saklanmaz (yalnız bulgular ve olgular).

**Analizci (`backend/site_audit.py`).** LLM yok, yeni bağımlılık yok. Bulgu: `id, severity, category, title, evidence (≤200,
sayfadan, düz metin), recommendation (sabit TR), points`. Puan = 100 − bulgu puanları (yüksek = iyi; Faz 3 fırsat puanından
farklıdır). Olgular (ad adayları, telefon, e-posta, açık işaretli adres, WhatsApp, sosyal, ≤12 hizmet başlığı, logo URL'si)
güven etiketiyle düz metindir; fiyat, saat, yorum veya hizmet çıkarılmaz. Sayfa ağırlığı/kaynak sayısı sezgiseldir. Başlıklar (h2/h3) olgularda `headings` olarak tutulur; hizmet olduğu varsayılmaz ve taslakta "Sitenizde öne çıkan başlıklar" olarak, işletmeden teyit notuyla gösterilir.

**Yenileme (`backend/site_redesign.py`).** Harici betik/yazı tipi/görsel/CSS içermeyen tek HTML (CSP uyumlu, mobil öncelikli,
erişilebilir); her metin kaçışlıdır, bağlantılar yalnız http(s)/tel/mailto/wa.me. Eksik olgu `[Bilgi eksik: ...]` rozetidir;
çalışma saatleri her zaman işletmeden alınacak diye işaretlenir. Taslak bilerek `noindex`'tir. Tek `<script>` yürütülmeyen
JSON-LD veri bloğudur. Model metni siteye girmez; yalnız rapora (etiketli) ve iletişim taslağına girebilir.
İsteğe bağlı model katmanı (`backend/site_texts.py`): enjekte edilebilir `TEXT_PROVIDER(system, user)`; varsayılan `None` →
deterministik `MOCK` şablonu. Yanıt katı pydantic şemasıyla doğrulanır, tek satıra indirilir, girdide olmayan URL/e-posta/sayı
içeriyorsa reddedilir. Modele yalnız sabit bulgu başlıkları ve sayılar verilir.

**Ajan araçları.** `web.audit_site` (okuma; `{business_id}`; sağlayıcı `siteaudit` = kendi güvenli çekicimiz, **Firecrawl
değildir**; hedefin araç çağrısı sınırına sayılır; 10 dk içindeki denetim yeniden kullanılır; yazılım/ürün rolleri ve
İşletme araştırmacısı) ve `site.generate_redesign` (yazma, dahili; `{audit_id | business_id}`; `draft` durumunda taslak; yalnız
Full Stack Developer, UI/UX Designer, QA ve güvenlik uzmanı). Araç özeti sayfa kanıt metnini değil, yalnız sabit bulgu
başlıklarını taşır (istem enjeksiyonu yüzeyi küçük). E-posta/WhatsApp gönderim araçları onay-yalnız/entegre değil kalır.

**Sınırlamalar ve hukuki not.** Yalnız statik HTML okunur; JavaScript çalıştırılmaz (JS ile yüklenen siteler "içerik betikle
yükleniyor, analiz sınırlı" olarak raporlanır). Çözümleme `socket.getaddrinfo` ile yapılır (kendi zaman aşımı yok; toplam süre
sınırı yalnız HTTP aşamasındadır). Dış iletişim için işletmenin iletişim izni, çıkış (opt-out) yolu ve patron onayı gerekir;
taslak gönderilmez, patron kendisi gönderir ve `sent_manual` olarak işaretler. Ek bir ofis/KPI alanı eklenmedi.

## Sanal ofis anlık görüntüsü

`GET /api/workforce/office`

```json
{
  "generated_at": "2026-11-29T10:00:00+00:00",
  "emergency_stop": false,
  "schedules": [{"kind": "morning_report", "enabled": false, "next_run_at": null}],
  "meetings": [{"id": 4, "topic": "Kampanya yaklaşımı", "status": "running", "round": 2, "participants": [1, 3, 7]}],
  "employees": [{
    "employee_id": 3, "name": "Arda", "department": "Satış",
    "state": "working", "in_meeting": true,
    "current_item": {"id": 12, "title": "Müşteri araştırma planı", "status": "running", "goal_id": 9},
    "goal_progress": {"goal_id": 9, "items_done": 2, "items_total": 4},
    "last_activity_at": "2026-11-29T09:59:40+00:00",
    "messages": {"inbound": 1, "outbound": 3},
    "tokens_today": 0, "reports": 1, "errors": 0,
    "tool_calls_today": 0, "pending_tool_approvals": 0
  }],
  "company_token_budget_missing": false,
  "pending_tool_approvals": 0
}
```

`company_token_budget_missing=true`: şirket kapsamında günlük token bütçesi tanımlı değil (veya 0). Gerçek sağlayıcı
etkin olsa bile ajanlar, Atlas ve toplantılar bu durumda MOCK kullanır; Komuta ve Finans panelinde uyarı gösterilir.
Bütçe tanımlı ama tükenmişse çağrı reddedilir (kapalı başarısız), MOCK'a düşülmez. Uç nokta sorgu sayısı çalışan
sayısından bağımsızdır (gruplu toplama sorguları; testte ≤40 ifade), eksik profil/zamanlama yalnız ucuz bir sayım eksik
gösterirse tamamlanır.

`state` eşlemesi (animasyon yalnız bu değerden türetilmeli):

| state | Kaynak | Önerilen görsel |
| --- | --- | --- |
| `emergency_stop` | `operations.stopped` | kırmızı uyarı |
| `inactive` | `employees.active=false` | kapalı monitör |
| `working` | çalışanın `running` iş öğesi var | yazma animasyonu |
| `queued` | sırada iş öğesi var | sıra göstergesi |
| `waiting_dependency` | bağımlılık bekleyen iş öğesi | bekleme |
| `idle` | açık iş yok | sakin |

`goal_progress` gerçek iş öğesi sayısıdır, yüzde değildir. `meetings` yalnız
`scheduled`/`running` toplantıları listeler (`round` = devam eden tur);
`in_meeting`, çalışan bu toplantılardan birinin katılımcısıysa `true` olur.

## Frontend entegrasyon notları (Faz 10 uygulandı)
- `web/hq.js` ofis durumunu `GET /api/workforce/office` `state` alanından türetir
  (`working→work`, `queued→queue`, `waiting_dependency→assigned`, `idle→idle`,
  `inactive→off`, `emergency_stop→halt`; `in_meeting` ayrı "Toplantıda" görseli).
  Yanıt alınamazsa eski departman düzeyi türetme yedek olarak çalışır.
- `web/workforce.js`: çalışan çekmecesi (`/agents/{id}`, `/memories`, `active`,
  `budget`, `model`), otonom hedef paneli (`/goals`, `/goals/{id}`, `/messages`,
  `decision`, `cancel`), toplantılar (`/meetings*`), planlı işler (`/schedules*`).
  Hata iletileri yanıtın `detail` alanından gösterilir.
- Yoklama yükü: 15 sn'de bir office + goals + meetings; en çok 3 etkin hedef ve
  3 tamamlanmış toplantı için ayrıntı. Hedef ayrıntısı N+1 olarak çekilmez.
- İsteğe bağlı Faz 9 uç noktaları (`/api/workforce/tools`, `/tool-calls`): arayüz
  varlıklarını `/openapi.json` şemasından bir kez okur; yoksa bölüm gizlenir.
  Araç onayı çağrısı `POST /tool-calls/{id}/decision {decision, note}` varsayımıyla
  yazıldı, Faz 9 sözleşmesi gelince hizalanmalı.
- `output_source == "MOCK"` içerik her yerde "MOCK · doğrulanmamış" rozetiyle gösterilir.
- Hiçbir zamanlama, çalışan veya karar arayüz tarafından kendiliğinden açılmaz;
  her patron işlemi onay penceresinden geçer.

## Yapay zeka sağlayıcı yapılandırması

Geçit (`read_ai_config`) ve EVREN (`read_config`) yapılandırmayı **yalnız ayrılmış sağlayıcı yapılandırma dosyasından**
okur: kapsayıcıda `/app/.env` (Oracle'da worker'a salt okunur bağlanan `evren.env`, root:1000 0640), yerelde proje `.env`.
**Süreç ortamı (`os.environ`), compose `environment:` ve `production.env` bilerek okunmaz**; böylece anahtarlar
`docker inspect` / `/proc/1/environ` içinde görünmez ve production.env tek başına sağlayıcı açamaz. Dosya yoksa her şey
kapalıdır (MOCK). İzinli önekler: `AI_`, `EVREN_`, `NIM_`, `GEMINI_`, `GROQ_`, `OPENROUTER_`, `OLLAMA_` ve
`PAID_API_ENABLED`; başka anahtar okunmaz. Değerler loglanmaz. `compose.yaml` bu değişkenleri geçirmez.
Yeni sağlayıcı eklemek için o dosyaya satır ekleyin (örn. `GROQ_ENABLED=true`, `GROQ_API_KEY=...`, `GROQ_MODELS=...`,
`GROQ_FREE_VERIFIED_UNTIL=...`, `GROQ_DAILY_TOKEN_LIMIT=...`, `PAID_API_ENABLED=false`) ve worker'ı yeniden başlatmadan
bir sonraki döngüde okunur. Tam anahtar listesi `.env.example` içindedir.

Bir sağlayıcının kullanılabilmesi için `*_ENABLED=true`, anahtar, model listesi, ≤24 saat geçerli `*_FREE_VERIFIED_UNTIL`,
`*_DAILY_TOKEN_LIMIT>0` ve `PAID_API_ENABLED=false` gerekir; ayrıca şirketin günlük token bütçesi tanımlı olmalıdır
(aksi halde ajanlar `Şirket günlük token bütçesi tanımlı değil; MOCK kullanıldı` notuyla MOCK çalışır).

SerpAPI/Firecrawl `*_DAILY_LIMIT` değerleri **dağıtım geneli** sayaçtır (şirket başına değil; `integration_usage`).
`SERPAPI_DAILY_LIMIT>0` iken eski `/api/businesses/serpapi` ve pilot keşif uçları da aynı kotayı tüketir (dolunca 429);
limit 0 ise eski davranış (yalnız `SERPAPI_ENABLED` kapısı) değişmez.

## Planlı işler ve saat dilimi verisi

Zamanlamalar IANA saat dilimi (`Europe/Istanbul`) kullanır. Sunucu/imaj `tzdata` içermiyorsa planlı işler hesaplanamaz;
API artık 500 yerine okunabilir 422 hata döndürür ve worker açılışta `tzdata_missing` olayını loglar (diğer işler sürer).
Doğrulama: `python -c "import zoneinfo; zoneinfo.ZoneInfo('Europe/Istanbul')"`. `python:*-slim` imajları sistem tzdata'sını
genelde içerir; içermiyorsa `requirements.txt` içine PyPI `tzdata` paketi eklenmelidir (imaj burada derlenemediği için
yalnız belgelenmiştir).

## Migrasyon zinciri ve yeniden numaralandırma

Bu dal `0013_autonomous_workforce` → `0014_llm_provider_gateway` → `0015_llm_atlas_planning` → `0016_agent_memory` →
`0017_meeting_room` → `0018_scheduled_operations` → `0019_tool_execution` → `0020_site_audit` (Faz 11) zincirini ekler; `0013` önceki revizyonu
`0012_evren_http_diagnostics`'tir. `origin/main` bugün yalnız `0001`-`0012` içerir (`git fetch origin main && git ls-tree
origin/main migrations/versions/` ile doğrulandı), bu yüzden numaralar şimdilik değiştirilmedi.

`main` bu birleştirmeden önce `0013+` revizyonu alırsa (alembic "multiple heads" hatası verir):
1. `main`'i dala birleştirin/rebase edin; `alembic heads` iki baş göstermelidir.
2. Bu dalın zincirini yeni `main` başının ardına taşıyın: önce `0013_autonomous_workforce.py` içindeki `down_revision`
   değerini main'in son revizyonuna çevirin; dosya adlarını ve her dosyadaki `revision` / sonraki dosyanın `down_revision`
   değerlerini sırayla yeniden numaralandırın (örn. main `0013` eklediyse bizimkiler `0014`-`0020` olur). Revizyon kimliği
   dosya adı öneki ile aynı tutulur.
3. Zincir içi referansları (`down_revision`), testlerdeki/dokümandaki revizyon adlarını (`rg "0013|0019"`) güncelleyin.
4. `alembic heads` tek baş göstermeli; `alembic upgrade head`, `alembic downgrade base`, `alembic upgrade head` ve
   `alembic check` temiz bir veritabanında geçmelidir (`tests/conftest.py` bunu her testte yapar).
Dağıtılmış bir veritabanında revizyon kimliği değiştirmeyin; yalnız henüz hiçbir yerde uygulanmamış zincir
yeniden numaralandırılır.

## Geri alma (rollback)

`alembic downgrade 0012` yeni tabloları (ajan profilleri, iş öğeleri, hafıza, toplantılar, zamanlamalar, araç çağrıları
vb.) siler. Geri alma sırası:
1. Web ve worker'ı durdurun; veritabanı yedeği alın (`scripts/backup.sh`).
2. `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/workforce-rollback-prepare.sql` çalıştırın: zamanlamaları kapatır
   ve `atlas_orchestrate`, `agent_work`, `atlas_synthesize`, `meeting_round`, `meeting_conclude`, `tool_call` türündeki
   kuyruktaki/çalışan görevleri `cancelled` yapar (denetim kaydı `rollback_cancelled`). Veri silmez.
3. `alembic downgrade 0012` ve eski imaj/sürümle web+worker'ı yeniden başlatın.
Betik yalnız bu bilinçli geri alma için çalıştırılır; hazırlık sonrası eski sürüm worker'ı tanımadığı görev türlerini almaz.
Yedek geri yüklemesi ayrı bir yoldur (`scripts/restore-check.sh`).

