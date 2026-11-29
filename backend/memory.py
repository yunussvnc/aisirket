"""Çalışan kalıcı hafızası (Faz 6). Yalnız PostgreSQL; vektör veritabanı yoktur.

Kurallar: ajanlar doğrulanmış hafıza veya iş kuralı yazamaz; MOCK çıktı hiçbir zaman
doğrulanmış sayılmaz ve ajana "MOCK — doğrulanmamış taslak" olarak sunulur; müşteri
bilgisi yalnız açık rıza ile saklanır; API anahtarı benzeri içerik asla saklanmaz.
"""

import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.orm import Session

from backend.agent_provider import MemoryLine
from backend.agents import require_human
from backend.models import AgentMemory, Employee, Goal, GoalRun, WorkItem

KINDS = frozenset({"task_summary", "business_rule", "company_fact", "customer_fact", "report",
                   "strategy_success", "strategy_failure"})
PATRON_KINDS = frozenset({"business_rule", "company_fact", "customer_fact"})
RULE_KINDS = ("business_rule", "company_fact")
MAX_CONTENT = 1000
SUMMARY_OUTPUT_CHARS = 300
MAX_MEMORIES, MAX_MEMORY_CHARS = 8, 2000
MAX_ATLAS_MEMORIES, ATLAS_MEMORY_CHARS = 5, 300
LIST_LIMIT = 100
CANDIDATE_LIMIT = 200

SECRET_PATTERN = re.compile(
    r"sk-[A-Za-z0-9_\-]{6,}|Bearer\s+\S{6,}|AIza[A-Za-z0-9_\-]{8,}|gsk_[A-Za-z0-9]{6,}|nvapi-[A-Za-z0-9_\-]{6,}")
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
TOKEN = re.compile(rf"(?<![A-Za-z0-9_\-])(?!{UUID}(?![A-Za-z0-9_\-]))[A-Za-z0-9_\-]{{32,}}(?![A-Za-z0-9_\-])")
HEX_TOKEN = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{32,}(?![0-9A-Za-z])")
EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+")
PHONE = re.compile(
    r"\+\d[\d\s\-.()]{7,17}\d"  # uluslararası
    r"|(?<!\d)\(?0?[2-5]\d{2}\)?[\s\-.]?\d{3}[\s\-.]?\d{2}[\s\-.]?\d{2}(?!\d)")  # TR cep/sabit
BRACKET_TAG = re.compile(r"\[[^\]]*\]")
FOLD = str.maketrans({"ç": "c", "ğ": "g", "ı": "i", "İ": "i", "I": "i", "ö": "o", "ş": "s", "ü": "u",
                      "Ç": "c", "Ğ": "g", "Ö": "o", "Ş": "s", "Ü": "u"})
# Yalnız tam sözcük (ve kesme işaretli ek: "Patron'un"); "patronlar" gibi sözcükler bozulmaz.
FORBIDDEN_WORDS = re.compile(r"(?<![a-z0-9])(?:dogrulanmamis|dogrulanmis|patron)(?:['\u2019][a-z]*)?(?![a-z0-9])")
REDACTED = "[gizlendi]"
TASK_SUMMARY_TTL = timedelta(days=90)
KEEP_PER_EMPLOYEE, PRUNE_SLACK = 500, 50
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
SOURCE_PREFIX = re.compile(r"^\s*\[[A-Za-z0-9_ \-]{1,24}\]\s*")
WORD = re.compile(r"\w{3,}")


def clean(content: str) -> str:
    """Kontrol karakterlerini atar, boşlukları sadeleştirir, 1000 karaktere kısaltır."""
    text = CONTROL_CHARS.sub(" ", content)
    return re.sub(r"\s+", " ", text).strip()[:MAX_CONTENT]


def _entropy_tokens(content: str) -> list[str]:
    """32+ karakterlik harf+rakam karışık belirteçler ve 32+ onaltılık dizeler (UUID hariç)."""
    found = [m.group() for m in TOKEN.finditer(content)
             if re.search(r"[A-Za-z]", m.group()) and re.search(r"\d", m.group())]
    return found + [m.group() for m in HEX_TOKEN.finditer(content)]


def has_secret(content: str) -> bool:
    return SECRET_PATTERN.search(content) is not None or bool(_entropy_tokens(content))


def sanitize_model_content(content: str) -> str:
    """Model çıktısından türeyen hafıza metnini temizler: sahte etiket/doğrulama sözcükleri çıkarılır,
    e-posta, telefon ve yüksek entropili belirteçler "[gizlendi]" ile değiştirilir."""
    text = BRACKET_TAG.sub(" ", content).replace("[", " ").replace("]", " ")
    folded = text.translate(FOLD).lower()
    kept, last = [], 0
    for match in FORBIDDEN_WORDS.finditer(folded):  # katlama 1:1 olduğundan konumlar özgün metinle aynıdır
        kept.append(text[last:match.start()])
        last = match.end()
    text = " ".join([*kept, text[last:]])
    for token in sorted(set(_entropy_tokens(text)), key=len, reverse=True):
        text = text.replace(token, REDACTED)
    return PHONE.sub(REDACTED, EMAIL.sub(REDACTED, text))


def store(db: Session, *, company_id: int, employee_id: int, kind: str, content: str, source: str,
          source_ref: str | None = None, goal_id: int | None = None, work_item_id: int | None = None,
          verified: bool = False, consent_confirmed: bool = False,
          expires_at: datetime | None = None) -> AgentMemory | None:
    """Hafıza yazar; boş veya anahtar benzeri içerikte None döner (sessizce atlanır)."""
    if kind not in KINDS:
        raise ValueError("Geçersiz hafıza türü")
    text = clean(content)
    if not text or has_secret(text):
        return None
    row = AgentMemory(company_id=company_id, employee_id=employee_id, kind=kind, content=text, source=source[:24],
                      source_ref=source_ref, goal_id=goal_id, work_item_id=work_item_id, verified=verified,
                      consent_confirmed=consent_confirmed, expires_at=expires_at)
    db.add(row)
    db.flush()
    return row


def add_patron_memory(db: Session, actor: str, employee: Employee, kind: str, content: str,
                      consent_confirmed: bool = False) -> AgentMemory:
    """Patron iş kuralı/şirket/müşteri bilgisi ekler (doğrulanmış). Ajanlar çağıramaz."""
    require_human(actor, "memory:write")
    if kind not in PATRON_KINDS:
        raise ValueError("Patron yalnız iş kuralı, şirket bilgisi veya müşteri bilgisi ekleyebilir")
    if kind == "customer_fact" and not consent_confirmed:
        raise ValueError("Müşteri bilgisi için açık rıza onayı gerekir")
    text = clean(content)
    if not text:
        raise ValueError("Hafıza içeriği boş olamaz")
    if has_secret(text):
        raise ValueError("Hafızaya API anahtarı veya gizli bilgi yazılamaz")
    row = store(db, company_id=employee.company_id, employee_id=employee.id, kind=kind, content=text,
                source="PATRON", source_ref="patron", verified=True,
                consent_confirmed=kind == "customer_fact" and consent_confirmed)
    assert row is not None
    return row


def archive_memory(db: Session, actor: str, memory: AgentMemory) -> None:
    require_human(actor, "memory:write")
    memory.archived = True


def _live(now: datetime) -> list[ColumnElement[bool]]:
    return [AgentMemory.archived.is_(False), or_(AgentMemory.expires_at.is_(None), AgentMemory.expires_at > now)]


def prune_memories(db: Session, company_id: int, keep_per_employee: int = KEEP_PER_EMPLOYEE) -> int:
    """Çalışan başına sınırı aşan en eski doğrulanmamış kural-dışı hafızaları (görev özeti, rapor vb.) arşivler."""
    over = db.execute(
        select(AgentMemory.employee_id, func.count()).where(
            AgentMemory.company_id == company_id, AgentMemory.archived.is_(False))
        .group_by(AgentMemory.employee_id).having(func.count() > keep_per_employee)).tuples().all()
    archived = 0
    for employee_id, total in over:
        ids = list(db.scalars(
            select(AgentMemory.id).where(
                AgentMemory.employee_id == employee_id, AgentMemory.archived.is_(False),
                AgentMemory.kind.not_in(RULE_KINDS), AgentMemory.verified.is_(False))
            .order_by(AgentMemory.created_at, AgentMemory.id).limit(total - keep_per_employee)))
        if ids:
            db.execute(update(AgentMemory).where(AgentMemory.id.in_(ids)).values(archived=True))
            archived += len(ids)
    return archived


def store_task_summary(db: Session, item: WorkItem) -> AgentMemory | None:
    """Biten iş öğesi için tek bir doğrulanmamış görev özeti yazar ve bakım yapar."""
    if item.employee_id is None or not item.output:
        return None
    body = SOURCE_PREFIX.sub("", item.output)[:SUMMARY_OUTPUT_CHARS]
    row = store(db, company_id=item.company_id, employee_id=item.employee_id, kind="task_summary",
                content=sanitize_model_content(f"{item.title[:100]}: {body}"), source=item.output_source or "SYSTEM",
                source_ref=f"goal:{item.goal_id}/item:{item.id}", goal_id=item.goal_id, work_item_id=item.id,
                expires_at=datetime.now(UTC) + TASK_SUMMARY_TTL)  # müşteri verisi rızasız süresiz tutulmaz
    # Bakım her kayıtta değil, yalnız çalışanın özet sayısı sınırı 50 aşınca yapılır.
    count = db.scalar(select(func.count()).select_from(AgentMemory).where(
        AgentMemory.employee_id == item.employee_id, AgentMemory.kind == "task_summary",
        AgentMemory.archived.is_(False)))
    if int(count or 0) > KEEP_PER_EMPLOYEE + PRUNE_SLACK:
        prune_memories(db, item.company_id)
    return row


def apply_decision(db: Session, run: GoalRun, decision: str, note: str | None, atlas_id: int | None) -> None:
    """Patron kararı: onayda MOCK olmayan özetleri doğrular; notu Atlas stratejisi olarak kaydeder."""
    if decision == "approved":
        db.execute(update(AgentMemory).where(and_(
            AgentMemory.goal_id == run.goal_id, AgentMemory.kind == "task_summary",
            AgentMemory.source != "MOCK")).values(verified=True))
    text = (note or "").strip()
    if text and atlas_id is not None:
        goal = db.get_one(Goal, run.goal_id)
        kind = "strategy_success" if decision == "approved" else "strategy_failure"
        store(db, company_id=run.company_id, employee_id=atlas_id, kind=kind, source="PATRON", verified=True,
              content=f"Hedef: {goal.instruction[:200]} — Patron notu: {text}",
              source_ref=f"goal:{run.goal_id}", goal_id=run.goal_id)


def _tokens(text: str) -> set[str]:
    return set(WORD.findall(text.casefold()))


def render(row: AgentMemory) -> MemoryLine:
    """Etiketi yalnız kod belirler; içerik (model çıktısı olabilir) etiketten ayrı alandır."""
    if row.verified and (row.kind in PATRON_KINDS or (row.kind.startswith("strategy") and row.source == "PATRON")):
        return MemoryLine("[DOĞRULANMIŞ]", row.kind, row.content)
    if row.verified and row.kind == "task_summary":
        return MemoryLine(f"[PATRON ONAYLI GÖREV ÖZETİ · {row.source}]", row.kind, row.content)
    if row.source == "MOCK":
        return MemoryLine("[DOĞRULANMAMIŞ · MOCK] MOCK — doğrulanmamış taslak:", row.kind, row.content)
    return MemoryLine(f"[DOĞRULANMAMIŞ · {row.source}]", row.kind, row.content)


def relevant_memories(db: Session, employee_id: int, instruction: str, limit: int = MAX_MEMORIES,
                      max_chars: int = MAX_MEMORY_CHARS) -> tuple[MemoryLine, ...]:
    """Çalışan için en çok `limit` satır: doğrulanmış kural/bilgi önce, sonra anahtar kelime örtüşmesi ve yenilik."""
    rows = list(db.scalars(
        select(AgentMemory).where(
            AgentMemory.employee_id == employee_id, *_live(datetime.now(UTC)),
            or_(AgentMemory.kind != "customer_fact", AgentMemory.consent_confirmed.is_(True)))
        .order_by(AgentMemory.created_at.desc(), AgentMemory.id.desc()).limit(CANDIDATE_LIMIT)))
    words = _tokens(instruction)
    # Sıralama kararlıdır: aday listesi zaten yeniden eskiye; yalnız grup ve örtüşme önceliklendirilir.
    rows.sort(key=lambda row: (0 if row.verified and row.kind in RULE_KINDS else 1,
                               -len(words & _tokens(row.content))))
    lines: list[MemoryLine] = []
    used = 0
    for row in rows[:limit]:
        if max_chars - used < 40:
            break
        line = render(row)
        room = max_chars - used
        if len(line) > room:
            line = MemoryLine(line.label, line.kind, line.content[:max(0, room - len(line.label) - 1)])
        lines.append(line)
        used += len(line)
    return tuple(lines)


def atlas_rules(db: Session, atlas_id: int) -> list[str]:
    """Atlas planı için yalnız doğrulanmış iş kuralı ve şirket bilgileri."""
    rows = db.scalars(select(AgentMemory).where(
        AgentMemory.employee_id == atlas_id, AgentMemory.verified.is_(True), AgentMemory.kind.in_(RULE_KINDS),
        *_live(datetime.now(UTC))).order_by(AgentMemory.created_at.desc(), AgentMemory.id.desc())
        .limit(MAX_ATLAS_MEMORIES))
    return [row.content[:ATLAS_MEMORY_CHARS] for row in rows]
