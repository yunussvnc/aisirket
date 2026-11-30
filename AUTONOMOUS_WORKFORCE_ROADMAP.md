# Otonom İş Gücü Yol Haritası (V3)

Dal: `feature/autonomous-workforce`. Taban: `fix/evren-claude-review` (`92f6851`,
main `4c9de4e` + EVREN teşhis düzeltmeleri). Main'e merge, üretim dağıtımı,
gerçek API çağrısı ve ücretli işlem yapılmadı.

Durum etiketleri: **tested** (kod + otomatik test), **partial** (çalışan alt küme),
**planned** (yalnız tasarım), **blocked** (dış bağımlılık).

## Mimari ilkeler

- 25 çalışan, 25 container değil, **mantıksal ajandır**. Tek worker süreci mevcut
  PostgreSQL `tasks` kuyruğunu kullanır. Lease kurtarma, 3 deneme sınırı ve
  acil durdurma her ajana otomatik uygulanır.
- Ajan yalnız bir iş öğesi yürütülürken sağlayıcı çağırır; boşta token tüketmez.
- Tüm sınır/bütçe kararları `lock_operations` danışma kilidi ve satır kilitleri
  altında atomiktir; veritabanı CHECK kısıtları ikinci savunma hattıdır.
- Pasif çalışan otomatik etkinleştirilmez. Personelsiz iş `unstaffed` kalır ve
  patrona yükseltilir.
- MOCK çıktılar her yerde `[MOCK]` etiketlidir, patron onaylasa bile
  `verified=false` kalır.

## Fazlar

| Faz | Kapsam | Bağımlılık | Durum |
| --- | --- | --- | --- |
| 1 | Ajan kimliği, yetki, kişiye özel görev | — | **tested** |
| 2 | Atlas orkestrasyonu | 1 | **tested** (MOCK planlayıcı) |
| 3 | Departman yetenekleri | 1, 2, 7 | **partial** |
| 4 | Çalışanlar arası mesajlaşma | 1, 2 | **tested** (temel) |
| 5 | Dijital toplantı odası | 2, 4 | **tested** (denetim bekliyor) |
| 6 | Çalışan hafızası | 4 | planned |
| 7 | Çoklu model gateway | 1 | planned (arabirim hazır) |
| 8 | Planlı operasyonlar | 2, 7 | **tested** (denetim bekliyor) |
| 9 | Araç ve entegrasyon kaydı | 1 | partial (yetki modeli) |
| 10 | Sanal ofis API sözleşmesi | 1, 4 | partial (`/office` uç noktası) |
| 11 | Web sitesi analiz ve yenileme hattı | 9 | **tested** (denetim bekliyor) |

### Faz 1 — Gerçek AI çalışanları · tested
Uygulanan: `agent_profiles` (uzmanlık, sistem promptu, sorumluluklar, beceriler,
araçlar, yasaklar, model tercihi, günlük token bütçesi). Aktiflik mevcut
`employees.active` alanından okunur. Kişiye özel `work_items` görev kuyruğu,
görev geçmişi, `agent_runs` çağrı kayıtları ve performans metrikleri
(tamamlanan, başarısız, kabul, başarı oranı, günlük token/çağrı).
Çalışma hafızası şimdilik bağımlılık çıktıları + yardım yanıtlarıdır; kalıcı
hafıza Faz 6.
Kabul: 25 profil, 25 farklı sistem promptu; insan-yalnız işlemler her profilde
yasak; aktif sayısı 5'te kalır; profil oluşturma idempotent ve patron ayarlarını
ezmez. `tests/test_workforce.py::test_agent_identity_and_permissions`.

### Faz 2 — Atlas genel müdür · tested (MOCK planlayıcı)
Uygulanan: analiz → alt görevler → beceri/yük bazlı kişi seçimi → bağımlılık
grafiği → yürütme → rapor değerlendirmesi (accepted / needs_revision /
rejected) → sentez → patron onayı. Atlas bütçe, yetki, onay ve çalışan
etkinleştirmeyi `require_human` nedeniyle yapamaz.
Eksik: LLM tabanlı plan (Faz 7 sonrası), revizyon turunun yeniden yürütülmesi.
Kabul: `test_end_to_end_mock_scenario`, `test_atlas_cannot_decide_or_change_budgets`.

### Faz 3 — Departmanlar · implemented, tested (denetim bekliyor)
Rol kataloğu ve beceri etiketleri altı departmanı kapsar (`backend/agents.py`).
Her ajan çağrısından önce (`backend/department_data.py`) çalışanın becerisine uygun, yalnız **dahili okuma**
araçlarından (yetki denetimli; ağ yok) şirketin gerçek kayıtları toplanır: Satış → CRM adayları + puana göre ilk 20
işletme; Teklif → adaylar + hizmet kataloğu; Finans → finans özeti + katalog fiyatları + bugünkü AI/API token kullanımı;
Yazılım/SEO → web adresli işletmeler ve bulgular; Müşteri Hizmetleri → müşteri görüşmeleri (opt-out hariç, kişisel
veri gizli); Freelance → iş fırsatları. Bağlam en çok 3000 karakter, her satır `[VERİ · araç]` etiketli ve kayıt
sayılıdır; kayıt yoksa bu açıkça yazılır ("CRM'de kayıt yok"). Bağlam `tool_calls` tablosuna `done`/`SYSTEM`
olarak yazılır (kotasız, hedef araç sınırına sayılmaz); yetkisiz kaynaklar `denied` kaydedilir ve veri verilmez.
MOCK sağlayıcı bu verileri aynen yazar ("Kullanılan kayıtlı veri: N kayıt"); gateway istemine `company_data`
olarak girer (bayt sınırı: talimat > veri > hafıza). Yeni dahili araçlar: `sales.read_catalog`,
`finance.api_usage`, `support.read_conversations` (okuma) ve `crm.create_lead_draft` (yalnız mevcut işletmeden
CRM aday taslağı). Harici işlemler hâlâ yalnız patron onayı isteği oluşturur.
Kabul: `tests/test_departments.py`.

### Faz 4 — Çalışanlar arası iletişim · tested (temel)
`agent_messages` kalıcıdır: assignment, result, report, help_request,
escalation, review, meeting, request. Sonuçlar devir anında işi yapacak
çalışana paylaşılır; tamamlanan iş yöneticiye raporlanır; personel eksikliği
patrona yükseltilir. Yardım talebi başka departmanda alt iş açar.
Döngü engeli: hedef başına `max_agent_calls` (varsayılan 12, en çok 30),
`max_messages` (40, en çok 200), `max_depth` (2, DB en çok 3), iş başına en
çok 2 yardım talebi, hedef token bütçesi.
Kabul: `test_call_limit_and_help_depth_prevent_loops`.

### Faz 5 — Dijital toplantı odası · tested (denetim bekliyor)
Uygulanan: migration `0017` (yalnız ekleme): `meetings`, `meeting_participants`,
`meeting_turns` (benzersiz `meeting_id, round, employee_id`), `meeting_decisions`
ve `tasks.meeting_id` (boş bırakılabilir). Mantık `backend/meetings.py`; uç
noktalar [WORKFORCE_API.md](WORKFORCE_API.md).

Akış (mevcut `tasks` kuyruğu; worker `run_once` yeni `meeting_round` ve
`meeting_conclude` türlerini dağıtır):
- Patron toplantı açar (`status=scheduled`, ilk `meeting_round` görevi).
  Katılımcılar varsayılan olarak Atlas (başkan) + etkin departman müdürleridir;
  pasif çalışan eklenmez, otomatik etkinleştirilmez (422). Başkan her turda en
  son konuşur. En çok 3 tur, en çok 12 katılımcı.
- Her tur çağrısı ayrı bir görevdir (görev başına tek `provider_usage` satırı,
  bu yüzden çökme sonrası çifte çağrı olmaz): rezervasyon `lock_operations`
  altında, model çağrısı işlem dışında, sonuç yine kilit altında. Acil durdurma
  veya lease kaybında geç gelen görüş atılır, çağrı hesaba yazılır, toplantı
  `cancelled` olur. Sonucu bilinmeyen çağrı tekrar edilmez; tur `SISTEM`
  kaynaklı hata kaydıyla geçilir.
- Kullanılabilir sağlayıcı yoksa tur ve tutanak `MOCK` etiketlidir. Gerçek
  sağlayıcıda katılımcı konuyu, gündemi, önceki görüşleri (kaynak etiketli,
  kısaltılmış) ve kendi hafızasını (memory.py okuma kuralları) görür.
- Sınırlar: toplantı başına çağrı = katılımcı × tur + 1 (sonuç); toplantı token
  bütçesi (varsayılan 30000) atomik denetlenir; hedefe bağlıysa her çağrı
  `goal_run.agent_calls` sınırından düşer ve her tur başkana bir `meeting`
  mesajı yazar (`goal_run.max_messages` içinde; hedefsiz toplantı mesaj yazmaz).
  Sınır dolarsa kalan turlar atlanır, sonuç deterministik tutanakla
  `concluded` olur ve `note` alanında nedeni yazar.
- Sonuç: başkan JSON `{summary ≤1500, decisions[≤10]}` üretir; katı doğrulama,
  sahip yalnız katılımcı (aksi `null`), serbest metin etkisizleştirilir (sahte
  başlık yok). Dış işlem/harcama/müşteri/yayın/başvuru anahtar kelimeleri
  (dış, müşteri, gönder, yayınla, satın, ödeme, reklam, başvuru, e-posta,
  whatsapp, sms) model bayrağından bağımsız olarak `requires_patron=true`
  yapar; `approval_required` her zaman patrondadır. Geçersiz/başarısız yanıtta
  deterministik MOCK tutanak ve tek "Patron incelemesi" maddesi yazılır.
- Patron `approval_required` maddelerini onaylar/reddeder (`meetings:decide`,
  HUMAN_ONLY). Eylem maddeleri iş öğesi oluşturmaz (gelecek çalışma).
- Ölü görev (3 deneme) veya iptal: `reconcile_meeting` ve boşta `sweep`
  toplantıyı `failed`/`cancelled` yapar, rezervasyonu tüketilmiş sayıp kapatır.
- Ofis: `/api/workforce/office` `meetings` ve `in_meeting` alanlarını doldurur.

Sapmalar/kararlar: Atlas'ın sentezden otomatik toplantı planlaması
**uygulanmadı** (isteğe bağlıydı; `created_by='atlas'` değeri ileride kullanılmak
üzere şemada durur). `tasks.goal_id` zorunlu olduğundan hedefsiz toplantı için
`[TOPLANTI]` ön ekli gizli bir kuyruk hedefi oluşturulur (`meetings.queue_goal_id`;
eski `/api/goals` listesinden ve `goal_runs`tan hariçtir). Toplantı çağrıları
hedef token bütçesine değil yalnız toplantı token bütçesine yazılır; hedef için
yalnız çağrı ve mesaj sınırı uygulanır.

### Faz 6 — Çalışan hafızası · tested (denetim bekliyor)
Uygulanan: migration `0016` (yalnız ekleme) ile `agent_memories` tablosu
(`kind` CHECK: task_summary, business_rule, company_fact, customer_fact, report,
strategy_success, strategy_failure; `source`, `source_ref` örn. `goal:12/item:34`,
`verified`, `consent_confirmed`, `expires_at`, `archived`; indeks
`(employee_id, archived, created_at)`). Mantık `backend/memory.py`; PostgreSQL
dışında depo, vektör DB veya tam metin eklentisi yoktur.

Yazma kuralları:
- İş öğesi `done` olunca çalışan için tek bir `task_summary` yazılır (başlık +
  çıktının ilk ~300 karakteri, `[KAYNAK]` öneki atılır); `source=output_source`,
  `verified=false`. MOCK çıktı `MOCK` kaynağıyla, doğrulanmamış saklanır ve ajana
  "MOCK — doğrulanmamış taslak" olarak sunulur.
- Patron hedefi onaylayınca o hedefin MOCK olmayan özetleri `verified=true` olur,
  MOCK olanlar doğrulanmaz. Karar notu varsa Atlas için `strategy_success`
  (onay) veya `strategy_failure` (ret) kaydı (`source=PATRON`, doğrulanmış) yazılır.
- İş kuralı, şirket bilgisi ve müşteri bilgisi yalnız patron API'siyle eklenir
  (`memory:write`, HUMAN_ONLY); ajanlar doğrulanmış hafıza yazamaz.
  `customer_fact` açık rıza (`consent_confirmed=true`) olmadan 422 döner.
- İçerik: kontrol karakterleri temizlenir, en çok 1000 karakter; `sk-`,
  `Bearer `, `AIza`, `gsk_`, `nvapi-` desenli içerik API'de 422, otomatik
  yazımda sessizce atlanır.
- Silme yumuşaktır (`archived=true`). `prune_memories(db, company_id,
  keep_per_employee=500)` sınırı aşan en eski doğrulanmamış `task_summary`
  kayıtlarını arşivler; her otomatik yazımdan sonra çağrılır.

Okuma kuralları: ajan isteği oluşturulurken (execute A aşaması) çalışan için en
çok 8 kayıt, toplam en çok 2000 karakter eklenir. Sıra: doğrulanmış
`business_rule`/`company_fact` önce, sonra iş talimatıyla anahtar kelime
örtüşmesi ve yenilik; `customer_fact` yalnız rıza varsa; arşivli ve süresi
dolmuş kayıtlar dışlanır. Satırlar `[DOĞRULANMIŞ]` veya
`[DOĞRULANMAMIŞ · KAYNAK]` ile etiketlenir ve `AgentRequest.memories` ile
sağlayıcıya geçer. MOCK sağlayıcı kullanılan kayıt sayısını yazar; geçit
sağlayıcısı `memories` anahtarıyla gönderir ve 12000 baytlık sınır aşılırsa önce
hafızayı kısaltır. Atlas planı istemine yalnız Atlas'ın en çok 5 doğrulanmış
`business_rule`/`company_fact` kaydı girer (`memories` anahtarı).

API: `GET/POST /api/workforce/agents/{id}/memories`, `DELETE .../memories/{memory_id}`;
`GET /api/workforce/agents/{id}` yanıtında `memory_count`,
`verified_memory_count`. Kabul: `tests/test_memory.py` (19 test).
Sınırlama: sıralama basit kelime örtüşmesidir (anlamsal arama yok); süresi dolmuş
kayıtlar fiziksel silinmez.

### Faz 7 — Çoklu model gateway · planned (arabirim hazır)
`AgentProvider` arabirimi (`backend/agent_provider.py`) ve atomik rezervasyon
hazır. Kalan: EVREN, NVIDIA NIM, Gemini, Groq, OpenRouter, Ollama adaptörleri;
her biri için model izin listesi, sağlık kontrolü, timeout, kota, eşzamanlılık,
circuit breaker. Otomatik ücretli model geçişi yasak; geçiş yalnız açıkça izinli
model ve bütçe içinde. Tüm testler MockTransport ile.

### Faz 8 — Planlı operasyonlar · tested (denetim bekliyor)
Uygulanan: migration `0018` (yalnız ekleme) ile `schedules` ve `schedule_runs`
tabloları. Altı zamanlama türü şirket başına vardır (`ensure_schedules`,
idempotent) ve **varsayılan KAPALIDIR**: `morning_report`, `daily_lead_research`,
`daily_opportunity_research`, `eod_department_reports`, `weekly_finance_review`,
`weekly_strategy_meeting`. Yalnız patron açar/değiştirir (`schedules:write`,
`HUMAN_ONLY`). Mevcut `operations` tek talimat zamanlayıcısı ve acil durdurma
değiştirilmedi.
- Zaman: `zoneinfo` ile yerel saat (varsayılan `Europe/Istanbul`), DST güvenli;
  var olmayan yerel saat aynı gün içinde ileri alınır, belirsiz saat ilk anda
  çalışır. Haftalık türler yerel hafta gününe (0=Pazartesi) göre planlanır.
- Tick: `schedules.run_due_schedules(engine, now)` worker boştayken
  (`run_once`) çağrılır; kilitsiz ön kontrolden sonra `lock_operations` altında
  vadesi gelen zamanlamaları işler. Dönem anahtarı yerel takvime göre
  `2026-11-29` (günlük) veya `2026-W48` (haftalık); `UNIQUE(schedule_id,
  period_key)` + `ON CONFLICT DO NOTHING` iki worker yarışsa bile dönem başına
  tek kayıt garanti eder. Kaçırılan dönemler **doldurulmaz**: yalnız en güncel
  vadesi gelmiş dönem bir kez çalışır, `next_run_at` ileri alınır.
- Acil durdurma: şirket durdurulmuşsa `skipped` kayıt ("Acil durdurma etkin")
  yazılır, hiçbir iş oluşturulmaz.
- Türler: `morning_report` ve `eod_department_reports` yalnız veritabanından
  deterministik rapor üretir (LLM çağrısı yok) ve `schedule_runs.report` alanına
  yazar (açık/onay bekleyen hedefler, iş öğesi durumları, patron onayı bekleyen
  toplantı kararları, token kullanımı ve sınırlar, finans toplamları, acil durdurma,
  etkin çalışanı olmayan departmanlar; gün sonu için departman başına biten/başarısız
  iş, mesaj ve token). Araştırma türleri ve `weekly_finance_review`, zamanlamanın
  `max_agent_calls`/`token_budget` sınırlarıyla normal bir `workforce.create_goal`
  hedefi oluşturur; talimat canlı veri kaynaklarının bağlı olmadığını ve MOCK/plan
  çıktısı etiketlenmesi gerektiğini açıkça söyler. Önceki hedef hâlâ etkinse
  (`planning/running/needs_staffing/synthesizing`) yeni dönem `skipped` olur.
  `weekly_strategy_meeting` Atlas + etkin müdürlerle `max_rounds=1` ve zamanlama
  token bütçesiyle normal bir toplantı oluşturur (`created_by='schedule'`);
  önceki toplantı sürüyorsa atlanır, Atlas pasifse `failed` kayıt yazılır.
- Oluşan hedef/toplantılar normaldir: bütçe, acil durdurma ve patron onayına
  tabidir; dışarıya hiçbir şey gönderilmez. `/api/workforce/office` `schedules`
  alanını (`kind, enabled, next_run_at`) döndürür.
Sapmalar/kararlar: günlük türlerde `weekday` verilirse 422; `run-now` kapalı
zamanlamada da çalışır (patronun açık isteği) ve zamanlamayı etkinleştirmez,
aynı dakika içinde ikinci çağrı 409 verir (`manual-<UTC dakika>` anahtarı).
Rapor "bugün" pencereleri zamanlamanın yerel gününe, token kullanımı satırı
mevcut `daily_usage` gereği UTC gününe göredir. Sabah raporunun token satırı
bildirilen + rezerve değerleri gösterir.

### Faz 9 — Araç ve entegrasyon sistemi · tested (denetim bekliyor)
Uygulanan: migration `0019` (yalnız ekleme): `tool_calls`, `integration_usage`,
`goal_runs.max_tool_calls` (varsayılan 6). Mantık `backend/tools.py` (kayıt, parametre
şemaları, SSRF denetimi, SerpAPI/Firecrawl adaptörleri) ve `backend/workforce.py`
(`request_tools`, `tool_task`). Uç noktalar [WORKFORCE_API.md](WORKFORCE_API.md).

- Araçlar `read` / `write` / `external` olarak kayıtlıdır; rol araçları `ROLES` içinde araç
  kimliklerine eşlenir, çalışan araçları çalışma anında (katalog ∪ kayıtlı − yasaklı − `HUMAN_ONLY`)
  hesaplanır; `tools:approve` yeni insan-yalnız işlemdir.
- Ajan çıktısı isteğe bağlı `tool_requests` (≤2/iş) içerir. Denetim: yetki, parametre şeması,
  `max_tool_calls`, derinlik. Okuma/yazma araçları `tool_call` görevi olarak 3 aşamalı
  (kilit+rezervasyon/kota → işlem dışı çağrı → kilit+kayıt) çalışır; sonuç aynı çalışanın
  `<anahtar>.t1` alt işine girdi olur. Reddedilenler sabit nedenle `denied` kaydedilir.
- `external` araçlar (e-posta, WhatsApp, müşteri teması, reklam, satın alma, başvuru, GitHub yazma,
  n8n) hiçbir zaman çalıştırılmaz: yalnız `awaiting_approval` isteği ve patrona escalation üretir.
  Patron onayı yalnız kararı kaydeder; yürütme adaptörleri gelecekteki fazın işidir.
- SerpAPI (`SERPAPI_ENABLED`, anahtar, `SERPAPI_DAILY_LIMIT>0`) ve Firecrawl (`FIRECRAWL_*`)
  yapılandırılmamışsa çağrı `not_integrated` olur ve ajan eksik entegrasyonu belirtmek zorundadır.
  Playwright/GitHub okuma yalnız `not_integrated` olarak listelenir.
- Kabul: `tests/test_tools.py` (kayıt/yetki, gerçek DB verisi, SerpAPI/Firecrawl MockTransport,
  SSRF, kota, harici araç onay kuyruğu, takip işi, döngü sınırları, acil durdurma, tenant/401).
- Bilinen sınır: `discovery.save_results` SerpAPI aramasını kendisi yapar (ayrı kota çağrısı);
  `web.search` sonuçlarını ham veri olarak saklamaz, uydurma kayıt oluşmasın diye.

### Faz 10 — Sanal ofis entegrasyonu · tested (denetim bekliyor)
`GET /api/workforce/office` ve ajan uç noktaları backend'de hazırdı (sözleşme
[WORKFORCE_API.md](WORKFORCE_API.md)); frontend şimdi bağlandı (ayrıntı
[HQ_UI.md](HQ_UI.md), Faz 10 bölümü). Uygulanan: ofis durumları kişi düzeyinde
`/office`'ten (eski türetme yalnız yedek), toplantı salonunda gerçek toplantılar ve
katılımcılar, "2/4 iş" ilerleme rozeti (yüzde yok), iş öğelerinden departman
akışları, KPI "Onay bekleyen"; çalışan çekmecesi (Profil, Görevler, Raporlar,
Performans, Hafıza, Mesajlar; etkinleştirme, token limiti, model tercihi, hafıza
yönetimi); Komuta'da otonom hedef paneli ve onay/red/iptal; Toplantı görünümü;
planlı işler; Faz 9 varsa araç onayları. Backend değişmedi.
Kabul: genişletilmiş `tests/browser-smoke.cjs` (Kadıköy senaryosu uçtan uca, MOCK
uyarısı, `/office` ile DOM durum eşleşmesi, 390 px taşma yok, konsol hatası yok).
Sınırlar: araç onayı çağrı sözleşmesi Faz 9 teslim edilene kadar varsayımdır;
KPI'daki toplantı kararı sayısı son 3 tamamlanmış toplantıyla sınırlıdır.

### Faz 11 — Web sitesi analiz ve yenileme hattı · tested (denetim bekliyor)
Uygulanan: migration `0020` (yalnız ekleme): `site_audits`, `site_redesigns`, `outreach_drafts`. Modüller:
`backend/site_fetch.py` (SSRF korumalı, IP sabitlemeli, robots/hız sınırlı çekici), `site_audit.py` (deterministik analiz +
olgular), `site_redesign.py` (tek dosyalık taslak, before/after rapor, ZIP), `site_texts.py` (isteğe bağlı model katmanı,
varsayılan deterministik `MOCK`), `site_service.py`, `site_api.py`; araçlar `web.audit_site` ve `site.generate_redesign`.
Uç noktalar, sınırlar ve hukuki not: [WORKFORCE_API.md](WORKFORCE_API.md), "Web sitesi analiz ve yenileme hattı".

- Hiçbir şey patron onayı olmadan dışarı çıkmaz; `outreach:decide` ve `redesigns:decide` insan-yalnızdır. **Gönderim
  uygulanmamıştır**: onaylı taslak yalnız patron kendisi gönderdikten sonra `sent_manual` işaretlenebilir.
- Yalnız sayfada bulunan olgular kullanılır; eksik olgu görünür rozetle belirtilir. Model metni siteye girmez.
- Kabul: `tests/test_site_fetch.py`, `test_site_audit.py`, `test_site_redesign.py`, `test_site_texts.py`, `test_site_api.py`
  (çekici SSRF/rebinding/yönlendirme/robots/boyut/süre, analiz fikstürleri, XSS/kapsama testleri, tenant/401/422, opt-out,
  ajan onaylayamaz, CSP başlığı, araçlar, uçtan uca).
- Bilinen sınırlar: JavaScript çalışmaz; DNS çözümlemesinin ayrı zaman aşımı yok; model katmanı API'de varsayılan olarak
  bağlı değildir (`site_service.TEXT_PROVIDER = None`) ve Faz 7 token bütçe/rezervasyon yoluna henüz bağlanmamıştır;
  ofis/KPI'ya eklenmedi.

## İlk uçtan uca senaryo sonucu (MOCK)
"Kadıköy'deki güzellik salonlarına..." hedefi: Atlas 4 iş öğesi üretti.
Arda (Satış) araştırma, Mert (Yazılım) teknik analiz yaptı. Pazarlama ve
Finans'ta etkin çalışan olmadığı için teklif ve fiyatlandırma `unstaffed`
kaldı, patrona 2 yükseltme gitti. Patron Elif ve İrem'i etkinleştirince
bağımlılık sonuçları onlara paylaşıldı, işler tamamlandı ve Atlas sentezi
`awaiting_approval` durumuna geçti. 4 ajan çağrısı, 0 token (MOCK). Hem
pytest'te hem canlı uvicorn + worker sürecinde doğrulandı.
