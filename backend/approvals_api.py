"""Patron onaylarını kategorilere ayrılmış tek listede toplayan API.

Uç nokta yalnız okur ve hiçbir kararı kendiliğinden vermez. Her öğe; kime/neye
ait olduğunu, metnini ve "onaylarsan ne olur" cümlesini açıkça taşır. Eylemler
mevcut onay uç noktalarıyla (outreach, workforce, proposals, social) yapılır.
"""

import json
import re
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import Depends, FastAPI
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend import outreach, pipeline
from backend.models import (
    Business,
    Employee,
    Goal,
    GoalRun,
    Lead,
    Meeting,
    MeetingDecision,
    OutreachDraft,
    Proposal,
    SocialPost,
    ToolCall,
    User,
    WorkItem,
)

RETRYABLE = ("smtp_auth", "smtp_connect")
MEDIA_LABELS = {"IMAGE": "Instagram gönderisi", "REELS": "Instagram Reels videosu", "STORIES": "Instagram hikâyesi"}
MEDIA_SHORT = {"IMAGE": "gönderi", "REELS": "Reels videosu", "STORIES": "hikâye"}
ACCESS_LABELS = {"read": "Okuma", "write": "Yazma", "external": "Dış işlem"}

CATEGORY_TEXT = {
    "email": (
        "E-posta",
        "E-posta",
        "Müşterilere gidecek e-postalar. Karar bekleyenleri sen onaylarsın; Atlas'ın onayladıkları "
        "gönderim sırasına girer ve hafta içi 11:30–17:00 arasında otomatik gider.",
    ),
    "whatsapp": (
        "WhatsApp mesajları",
        "WhatsApp",
        "Elle gönderilecek WhatsApp mesajları. Onaylarsan mesaj hazırlanır; 'WhatsApp'ta aç' bağlantısıyla "
        "kendi telefonundan gönderirsin, sonra 'Gönderdim' işaretlersin. Sistem müşteriye kendiliğinden "
        "WhatsApp mesajı göndermez.",
    ),
    "report": (
        "Atlas raporları",
        "Atlas raporları",
        "Atlas'ın günlük araştırma ve analiz raporları. Onaylarsan yalnızca bu rapor kabul edilir; "
        "dışarıya mesaj gitmez, müşteriye bir şey gönderilmez.",
    ),
    "proposal": (
        "Teklifler",
        "Teklifler",
        "Müşterilere hazırlanan teklifler. Onaylarsan teklif kabul edilir ve aday 'Nitelikli' aşamasına geçer; "
        "teklif müşteriye otomatik gönderilmez.",
    ),
    "social": (
        "Sosyal medya",
        "Sosyal medya",
        "Instagram gönderileri. Onaylarsan planlanan saatte yayımlanır; yayından önce istediğin zaman iptal edebilirsin.",
    ),
    "tool": (
        "Araç çağrıları",
        "Araç çağrıları",
        "Çalışanların araç istekleri. Onay yalnız kararı kaydeder; dış işlem entegrasyonu bağlı olmadığı için "
        "hiçbir mesaj, satın alma veya yayın yapılmaz.",
    ),
    "decision": (
        "Toplantı kararları",
        "Toplantı kararları",
        "Toplantılarda patron kararı isteyen maddeler. Karar bir kez verilir ve geri alınamaz; dış işlem oluşturmaz.",
    ),
}


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _clip(text: object, limit: int) -> str:
    clean = " ".join(str(text or "").split())
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def _price(kurus: int) -> str:
    return f"{kurus / 100:,.0f} ₺".replace(",", ".")


def _plain_report(text: str | None) -> str:
    """Rapor önizlemesi için Markdown işaretlerini sadeleştirir."""
    lines = []
    for raw in str(text or "").splitlines():
        line = raw.strip()
        if not line or set(line) <= {"-", "|", " ", ":"}:
            continue
        line = re.sub(r"^#{1,6}\s*", "", line).replace("**", "").replace("__", "")
        lines.append(line)
    return " ".join(lines)


def _source_label(created_by: str | None) -> str:
    value = created_by or ""
    if value == "pipeline":
        return "Atlas satış hattı"
    if value == "manual_digest":
        return "Atlas günlük paketi"
    if value.startswith("employee"):
        return "Çalışan taslağı"
    return "Elle hazırlandı"


def _recipient_source_label(source: str | None) -> str:
    if source == "kayıt":
        return "işletme kaydı"
    if source == "site":
        return "işletmenin web sitesi"
    return "bilinmeyen kaynak"


def _step_label(step: int | None) -> str:
    if step == 2:
        return "2. dokunuş · hatırlatma"
    if step == 3:
        return "3. dokunuş · son mesaj"
    return "İlk mesaj"


def _report_title(instruction: str) -> str:
    low = instruction.casefold()
    if "potansiyel müşteri" in low or "müşteri araştırma" in low:
        return "Günlük müşteri araştırması raporu"
    if "freelance" in low or "iş fırsat" in low:
        return "Günlük iş fırsatları raporu"
    if "içerik" in low:
        return "İçerik planı raporu"
    return _clip(instruction, 70)


def _category(key: str, *, pending: list[dict], queued: list[dict] | None = None,
              queued_label: str | None = None, queued_note: str | None = None) -> dict[str, Any]:
    label, short_label, description = CATEGORY_TEXT[key]
    return {
        "key": key,
        "label": label,
        "short_label": short_label,
        "description": description,
        "pending": len(pending),
        "items": pending,
        "queued": queued or [],
        "queued_label": queued_label,
        "queued_note": queued_note,
    }


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def business_names(db: Session, company_id: int, ids: set[int]) -> dict[int, dict[str, str]]:
        if not ids:
            return {}
        rows = db.execute(select(Business.id, Business.data).where(
            Business.company_id == company_id, Business.id.in_(ids)))
        out: dict[int, dict[str, str]] = {}
        for business_id, data in rows:
            data = data or {}
            out[business_id] = {
                "name": str(data.get("name") or "İşletme"),
                "city": str(data.get("city") or ""),
                "category": str(data.get("category") or ""),
            }
        return out

    def outreach_item(row: OutreachDraft, business: dict[str, str] | None, channel: str) -> dict[str, object]:
        name = business["name"] if business else "İşletme"
        view = outreach.view(row, name if business else None)
        body = str(view["body"] or "")
        item: dict[str, object] = {
            "id": f"outreach-{row.id}",
            "kind": channel,
            "outreach_id": row.id,
            "channel": row.channel,
            "status": row.status,
            "business_name": name if business else None,
            "business_city": business["city"] if business else "",
            "recipient": row.recipient,
            "recipient_source": row.recipient_source,
            "subject": row.subject or None,
            "body": body,
            "summary": _clip(body, 170),
            "created_at": _iso(row.created_at),
            "decided_at": _iso(row.decided_at),
            "sent_at": _iso(row.sent_at),
            "error_code": row.error_code,
            "legacy_no_recipient": row.recipient is None,
            "needs_reconfirm": outreach.needs_reconfirm(row),
            "step": row.step,
            "whatsapp_url": view.get("whatsapp_url"),
            "meta": [],
            "note": None,
        }
        return item

    def email_category(db: Session, company_id: int, now: datetime, state: Any) -> dict[str, Any]:
        rows = list(db.scalars(select(OutreachDraft).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "email",
            OutreachDraft.status.in_(("draft", "awaiting_approval", "approved", "unknown", "failed")),
        ).order_by(OutreachDraft.id.desc()).limit(200)))
        names = business_names(db, company_id, {row.business_id for row in rows if row.business_id})
        auto_on = pipeline.auto_send_on(state)
        running = pipeline.enabled() and not pipeline.paused(state)
        pending: list[dict] = []
        queued: list[dict] = []
        for row in rows:
            item = outreach_item(row, names.get(row.business_id or -1), "email")
            item["title"] = f"{item['business_name'] or 'İşletme'} adresine e-posta"
            item["to"] = row.recipient or "Alıcı adresi yok"
            meta = [_source_label(row.created_by)]
            if row.status == "approved":
                if outreach.needs_reconfirm(row):
                    item["effect"] = ("Bu e-posta eski akışla, alıcı gösterilmeden onaylanmış. Alıcıyı kontrol edip "
                                      "yeniden onayla; ardından 'Gönder' ile yollayabilirsin.")
                    item["actions"] = ["approve", "reject"] if row.recipient else ["reject"]
                    item["note"] = "Alıcı adresi yoksa onaylanamaz." if not row.recipient else None
                    item["meta"] = meta + ["Yeniden onay gerekli"]
                    pending.append(item)
                elif row.approved_by == "atlas":
                    item["queued_kind"] = "auto"
                    if not pipeline.enabled():
                        auto_text = "Satış hattı şu an kapalı; otomatik gönderim yapılmaz."
                    elif not running:
                        auto_text = "Satış hattı duraklatıldı; devam ettirilene kadar gönderilmez."
                    elif not auto_on:
                        auto_text = "Otomatik gönderim kapalı; açılana kadar sırada bekler."
                    else:
                        auto_text = "Hafta içi 11:30–17:00 arasında otomatik gönderilecek."
                    item["effect"] = f"Onay gerekmiyor: Atlas onayladı. {auto_text} İstemiyorsan reddedebilirsin."
                    item["actions"] = ["reject"]
                    item["meta"] = meta + ["Atlas onayladı", "Gönderim sırasında"]
                    queued.append(item)
                else:
                    item["queued_kind"] = "manual"
                    item["effect"] = "Onaylandı. Göndermek için 'Gönder' düğmesine bas; e-posta hemen yollanır."
                    item["actions"] = ["send", "reject"]
                    item["meta"] = meta + ["Sen onayladın", "Gönderime hazır"]
                    queued.append(item)
                continue
            if row.status in ("draft", "awaiting_approval"):
                item["effect"] = ("Onaylarsan e-posta gönderime hazırlanır. Ardından bu sayfadaki 'Gönder' "
                                  "düğmesiyle hemen yollayabilirsin.")
                item["actions"] = ["approve", "reject", "edit"] if row.recipient else ["reject"]
                if not row.recipient:
                    item["note"] = "Eski taslak: alıcı adresi yok, onaylanamaz."
                item["meta"] = meta + ["Onay bekliyor"]
                pending.append(item)
            elif row.status == "unknown":
                item["title"] = f"{item['business_name'] or 'İşletme'} adresine e-posta · sonuç belirsiz"
                item["effect"] = ("Gönderim sonucu belirsiz. E-postanı 'Gönderilmiş' klasöründe kontrol et: "
                                  "gönderildiyse 'Gönderilmiş', gitmediyse 'Gönderilmemiş' seç. Otomatik tekrar edilmez.")
                item["actions"] = ["resolve_sent", "resolve_not_sent"]
                item["meta"] = meta + ["Sonuç belirsiz"]
                pending.append(item)
            elif row.status == "failed":
                item["title"] = f"{item['business_name'] or 'İşletme'} adresine e-posta · gönderilemedi"
                retryable = row.error_code in RETRYABLE
                item["effect"] = ("Gönderim başarısız oldu. Bağlantı/kimlik hatasıysa 'Tekrar dene', değilse "
                                  "'Vazgeç' seç." if retryable else
                                  "Gönderim başarısız oldu. Tekrar denemek güvenli değil; 'Vazgeç' ile kapatabilirsin.")
                item["actions"] = (["retry"] if retryable else []) + ["resolve_not_sent"]
                item["meta"] = meta + ["Başarısız"] + ([f"Hata: {row.error_code}"] if row.error_code else [])
                pending.append(item)
        queued_label = "Gönderim sırasında bekleyen e-postalar"
        queued_note = ("Onay gerekmiyor: Atlas'ın onayladıkları hafta içi 11:30–17:00 arasında otomatik gider. "
                       "İstemediğini reddedebilirsin.") if any(q.get("queued_kind") == "auto" for q in queued) else None
        if any(q.get("queued_kind") == "manual" for q in queued):
            queued_note = "Onayladığın e-postaları 'Gönder' düğmesiyle hemen yollayabilirsin."
        return _category("email", pending=pending, queued=queued, queued_label=queued_label, queued_note=queued_note)

    def whatsapp_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = list(db.scalars(select(OutreachDraft).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "whatsapp",
            OutreachDraft.status.in_(("draft", "awaiting_approval", "approved", "unknown", "failed")),
        ).order_by(OutreachDraft.id.desc()).limit(200)))
        names = business_names(db, company_id, {row.business_id for row in rows if row.business_id})
        pending: list[dict] = []
        queued: list[dict] = []
        for row in rows:
            item = outreach_item(row, names.get(row.business_id or -1), "whatsapp")
            item["title"] = f"{item['business_name'] or 'İşletme'} için WhatsApp mesajı"
            item["to"] = row.recipient or "Numara yok"
            base_meta = [_step_label(row.step), _source_label(row.created_by)]
            if row.status == "approved" and not outreach.needs_reconfirm(row) and item["whatsapp_url"]:
                item["effect"] = ("Onaylandı. 'WhatsApp'ta aç' ile mesajı kendi telefonundan gönder, "
                                  "ardından 'Gönderdim' işaretle.")
                item["actions"] = ["open_whatsapp", "mark_sent", "reject"]
                item["meta"] = base_meta + ["Onaylandı", "Gönderilmeyi bekliyor"]
                item["note"] = f"Numara {_recipient_source_label(row.recipient_source)}; WhatsApp hesabı doğrulanmadı."
                queued.append(item)
                continue
            if row.status == "approved" and outreach.needs_reconfirm(row):
                item["effect"] = ("Bu mesaj eski akışla, alıcı gösterilmeden onaylanmış. Numarayı kontrol edip "
                                  "yeniden onayla; ardından WhatsApp'ta açıp gönderirsin.")
                item["actions"] = ["approve", "reject"] if row.recipient else ["reject"]
                item["meta"] = base_meta + ["Yeniden onay gerekli"]
                pending.append(item)
                continue
            if row.status in ("draft", "awaiting_approval"):
                item["effect"] = ("Onaylarsan mesaj gönderime hazırlanır; 'WhatsApp'ta aç' bağlantısıyla kendi "
                                  "telefonundan gönderirsin, ardından 'Gönderdim' işaretlersin.")
                item["actions"] = ["approve", "reject", "edit"] if row.recipient else ["reject"]
                item["note"] = (f"Numara {_recipient_source_label(row.recipient_source)}; WhatsApp hesabı olduğu "
                                "doğrulanmadı. Göndermeden önce kontrol et.")
                item["meta"] = base_meta + ["Onay bekliyor"]
                pending.append(item)
            elif row.status == "unknown":
                item["title"] = f"{item['business_name'] or 'İşletme'} · WhatsApp sonucu belirsiz"
                item["effect"] = ("Gönderim sonucu belirsiz. Telefonundan gönderdiysen 'Gönderilmiş', "
                                  "göndermediysen 'Gönderilmemiş' seç.")
                item["actions"] = ["resolve_sent", "resolve_not_sent"]
                item["meta"] = base_meta + ["Sonuç belirsiz"]
                pending.append(item)
            elif row.status == "failed":
                item["title"] = f"{item['business_name'] or 'İşletme'} · WhatsApp gönderilemedi"
                item["effect"] = "Gönderim başarısız oldu. 'Vazgeç' ile kapatabilirsin."
                item["actions"] = ["resolve_not_sent"]
                item["meta"] = base_meta + ["Başarısız"]
                pending.append(item)
        return _category(
            "whatsapp", pending=pending, queued=queued,
            queued_label="Onaylanmış, gönderilmeyi bekleyen WhatsApp mesajları",
            queued_note=("Onaylandı. 'WhatsApp'ta aç' ile kendi telefonundan gönder, ardından 'Gönderdim' işaretle."
                         if queued else None),
        )

    def report_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = db.execute(
            select(GoalRun, Goal.instruction).join(Goal, Goal.id == GoalRun.goal_id).where(
                GoalRun.company_id == company_id, GoalRun.status == "awaiting_approval",
            ).order_by(GoalRun.created_at.desc(), GoalRun.goal_id.desc()).limit(100)
        ).all()
        goal_ids = [run.goal_id for run, _ in rows]
        counts: dict[int, int] = {}
        if goal_ids:
            counts = dict(db.execute(
                select(WorkItem.goal_id, func.count()).where(WorkItem.goal_id.in_(goal_ids)).group_by(WorkItem.goal_id)
            ).tuples().all())
        items: list[dict] = []
        for run, instruction in rows:
            report = run.final_report or ""
            item = {
                "id": f"report-{run.goal_id}",
                "kind": "report",
                "goal_id": run.goal_id,
                "title": _report_title(instruction),
                "instruction": instruction,
                "reference": f"#{run.goal_id}",
                "summary": _clip(_plain_report(report), 200),
                "body": report,
                "created_at": _iso(run.created_at),
                "plan_source": run.plan_source,
                "items_count": counts.get(run.goal_id, 0),
                "meta": [f"Hedef #{run.goal_id}", "Atlas"] + ([f"{counts.get(run.goal_id, 0)} iş"] if counts.get(run.goal_id) else []),
                "note": "Bu rapor MOCK (doğrulanmamış) kaynaktan üretildi." if run.plan_source == "MOCK" else None,
                "effect": "Onaylarsan bu rapor kabul edilir. Dışarıya mesaj gönderilmez, müşteriye bir şey gitmez.",
                "actions": ["approve", "reject"],
            }
            items.append(item)
        return _category("report", pending=items)

    def proposal_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = db.execute(
            select(Proposal, Lead, Business).join(Lead, Lead.id == Proposal.lead_id)
            .join(Business, Business.id == Lead.business_id).where(
                Business.company_id == company_id, Proposal.status == "awaiting_approval",
            ).order_by(Proposal.id.desc()).limit(100)
        ).all()
        items: list[dict] = []
        for proposal, lead, business in rows:
            data = business.data or {}
            name = str(data.get("name") or "İşletme")
            city = str(data.get("city") or "")
            meta = [f"Teklif #{proposal.id}", _price(proposal.price_kurus)] + ([city] if city else [])
            items.append({
                "id": f"proposal-{proposal.id}",
                "kind": "proposal",
                "proposal_id": proposal.id,
                "lead_id": lead.id,
                "business_name": name,
                "title": f"{name} için teklif",
                "summary": _clip(proposal.scope, 180),
                "body": proposal.scope,
                "price_kurus": proposal.price_kurus,
                "price_text": _price(proposal.price_kurus),
                "created_at": None,
                "meta": meta,
                "note": None,
                "effect": ("Onaylarsan teklif onaylanır ve aday 'Nitelikli' aşamasına geçer. "
                           "Teklif müşteriye otomatik gönderilmez."),
                "actions": ["approve", "reject"],
            })
        return _category("proposal", pending=items)

    def social_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = list(db.scalars(select(SocialPost).where(
            SocialPost.company_id == company_id, SocialPost.status == "draft", SocialPost.approved_at.is_(None),
        ).order_by(SocialPost.id.desc()).limit(50)))
        items: list[dict] = []
        for row in rows:
            label = MEDIA_LABELS.get(row.media_type, "Instagram gönderisi")
            short = MEDIA_SHORT.get(row.media_type, "gönderi")
            when = "planlanan saatte yayımlanır" if row.scheduled_at else "onaylandıktan sonra yayımlanmaya hazırlanır"
            items.append({
                "id": f"social-{row.id}",
                "kind": "social",
                "post_id": row.id,
                "asset_id": row.asset_id,
                "media_type": row.media_type,
                "title": f"{label} onayı",
                "summary": _clip(row.caption, 180),
                "body": row.caption,
                "scheduled_at": _iso(row.scheduled_at),
                "created_at": _iso(row.created_at),
                "meta": [f"Gönderi #{row.id}"] + (["Yapay zekâ içeriği"] if row.ai_generated else []),
                "note": None,
                "effect": f"Onaylarsan bu {short} Instagram'da {when}.",
                "actions": ["approve", "cancel"],
            })
        return _category("social", pending=items)

    def tool_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = list(db.scalars(select(ToolCall).where(
            ToolCall.company_id == company_id, ToolCall.status == "awaiting_approval",
        ).order_by(ToolCall.id.desc()).limit(50)))
        employees = {row.id: row.name for row in db.scalars(select(Employee).where(Employee.company_id == company_id))}
        items: list[dict] = []
        for row in rows:
            arguments = row.arguments if isinstance(row.arguments, dict) else {}
            text = json.dumps(arguments, ensure_ascii=False, indent=2) if arguments else (row.result_summary or "")
            items.append({
                "id": f"tool-{row.id}",
                "kind": "tool",
                "tool_call_id": row.id,
                "goal_id": row.goal_id,
                "title": f"{employees.get(row.employee_id, 'Çalışan')} · {row.tool} aracı",
                "summary": _clip(text, 180),
                "body": text,
                "created_at": _iso(row.created_at),
                "meta": [f"Çağrı #{row.id}", ACCESS_LABELS.get(row.access, row.access)]
                        + ([f"Hedef #{row.goal_id}"] if row.goal_id else []),
                "note": None,
                "effect": ("Onay yalnız kararı kaydeder. Dış işlem entegrasyonu bağlı olmadığı için hiçbir mesaj, "
                           "satın alma veya yayın yapılmaz."),
                "actions": ["approve", "reject"],
            })
        return _category("tool", pending=items)

    def decision_category(db: Session, company_id: int) -> dict[str, Any]:
        rows = db.execute(
            select(MeetingDecision, Meeting).join(Meeting, Meeting.id == MeetingDecision.meeting_id).where(
                Meeting.company_id == company_id, MeetingDecision.status == "open",
                or_(MeetingDecision.requires_patron.is_(True), MeetingDecision.kind == "approval_required"),
            ).order_by(MeetingDecision.id.desc()).limit(50)
        ).all()
        owners = {row.id: row.name for row in db.scalars(select(Employee).where(Employee.company_id == company_id))}
        items: list[dict] = []
        for decision, meeting in rows:
            meta = [f"Toplantı #{meeting.id}", _clip(meeting.topic, 60)]
            if decision.owner_employee_id and owners.get(decision.owner_employee_id):
                meta.append("Sorumlu: " + owners[decision.owner_employee_id])
            if decision.due_hint:
                meta.append("Süre: " + decision.due_hint)
            items.append({
                "id": f"decision-{decision.id}",
                "kind": "decision",
                "meeting_id": meeting.id,
                "decision_id": decision.id,
                "title": "Toplantı kararı onayı",
                "summary": _clip(decision.content, 180),
                "body": decision.content,
                "created_at": None,
                "meta": meta,
                "note": None,
                "effect": ("Karar bir kez verilir ve geri alınamaz. Onaylanan karar hiçbir iş öğesi, mesaj veya "
                           "dış işlem oluşturmaz."),
                "actions": ["approve", "reject"],
            })
        return _category("decision", pending=items)

    @app.get("/api/approvals")
    def list_approvals(db: Db, user: Patron) -> dict[str, object]:
        now = datetime.now(UTC)
        outreach.expire_stuck(db, user.company_id)
        db.commit()
        state = pipeline.get_state(db, user.company_id)
        categories = [
            email_category(db, user.company_id, now, state),
            whatsapp_category(db, user.company_id),
            report_category(db, user.company_id),
            proposal_category(db, user.company_id),
            social_category(db, user.company_id),
            tool_category(db, user.company_id),
            decision_category(db, user.company_id),
        ]
        return {
            "generated_at": now.isoformat(),
            "total": sum(category["pending"] for category in categories),
            "categories": categories,
        }
