"""Departman veri bağlamı (Faz 3): ajan çağrısından önce şirketin gerçek, dahili kayıtlarını okur.

Yalnızca `read` erişimli ve `internal` sağlayıcılı araçlar kullanılır; her kaynak çalışanın etkin araç yetkisiyle
denetlenir (yetkisizse reddedilen çağrı kaydedilir, veri verilmez). Hiçbir ağ çağrısı yoktur. Veri yoksa bu
açıkça yazılır ("CRM'de kayıt yok"); işletme, fiyat veya müşteri uydurulmaz. Her satır `[VERİ · araç]` ile
etiketlenir; toplam bağlam 3000 karakteri aşmaz. Bağlam çekimi `tool_calls` tablosuna `done`/`SYSTEM` olarak
yazılır ve hedefin araç çağrısı sınırına sayılmaz (dahili, kotasız).
"""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import finance, tools
from backend.agents import effective_tools
from backend.outreach import normalize_phone
from backend.models import (
    AgentProfile, AgentRun, Business, ConversationMessage, DailyTokenBudget, Employee, FinanceEntry, Goal, Lead,
    Opportunity, ProviderUsage, Task, ToolCall, WorkItem,
)
from backend.sales import SERVICES

# Dahili veri bağlamı kayıtları (reddedilenler dahil) açık işaretle (`arguments.context = true`) ayrılır; araç
# sayaçlarına, hedef sınırına ve varsayılan listelemeye sayılmaz. İşaret yalnız `record` tarafından yazılır
# (`tools.sanitize_args` ajan kaynaklı `context` anahtarını atar).
CONTEXT_MARK = {"context": True}
IS_CONTEXT = func.coalesce(ToolCall.arguments["context"].as_string(), "false") == "true"
NOT_CONTEXT = ~IS_CONTEXT
MAX_CONTEXT_CHARS = 3000
TOP_BUSINESSES = 20
LEAD_LINES, CONVERSATION_LEADS, CONVERSATION_BODY = 10, 8, 80

LEADS = ("crm.read_leads", "discovery.read_businesses")
SKILL_SOURCES: dict[str, tuple[str, ...]] = {
    **{skill: LEADS for skill in ("lead_research", "sales_strategy", "follow_up", "scoring")},
    "proposal": ("crm.read_leads", "sales.read_catalog"),
    **{skill: ("finance.read_summary", "sales.read_catalog", "finance.api_usage")
       for skill in ("pricing", "cost", "revenue", "budget_tracking", "collections")},
    **{skill: ("discovery.read_businesses",)
       for skill in ("tech_analysis", "web_review", "seo", "quality", "automation", "project_plan")},
    **{skill: ("discovery.read_businesses", "sales.read_catalog") for skill in ("campaign", "content", "market_research")},
    "support": ("support.read_conversations",), "satisfaction": ("support.read_conversations",),
    "crm": ("crm.read_leads", "support.read_conversations"),
    **{skill: ("opportunities.read",) for skill in ("freelance_research", "requirements", "application")},
}
WEB_TOOL = "web.audit_site"  # bu aracı kullanabilen çalışan işletmenin herkese açık web adresini de görür
WEB_SKILLS = frozenset({"tech_analysis", "web_review", "seo", "quality", "automation", "project_plan"})
PHONE_TOOL = "crm.draft_outreach"  # bu aracı kullanabilen (veya satış/araştırma becerili) çalışan telefon DURUMUNU görür
PHONE_SKILLS = frozenset({"campaign", "content", "market_research"})


@dataclass(frozen=True)
class Entry:
    tool: str
    summary: str
    count: int
    denied: bool = False


@dataclass
class Gathered:
    entries: list[Entry] = field(default_factory=list)

    def as_context(self) -> tuple[dict[str, str], ...]:
        """Sağlayıcıya giden yapılandırılmış liste; reddedilen kaynaklar veri olarak verilmez."""
        return tuple({"tool": entry.tool, "summary": entry.summary, "count": str(entry.count)}
                     for entry in self.entries if not entry.denied)


def _clean(text: object, limit: int) -> str:
    """Kayıt metnini tek satıra indirir; köşeli parantez (sahte etiket) ve kontrol karakterlerini atar."""
    flat = re.sub(r"[\[\]\x00-\x1f\x7f-\x9f]", " ", str(text or ""))
    return " ".join(flat.split())[:limit]


def _tl(kurus: int) -> str:
    return f"{kurus / 100:,.2f} TL"


def _label(tool_id: str) -> str:
    return f"[VERİ · {tool_id}]"


def _fit(head: str, parts: list[str], limit: int, total: int) -> str:
    """Başlığa sığdığı kadar parça ekler; kesildiyse kaç kaydın gösterildiğini yazar."""
    text, shown = head, 0
    for part in parts:
        if len(text) + len(part) + 2 > limit - 28:
            break
        text += ("" if shown == 0 else "; ") + part
        shown += 1
    if shown < total:
        text += f" … ({total} kayıttan {shown} gösterildi)"
    return text[:limit]


# --- kaynak okuyucular: (özet, kayıt sayısı) ---------------------------------------------------------------

def leads_summary(db: Session, company_id: int, limit: int) -> tuple[str, int]:
    tool = _label("crm.read_leads")
    counts = dict(db.execute(select(Lead.status, func.count()).join(Business, Business.id == Lead.business_id)
                             .where(Business.company_id == company_id).group_by(Lead.status)).tuples().all())
    total = sum(counts.values())
    if not total:
        return f"{tool} CRM'de kayıt yok (0 aday).", 0
    rows = db.execute(select(Lead, Business).join(Business, Business.id == Lead.business_id)
                      .where(Business.company_id == company_id, Lead.status != "opted_out")
                      .order_by(Lead.id.desc()).limit(LEAD_LINES)).all()
    head = f"{tool} CRM'de {total} aday (durumlar: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())) + "); son adaylar: "
    parts = [f"#{lead.id} {_clean(business.data.get('name'), 60)} ({lead.status})" for lead, business in rows]
    return _fit(head, parts, limit, len(parts)), total


def phone_status(value: object) -> str:
    """Numarayı sızdırmadan durum: cep (geçerli Türk cep numarası), sabit (var ama cep değil), yok."""
    if normalize_phone(value) is not None:
        return "cep"
    return "sabit" if isinstance(value, str) and re.search(r"\d", value) else "yok"


def businesses_summary(db: Session, company_id: int, limit: int, web: bool = False, phone: bool = False) -> tuple[str, int]:
    """İşletme özeti. Her satırda `id N` bulunur: kimlik tabanlı araçlar (web.audit_site, crm.create_lead_draft)
    bunu business_id olarak kullanır. Web adresi (işletmenin herkese açık sitesi; kişisel veri değil) yalnız `web`
    açıksa yazılır. Telefon numarasının kendisi asla yazılmaz; `phone` açıksa yalnız durum (cep/sabit/yok) eklenir."""
    tool = _label("discovery.read_businesses")
    rows = list(db.scalars(
        select(Business).outerjoin(Lead, Lead.business_id == Business.id)
        .where(Business.company_id == company_id, (Lead.id.is_(None)) | (Lead.status != "opted_out"))
        .order_by(Business.id.desc()).limit(200)))
    total = int(db.scalar(select(func.count()).select_from(Business).where(Business.company_id == company_id)) or 0)
    if not rows:
        return f"{tool} Keşfedilmiş işletme kaydı yok (0 kayıt).", 0

    def score(row: Business) -> float:
        value = row.data.get("score")
        return float(value) if isinstance(value, (int, float)) else -1.0

    top = sorted(rows, key=lambda row: (-score(row), row.id))[:TOP_BUSINESSES]
    parts = []
    for row in top:
        data = row.data
        found = data.get("findings")
        notes = [f"{_clean(item.get('code'), 30)}: {_clean(item.get('evidence'), 50)}"
                 for item in (found if isinstance(found, list) else [])[:2] if isinstance(item, dict)]
        text = (f"id {row.id} {_clean(data.get('name'), 60)} ({_clean(data.get('city'), 30)}, {_clean(data.get('category'), 30)}, "
                f"puan {data.get('score', '?')}, kaynak {row.source}")
        if phone:
            text += f", tel: {phone_status(data.get('phone'))}"
        if web:
            text += f", web {_clean(data.get('website'), 80) or 'yok (web.audit_site isteme)'}"
            if notes:
                text += ", bulgular: " + " | ".join(notes)
        parts.append(text + ")")
    head = f"{tool} {total} işletme kayıtlı; puana göre ilk {len(top)}: "
    return _fit(head, parts, limit, len(parts)), total


def catalog_summary(db: Session, company_id: int, limit: int) -> tuple[str, int]:
    tool = _label("sales.read_catalog")
    parts = [f"{service.name} ({service.code}) asgari {_tl(service.minimum_kurus)}" for service in SERVICES]
    return _fit(f"{tool} Hizmet kataloğunda {len(SERVICES)} hizmet: ", parts, limit, len(parts)), len(SERVICES)


def finance_summary(db: Session, company_id: int, limit: int) -> tuple[str, int]:
    tool = _label("finance.read_summary")
    money = finance.report(db, company_id)
    entries = int(db.scalar(select(func.count()).select_from(FinanceEntry).where(FinanceEntry.company_id == company_id)) or 0)
    head = (f"{tool} Finans kaydı {entries} satır; limit {_tl(money['limit_kurus'])}, harcanan {_tl(money['spent_kurus'])}, "
            f"rezerve {_tl(money['reserved_kurus'])}, kullanılabilir {_tl(money['available_kurus'])}, tahsil edilen "
            f"{_tl(money['received_kurus'])}, net nakit {_tl(money['net_cash_kurus'])}, potansiyel "
            f"{_tl(money['potential_kurus'])}.")
    if not entries and not money["limit_kurus"]:
        head += " Finans kaydı yok; maliyet verisi eksik."
    return head[:limit], entries


def api_usage_summary(db: Session, company_id: int, limit: int = 900) -> tuple[str, int]:
    """Bugünkü (UTC) token kullanımı sağlayıcı bazında; ajan çağrıları ve Atlas/toplantı çağrıları."""
    tool = _label("finance.api_usage")
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    used: dict[str, int] = {}
    for provider, tokens in db.execute(
            select(AgentRun.provider, func.coalesce(func.sum(func.coalesce(AgentRun.total_tokens, AgentRun.reserved_tokens)), 0))
            .join(WorkItem, WorkItem.id == AgentRun.work_item_id)
            .where(WorkItem.company_id == company_id, AgentRun.created_at >= start, AgentRun.created_at < end)
            .group_by(AgentRun.provider)).tuples():
        used[provider] = used.get(provider, 0) + int(tokens or 0)
    for provider_name, tokens in db.execute(
            select(ProviderUsage.provider,
                   func.coalesce(func.sum(func.coalesce(ProviderUsage.total_tokens, ProviderUsage.reserved_tokens, 0)), 0))
            .join(Task, Task.id == ProviderUsage.task_id).join(Goal, Goal.id == Task.goal_id)
            .where(Goal.company_id == company_id, ProviderUsage.employee_id.is_not(None),
                   ProviderUsage.created_at >= start, ProviderUsage.created_at < end)
            .group_by(ProviderUsage.provider)).tuples():
        name = str(provider_name or "evren")
        used[name] = used.get(name, 0) + int(tokens or 0)
    budget = db.get(DailyTokenBudget, (company_id, 0))
    cap = budget.limit_tokens if budget else 0
    total = sum(used.values())
    if not used:
        return f"{tool} Bugün AI/API kullanımı kaydı yok (0 token); günlük şirket sınırı {cap} token."[:limit], 0
    parts = [f"{name} {tokens} token" for name, tokens in sorted(used.items())]
    return f"{tool} Bugün (UTC) AI/API kullanımı: {'; '.join(parts)} (toplam {total}); günlük şirket sınırı {cap} token."[:limit], len(used)


def conversations_summary(db: Session, company_id: int, limit: int, leads: int = CONVERSATION_LEADS) -> tuple[str, int]:
    tool = _label("support.read_conversations")
    from backend import memory
    base = (select(ConversationMessage, Lead, Business).join(Lead, Lead.id == ConversationMessage.lead_id)
            .join(Business, Business.id == Lead.business_id)
            .where(Business.company_id == company_id, Lead.status != "opted_out"))
    states = dict(db.execute(select(ConversationMessage.state, func.count()).join(Lead, Lead.id == ConversationMessage.lead_id)
                             .join(Business, Business.id == Lead.business_id)
                             .where(Business.company_id == company_id, Lead.status != "opted_out")
                             .group_by(ConversationMessage.state)).tuples().all())
    total = sum(states.values())
    if not total:
        return f"{tool} Müşteri görüşmesi kaydı yok (0 mesaj).", 0
    latest: dict[int, tuple[ConversationMessage, Business]] = {}
    for message, lead, business in db.execute(base.order_by(ConversationMessage.id.desc()).limit(100)).all():
        latest.setdefault(lead.id, (message, business))
    parts = []
    for lead_id, (message, business) in list(latest.items())[:leads]:
        body = memory.sanitize_model_content(_clean(message.body, 400))[:CONVERSATION_BODY]  # kişisel veri gizlenir
        parts.append(f"#{lead_id} {_clean(business.data.get('name'), 40)} ({message.state}): '{body}'")
    counted = len(latest)
    head = (f"{tool} {counted} adayla {total} mesaj (durumlar: " + ", ".join(f"{k}={v}" for k, v in sorted(states.items()))
            + "); son mesajlar: ")
    return _fit(head, parts, limit, len(parts)), total


def opportunities_summary(db: Session, company_id: int, limit: int) -> tuple[str, int]:
    tool = _label("opportunities.read")
    rows = list(db.scalars(select(Opportunity).where(Opportunity.company_id == company_id)
                           .order_by(Opportunity.id.desc()).limit(20)))
    total = int(db.scalar(select(func.count()).select_from(Opportunity).where(Opportunity.company_id == company_id)) or 0)
    if not total:
        return f"{tool} İş fırsatı kaydı yok (0 kayıt).", 0
    parts = [f"{_clean(row.title, 80)} (beceriler: {', '.join(_clean(skill, 25) for skill in row.skills[:6])})" for row in rows]
    return _fit(f"{tool} {total} iş fırsatı kayıtlı: ", parts, limit, len(parts)), total


READERS: dict[str, Callable[..., tuple[str, int]]] = {
    "crm.read_leads": leads_summary, "discovery.read_businesses": businesses_summary,
    "sales.read_catalog": catalog_summary, "finance.read_summary": finance_summary,
    "finance.api_usage": lambda db, company_id, limit: api_usage_summary(db, company_id, limit),
    "support.read_conversations": lambda db, company_id, limit: conversations_summary(db, company_id, limit),
    "opportunities.read": opportunities_summary,
}


# --- toplama ve kayıt --------------------------------------------------------------------------------------

def gather(db: Session, employee: Employee, profile: AgentProfile, skill: str) -> Gathered:
    """Beceriye uygun, çalışanın yetkili olduğu dahili okuma kaynaklarını toplar (yazma yok)."""
    gathered = Gathered()
    sources = [tool_id for tool_id in SKILL_SOURCES.get(skill, ()) if tool_id in READERS]
    if not sources:
        return gathered
    allowed = set(effective_tools(db, profile))
    remaining = MAX_CONTEXT_CHARS
    pending = [tool_id for tool_id in sources if tool_id in allowed and tools.REGISTRY[tool_id].access == "read"
               and tools.REGISTRY[tool_id].provider == "internal"]
    # Reddedilen kaynakların sabit metni de toplam sınıra sayılır (sıradan bağımsız).
    remaining -= sum(len(tools.reason("not_permitted")) for tool_id in sources if tool_id not in pending)
    for tool_id in sources:
        if tool_id not in pending:
            gathered.entries.append(Entry(tool_id, tools.reason("not_permitted"), 0, denied=True))
            continue
        share = max(120, remaining // max(1, len(pending)))
        pending.remove(tool_id)
        reader = READERS[tool_id]
        if tool_id == "discovery.read_businesses":
            summary, count = reader(db, employee.company_id, share, skill in WEB_SKILLS or WEB_TOOL in allowed,
                                    skill in PHONE_SKILLS or PHONE_TOOL in allowed)
        else:
            summary, count = reader(db, employee.company_id, share)
        remaining -= len(summary)
        gathered.entries.append(Entry(tool_id, summary, count))
    return gathered


def record(db: Session, goal_id: int, item: WorkItem, employee: Employee, gathered: Gathered) -> None:
    """Bağlam çekimlerini `tool_calls` satırı olarak kaydeder (done/SYSTEM; reddedilenler denied)."""
    now = datetime.now(UTC)
    for entry in gathered.entries:
        db.add(ToolCall(
            company_id=employee.company_id, goal_id=goal_id, work_item_id=item.id, employee_id=employee.id,
            tool=entry.tool, access="read", status="denied" if entry.denied else "done", arguments=dict(CONTEXT_MARK),
            result_summary=entry.summary[:tools.MAX_SUMMARY], source="SYSTEM",
            error_code="not_permitted" if entry.denied else None, finished_at=now))
