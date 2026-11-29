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
| 5 | Dijital toplantı odası | 2, 4 | planned |
| 6 | Çalışan hafızası | 4 | planned |
| 7 | Çoklu model gateway | 1 | planned (arabirim hazır) |
| 8 | Planlı operasyonlar | 2, 7 | planned |
| 9 | Araç ve entegrasyon kaydı | 1 | partial (yetki modeli) |
| 10 | Sanal ofis API sözleşmesi | 1, 4 | partial (`/office` uç noktası) |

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

### Faz 3 — Departmanlar · partial
Rol kataloğu ve beceri etiketleri altı departmanı kapsar (`backend/agents.py`).
MOCK planlayıcı satış araştırması, teknik analiz, kampanya, teklif,
fiyatlandırma, destek ve freelance adımlarını üretir. Gerçek veri kaynağı
(SerpAPI, CRM verisi, web tarama, ilan kaynakları) bağlı değil; MOCK çıktı
eksik entegrasyonu açıkça yazar. Sıradaki: mevcut keşif/CRM/fırsat tablolarını
okuma araçları (Faz 9) ve gerçek sağlayıcı (Faz 7).

### Faz 4 — Çalışanlar arası iletişim · tested (temel)
`agent_messages` kalıcıdır: assignment, result, report, help_request,
escalation, review, meeting, request. Sonuçlar devir anında işi yapacak
çalışana paylaşılır; tamamlanan iş yöneticiye raporlanır; personel eksikliği
patrona yükseltilir. Yardım talebi başka departmanda alt iş açar.
Döngü engeli: hedef başına `max_agent_calls` (varsayılan 12, en çok 30),
`max_messages` (40, en çok 200), `max_depth` (2, DB en çok 3), iş başına en
çok 2 yardım talebi, hedef token bütçesi.
Kabul: `test_call_limit_and_help_depth_prevent_loops`.

### Faz 5 — Dijital toplantı odası · planned
Tasarım: `meetings`, `meeting_turns`, `meeting_actions` tabloları; Atlas
müdürlerle en çok 2 tur; her tur her katılımcı için tek çağrı ve goal_run
çağrı sınırından düşer; kararlar ve patron onayı gerektiren maddeler ayrı.
Ön koşul: gerçek sağlayıcı (Faz 7), aksi hâlde yalnız MOCK tutanak.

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

### Faz 8 — Planlı operasyonlar · planned
Mevcut `operations` zamanlayıcısı tek talimat destekler. Tasarım: varsayılan
kapalı `schedules` tablosu (sabah raporu, günlük müşteri/iş araştırması, gün
sonu raporları, haftalık finans/strateji); her biri ayrı patron onayıyla açılır
ve aynı goal_run sınırlarıyla yürür.

### Faz 9 — Araç ve entegrasyon sistemi · partial
Uygulanan: profil başına araç listesi, insan-yalnız işlemler
(`HUMAN_ONLY`), `can_use` denetimi. Kalan: okuma/yazma/harici işlem
ayrımlı araç kaydı, SerpAPI/Firecrawl/GitHub/Playwright/n8n/e-posta/CRM
adaptörleri; harici işlemler onay kuyruğuna düşer.

### Faz 10 — Sanal ofis entegrasyonu · partial
`GET /api/workforce/office` ve ajan uç noktaları hazır; sözleşme
[WORKFORCE_API.md](WORKFORCE_API.md). Frontend dalı değiştirilmedi.
Toplantı durumu Faz 5'e kadar boş liste döner.

## İlk uçtan uca senaryo sonucu (MOCK)
"Kadıköy'deki güzellik salonlarına..." hedefi: Atlas 4 iş öğesi üretti.
Arda (Satış) araştırma, Mert (Yazılım) teknik analiz yaptı. Pazarlama ve
Finans'ta etkin çalışan olmadığı için teklif ve fiyatlandırma `unstaffed`
kaldı, patrona 2 yükseltme gitti. Patron Elif ve İrem'i etkinleştirince
bağımlılık sonuçları onlara paylaşıldı, işler tamamlandı ve Atlas sentezi
`awaiting_approval` durumuna geçti. 4 ajan çağrısı, 0 token (MOCK). Hem
pytest'te hem canlı uvicorn + worker sürecinde doğrulandı.
