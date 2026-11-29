# İş Gücü ve Sanal Ofis API Sözleşmesi

Tüm uç noktalar patron oturum çerezi ister (`401` aksi hâlde) ve yalnız
oturumdaki şirketin verisini döndürür (başka şirket kaynağı `404`).
Gerçek zamanlılık şu an **yoklama** ile sağlanır (önerilen 10–15 sn, sekme
görünürken). Hiçbir uç nokta tahmini ilerleme yüzdesi üretmez.

## Hedefler

| Yöntem | Yol | Açıklama |
| --- | --- | --- |
| POST | `/api/workforce/goals` | `{instruction, max_agent_calls?≤30, max_messages?≤200, token_budget?≤500000}` → `201 {id}` |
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

## Sanal ofis anlık görüntüsü

`GET /api/workforce/office`

```json
{
  "generated_at": "2026-11-29T10:00:00+00:00",
  "emergency_stop": false,
  "meetings": [],
  "employees": [{
    "employee_id": 3, "name": "Arda", "department": "Satış",
    "state": "working",
    "current_item": {"id": 12, "title": "Müşteri araştırma planı", "status": "running", "goal_id": 9},
    "goal_progress": {"goal_id": 9, "items_done": 2, "items_total": 4},
    "last_activity_at": "2026-11-29T09:59:40+00:00",
    "messages": {"inbound": 1, "outbound": 3},
    "tokens_today": 0, "reports": 1, "errors": 0
  }]
}
```

`state` eşlemesi (animasyon yalnız bu değerden türetilmeli):

| state | Kaynak | Önerilen görsel |
| --- | --- | --- |
| `emergency_stop` | `operations.stopped` | kırmızı uyarı |
| `inactive` | `employees.active=false` | kapalı monitör |
| `working` | çalışanın `running` iş öğesi var | yazma animasyonu |
| `queued` | sırada iş öğesi var | sıra göstergesi |
| `waiting_dependency` | bağımlılık bekleyen iş öğesi | bekleme |
| `idle` | açık iş yok | sakin |

`goal_progress` gerçek iş öğesi sayısıdır, yüzde değildir. `meetings` Faz 5
uygulanana kadar boş listedir.

## Frontend entegrasyon notları
- Mevcut `web/hq.js` departman düzeyindeki `/api/goals` ve
  `/api/goals/{id}/assignments` verisini kullanıyor. Kişi düzeyi durum için
  `employeeState` fonksiyonu `/api/workforce/office` `state` alanıyla
  değiştirilebilir; profil çekmecesi `/api/workforce/agents/{id}` ile doldurulur.
- Hedef/komuta ekranı `/api/workforce/goals` + `decision` uç noktalarını kullanır.
- `output_source == "MOCK"` olan içerik arayüzde açıkça MOCK etiketli gösterilmelidir.
