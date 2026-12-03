"""Atlas orkestrasyonu ve kişiye özel görev yürütmesi.

Tüm yürütme mevcut PostgreSQL `tasks` kuyruğu üzerinden yapılır; böylece lease
kurtarma, deneme sınırı ve acil durdurma her ajan için geçerlidir. Sınır ve
bütçe kararları `lock_operations` danışma kilidi ve satır kilitleriyle atomiktir.
"""

import json
import logging
import dataclasses
import re
from datetime import UTC, datetime, timedelta
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from backend import department_data, tools
from backend.agent_provider import (
    AgentProvider, AgentRequest, AgentResult, HelpRequest, JsonProvider, JsonResult, MockAgentProvider, PlannedStep,
    Reservation, ReservingProvider, ToolRequest, mock_atlas_plan,
)
from backend.agents import effective_system_prompt, effective_tools, ensure_profiles, known_skills, require_human
from backend.models import (
    AgentMessage, AgentProfile, AgentRun, AuditEvent, DailyTokenBudget, Department, Employee, Goal, GoalRun, ProviderUsage, Task,
    ToolCall, WorkDependency, WorkItem,
)
from backend.llm_gateway import fit_text, fit_user_json, json_reject_reason, parse_preference
from backend.memory import apply_decision, atlas_rules, relevant_memories, store_task_summary
from backend.workflow import finish, lock_operations

logger = logging.getLogger("aisirket.workforce")

ORCHESTRATE, WORK, SYNTHESIZE, TOOL = "atlas_orchestrate", "agent_work", "atlas_synthesize", "tool_call"
KINDS = frozenset({ORCHESTRATE, WORK, SYNTHESIZE, TOOL})
ACTIVE_RUN = ("running", "needs_staffing")
TERMINAL_ITEM = ("done", "failed", "cancelled")
MAX_HELP_PER_ITEM = 2
MAX_TOOLS_PER_ITEM = 2
OPEN_TOOL = ("requested", "running")


INTERIM_MARK = "\n[ARA ÇIKTI: araç sonucu bekleniyor; nihai rapor takip öğesindedir]"


def log_event(event: str, **fields: int | str | None) -> None:
    logger.info(json.dumps({"event": event, **fields}, ensure_ascii=False))


# --- yardımcılar ----------------------------------------------------------------

def create_goal(db: Session, company_id: int, instruction: str, *, max_agent_calls: int = 12,
                max_messages: int = 40, token_budget: int = 60000, max_depth: int = 2,
                max_tool_calls: int = 6) -> Goal:
    goal = Goal(company_id=company_id, instruction=instruction)
    db.add(goal)
    db.flush()
    db.add(GoalRun(goal_id=goal.id, company_id=company_id, status="planning", max_agent_calls=max_agent_calls,
                   max_messages=max_messages, token_budget=token_budget, max_depth=max_depth,
                   max_tool_calls=max_tool_calls, agent_calls=0, message_count=0, tokens_reserved=0, tokens_used=0))
    db.add(Task(goal_id=goal.id, kind=ORCHESTRATE))
    db.add(AuditEvent(goal_id=goal.id, event="workforce_goal_created"))
    db.flush()
    return goal


def send_message(db: Session, run: GoalRun, kind: str, body: str, *, sender: int | None = None,
                 recipient: int | None = None, item_id: int | None = None) -> bool:
    """Mesaj sayacını atomik olarak artırır; sınır dolduysa mesaj yazılmaz."""
    allowed = db.execute(
        update(GoalRun).where(GoalRun.goal_id == run.goal_id, GoalRun.message_count < GoalRun.max_messages)
        .values(message_count=GoalRun.message_count + 1).returning(GoalRun.message_count)
    ).first()
    if allowed is None:
        log_event("message_limit_reached", goal_id=run.goal_id, kind=kind)
        return False
    db.add(AgentMessage(company_id=run.company_id, goal_id=run.goal_id, work_item_id=item_id,
                        sender_employee_id=sender, recipient_employee_id=recipient, kind=kind, body=body[:2000]))
    return True


def atlas_of(db: Session, company_id: int) -> Employee | None:
    return db.scalar(select(Employee).where(
        Employee.company_id == company_id, Employee.department_id.is_(None), Employee.manager_id.is_(None)
    ).order_by(Employee.id).limit(1))


def pick_employee(db: Session, company_id: int, department_id: int, skill: str) -> Employee | None:
    """Departmandaki etkin çalışanlardan beceriye en uygun ve en az yüklü olanı seçer.

    Pasif çalışanlar hiçbir zaman otomatik etkinleştirilmez.
    """
    candidates: list[tuple[Employee, list[str]]] = list(db.execute(
        select(Employee, AgentProfile.skills).join(AgentProfile, AgentProfile.employee_id == Employee.id)
        .where(Employee.company_id == company_id, Employee.department_id == department_id, Employee.active.is_(True))
        .order_by(Employee.number)
    ).tuples())
    if not candidates:
        return None
    load = dict(db.execute(
        select(WorkItem.employee_id, func.count()).where(
            WorkItem.employee_id.in_([row.id for row, _ in candidates]),
            WorkItem.status.in_(("blocked", "queued", "running")),
        ).group_by(WorkItem.employee_id)
    ).tuples().all())

    def rank(entry: tuple[Employee, list[str]]) -> tuple[int, int, str]:
        employee, skills = entry
        return (0 if skill in skills else 1, load.get(employee.id, 0), employee.number)

    return min(candidates, key=rank)[0]


def action_tools(db: Session, profile: AgentProfile) -> list[str]:
    """Çalışanın yazma/dış iletişim araçları (okuma araçları hariç)."""
    return [tool_id for tool_id in effective_tools(db, profile)
            if tool_id in tools.REGISTRY and tools.REGISTRY[tool_id].access != "read"]


def required_action_tool(instruction: str) -> str | None:
    """Talimat bir yazma/dış iletişim aracının kimliğini açıkça içeriyorsa o aracı döndürür."""
    return next((tool_id for tool_id, tool in tools.REGISTRY.items()
                 if tool.access != "read" and tool_id in instruction), None)


def reassign_for_tool(db: Session, company_id: int, employee: Employee, instruction: str) -> Employee:
    """Atanan çalışanda talimatın istediği yazma aracı yoksa, aynı şirkette o araca sahip etkin (en az yüklü)
    çalışana verir; yoksa mevcut atama korunur."""
    needed = required_action_tool(instruction)
    if needed is None:
        return employee
    candidates = list(db.execute(
        select(Employee, AgentProfile).join(AgentProfile, AgentProfile.employee_id == Employee.id)
        .where(Employee.company_id == company_id, Employee.active.is_(True)).order_by(Employee.number)).tuples())
    capable = [row for row, profile in candidates if needed in action_tools(db, profile)]
    if not capable or employee.id in {row.id for row in capable}:
        return employee
    load = dict(db.execute(
        select(WorkItem.employee_id, func.count()).where(
            WorkItem.employee_id.in_([row.id for row in capable]),
            WorkItem.status.in_(("blocked", "queued", "running"))).group_by(WorkItem.employee_id)).tuples().all())
    return min(capable, key=lambda row: (load.get(row.id, 0), row.number))


def assign(db: Session, run: GoalRun, item: WorkItem, atlas_id: int | None) -> None:
    employee = pick_employee(db, run.company_id, item.department_id, item.skill)
    if employee is not None:
        employee = reassign_for_tool(db, run.company_id, employee, item.instruction)
    if employee is None:
        item.status = "unstaffed"
        department = db.get_one(Department, item.department_id)
        send_message(db, run, "escalation",
                     f"'{item.title}' için {department.name} departmanında etkin çalışan yok. "
                     "Pasif çalışanlar otomatik etkinleştirilmez; patron kararı gerekiyor.",
                     sender=atlas_id, item_id=item.id)
        return
    item.employee_id = employee.id
    item.status = "blocked"
    send_message(db, run, "assignment", f"Görev atandı: {item.title}. {item.instruction}",
                 sender=atlas_id if item.parent_id is None else None, recipient=employee.id, item_id=item.id)


def dependencies(db: Session, item_id: int) -> list[WorkItem]:
    return list(db.scalars(select(WorkItem).join(WorkDependency, WorkDependency.depends_on_id == WorkItem.id)
                           .where(WorkDependency.work_item_id == item_id).order_by(WorkItem.id)))


def enqueue_ready(db: Session, run: GoalRun) -> None:
    """Bağımlılıkları tamamlanan atanmış işleri kuyruğa alır; başarısız bağımlılıkta iptal eder."""
    changed = True
    while changed:
        changed = False
        for item in db.scalars(select(WorkItem).where(WorkItem.goal_id == run.goal_id, WorkItem.status.in_(
            ("blocked", "unstaffed")
        )).order_by(WorkItem.id).with_for_update()):
            if item.status == "blocked" and db.scalar(select(func.count()).select_from(ToolCall).where(
                    ToolCall.follow_up_item_id == item.id, ToolCall.status.in_(OPEN_TOOL))):
                continue  # araç sonucu bekleniyor
            deps = dependencies(db, item.id)
            # Yardım yanıtları (parent_id dolu) isteğe bağlıdır: başarısız olurlarsa ana işi iptal etmez.
            core = [dep for dep in deps if dep.parent_id is None]
            if any(dep.status in ("failed", "cancelled") for dep in core):
                item.status = "cancelled"
                item.review_note = "Bağımlı görev tamamlanamadığı için yürütülmedi."
                item.completed_at = datetime.now(UTC)
                changed = True
            elif (item.status == "blocked" and all(dep.status == "done" for dep in core)
                  and all(dep.status in TERMINAL_ITEM for dep in deps)):
                task = Task(goal_id=run.goal_id, kind=WORK)
                db.add(task)
                db.flush()
                item.task_id = task.id
                item.status = "queued"
                # Devir anında bağımlılık sonuçları işi yapacak çalışana paylaşılır.
                for dep in deps:
                    if dep.status == "done" and dep.employee_id and dep.employee_id != item.employee_id:
                        send_message(db, run, "result", f"[{dep.output_source}] {dep.title} sonucu paylaşıldı.",
                                     sender=dep.employee_id, recipient=item.employee_id, item_id=dep.id)
                changed = True
    db.flush()


def maybe_synthesize(db: Session, run: GoalRun) -> None:
    if run.status not in ACTIVE_RUN:
        return
    open_items = db.scalar(select(func.count()).select_from(WorkItem).where(
        WorkItem.goal_id == run.goal_id, WorkItem.status.not_in(TERMINAL_ITEM)
    ))
    if open_items == 0:
        run.status = "synthesizing"
        db.add(Task(goal_id=run.goal_id, kind=SYNTHESIZE))
        db.flush()


def refresh_staffing_status(db: Session, run: GoalRun) -> None:
    unstaffed = db.scalar(select(func.count()).select_from(WorkItem).where(
        WorkItem.goal_id == run.goal_id, WorkItem.status == "unstaffed"
    ))
    if run.status in ACTIVE_RUN:
        run.status = "needs_staffing" if unstaffed else "running"


def _settle_atlas_unknown(db: Session, run: GoalRun) -> None:
    """Biten hedefin sonucu bilinmeyen Atlas (plan/sentez) çağrılarını tüketilmiş sayar; rezervasyon kalmaz."""
    for usage in db.scalars(select(ProviderUsage).join(Task, Task.id == ProviderUsage.task_id).where(
            Task.goal_id == run.goal_id, Task.kind.in_((ORCHESTRATE, SYNTHESIZE)), ProviderUsage.status == "attempted",
    ).with_for_update(of=ProviderUsage)):
        reserved = usage.reserved_tokens or 0
        run.tokens_reserved = max(0, run.tokens_reserved - reserved)
        run.tokens_used += reserved
        usage.status, usage.error_code = "transport_error", "unknown_result"


def reconcile(db: Session, goal_id: int) -> None:
    """Acil durdurma, iptal veya deneme sınırıyla biten görevleri hedefe ve iş öğelerine yansıtır."""
    run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update()
                    .execution_options(populate_existing=True))
    if run is None:
        return
    # Plan veya sentez görevi kalıcı olarak bittiyse hedef askıda kalmaz.
    if run.status in ("planning", "synthesizing"):
        kind = ORCHESTRATE if run.status == "planning" else SYNTHESIZE
        dead = db.scalar(select(Task.status).where(Task.goal_id == goal_id, Task.kind == kind,
                                                   Task.status.in_(("failed", "cancelled"))).limit(1))
        alive = db.scalar(select(func.count()).select_from(Task).where(
            Task.goal_id == goal_id, Task.kind == kind, Task.status.in_(("queued", "running", "done"))))
        if dead and not alive:
            run.status = "stopped" if dead == "cancelled" else "failed"
            log_event("goal_run_ended", goal_id=goal_id, status=run.status)
            _settle_atlas_unknown(db, run)
    tools_changed, tools_cancelled = _reconcile_tools(db, run)
    if tools_cancelled and run.status in ACTIVE_RUN:
        stop_run(db, run)  # iptal/acil durdurma insan kararıdır: hedef durdurulur
    rows = db.execute(select(WorkItem, Task.status).join(Task, Task.id == WorkItem.task_id).where(
        WorkItem.goal_id == goal_id, WorkItem.status.in_(("queued", "running")),
        Task.status.in_(("cancelled", "failed")),
    ).with_for_update(of=WorkItem)).all()
    if not rows:
        if tools_changed and run.status in ACTIVE_RUN:
            enqueue_ready(db, run)
            maybe_synthesize(db, run)
        db.flush()
        return
    for item, task_status in rows:
        item.status = "cancelled" if task_status == "cancelled" else "failed"
        item.review_note = "Acil durdurma veya deneme sınırı nedeniyle tamamlanmadı."
        item.completed_at = datetime.now(UTC)
    # Yalnız sonlanan iş öğelerinin bekleyen rezervasyonu serbest bırakılır; sonucu
    # bilinmeyen çağrı tüketilmiş sayılır.
    for attempt in db.scalars(select(AgentRun).where(
        AgentRun.work_item_id.in_([item.id for item, _ in rows]), AgentRun.status == "attempted"
    ).with_for_update()):
        settle_unknown(run, attempt)
    if any(task_status == "cancelled" for _, task_status in rows) and run.status in ACTIVE_RUN:
        # İptal ve acil durdurma insan kararıdır: hedef durdurulur, onaya gönderilmez.
        stop_run(db, run)
    else:
        enqueue_ready(db, run)
        maybe_synthesize(db, run)
    db.flush()


def _reconcile_tools(db: Session, run: GoalRun) -> tuple[bool, bool]:
    """Görevi iptal edilen veya deneme sınırında biten araç çağrılarını kapatır. (değişti, iptal var) döner."""
    rows = db.execute(select(ToolCall, Task.status).join(Task, Task.id == ToolCall.task_id).where(
        ToolCall.goal_id == run.goal_id, ToolCall.status.in_(OPEN_TOOL), Task.status.in_(("cancelled", "failed")),
    ).with_for_update(of=ToolCall)).all()
    for call, task_status in rows:
        code = "cancelled" if task_status == "cancelled" else "task_failed"
        call.status, call.error_code, call.result_summary = "failed", code, tools.reason(code)
        call.finished_at = datetime.now(UTC)
    return bool(rows), any(task_status == "cancelled" for _, task_status in rows)


def settle_unknown(run: GoalRun, attempt: AgentRun) -> None:
    run.tokens_reserved = max(0, run.tokens_reserved - attempt.reserved_tokens)
    run.tokens_used += attempt.reserved_tokens
    attempt.status = "unknown"


def stop_run(db: Session, run: GoalRun) -> None:
    run.status = "stopped"
    open_calls = select(ToolCall.task_id).where(ToolCall.goal_id == run.goal_id, ToolCall.status.in_(OPEN_TOOL),
                                                ToolCall.task_id.is_not(None))
    db.execute(update(Task).where(Task.id.in_(open_calls), Task.status == "queued").values(status="cancelled"))
    db.execute(update(ToolCall).where(ToolCall.goal_id == run.goal_id, ToolCall.status.in_(OPEN_TOOL)).values(
        status="failed", error_code="cancelled", result_summary=tools.reason("cancelled"),
        finished_at=datetime.now(UTC)))
    for item in db.scalars(select(WorkItem).where(WorkItem.goal_id == run.goal_id, WorkItem.status.in_(
        ("blocked", "unstaffed", "queued")
    )).with_for_update()):
        if item.task_id:
            db.execute(update(Task).where(Task.id == item.task_id, Task.status == "queued").values(status="cancelled"))
        item.status = "cancelled"
        item.review_note = "Hedef patron tarafından iptal edildi veya acil durdurma uygulandı."
        item.completed_at = datetime.now(UTC)
    log_event("goal_run_ended", goal_id=run.goal_id, status="stopped")


def sweep(engine: Engine, limit: int = 20) -> None:
    """Worker boştayken askıda kalabilecek hedefleri mutabakata alır (deneme sınırı, iptal)."""
    dead = ("failed", "cancelled")
    stuck_items = select(WorkItem.goal_id).join(Task, Task.id == WorkItem.task_id).where(
        WorkItem.status.in_(("queued", "running")), Task.status.in_(dead))
    stuck_steps = select(GoalRun.goal_id).join(Task, Task.goal_id == GoalRun.goal_id).where(
        ((GoalRun.status == "planning") & (Task.kind == ORCHESTRATE))
        | ((GoalRun.status == "synthesizing") & (Task.kind == SYNTHESIZE)),
        Task.status.in_(dead))
    stuck_tools = select(ToolCall.goal_id).join(Task, Task.id == ToolCall.task_id).where(
        ToolCall.status.in_(OPEN_TOOL), Task.status.in_(dead), ToolCall.goal_id.is_not(None))
    # Bekleyen alt işi olan ama hiçbir açık aracı kalmamış hedefler (ör. lease kaybında atılan sonuç).
    mine = ToolCall.follow_up_item_id == WorkItem.id
    stuck_follow_ups = select(WorkItem.goal_id).where(
        WorkItem.status == "blocked", select(ToolCall.id).where(mine).exists(),
        ~select(ToolCall.id).where(mine, ToolCall.status.in_(OPEN_TOOL)).exists())
    stuck = select(GoalRun.goal_id).where(
        GoalRun.goal_id.in_(stuck_items.union(stuck_steps, stuck_tools, stuck_follow_ups).subquery().select()))
    try:
        with Session(engine) as db:  # kilitsiz ön kontrol: yapılacak iş yoksa danışma kilidi alınmaz
            pending = db.scalar(stuck.limit(1)) is not None
        if pending:
            with Session(engine) as db, db.begin():
                lock_operations(db)
                for goal_id in db.scalars(stuck.order_by(GoalRun.goal_id).limit(limit)).all():
                    reconcile(db, goal_id)
                    run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update())
                    if run is not None and run.status in ACTIVE_RUN:
                        enqueue_ready(db, run)
                        maybe_synthesize(db, run)
    except Exception as error:  # tarama hatası worker'ı durdurmaz; ayrıntı loglanmaz
        log_event("sweep_failed", error=type(error).__name__)
    from backend import meetings  # döngüsel içe aktarmayı önler; ölü toplantı görevleri de mutabakata alınır
    meetings.sweep(engine, limit)


def locked_task(db: Session, task_id: int, attempt: int) -> Task | None:
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update()
                     .execution_options(populate_existing=True))
    now = datetime.now(UTC)
    if (task is None or task.status != "running" or task.attempts != attempt
            or task.lease_until is None or task.lease_until <= now):
        return None
    return task


# --- Atlas planlaması --------------------------------------------------------------

def plan(db: Session, task: Task, attempt: int, steps: list[PlannedStep] | None = None, source: str = "MOCK",
         note: str | None = None) -> None:
    """Planı oluşturur. `steps` verilmezse deterministik MOCK planlayıcı kullanılır."""
    goal = db.get_one(Goal, task.goal_id)
    run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal.id).with_for_update())
    if run is None or run.status != "planning":
        finish(db, task.id, attempt, "[WORKFORCE] Plan zaten oluşturulmuş; tekrar yapılmadı.")
        return
    ensure_profiles(db, goal.company_id)
    atlas = atlas_of(db, goal.company_id)
    departments = {row.name: row.id for row in db.scalars(
        select(Department).where(Department.company_id == goal.company_id))}
    if steps is None:
        steps = [step for step in mock_atlas_plan(goal.instruction) if step.department in departments]
    items: dict[str, WorkItem] = {}
    for step in steps:
        item = WorkItem(goal_id=goal.id, company_id=goal.company_id, step_key=step.key, skill=step.skill,
                        department_id=departments[step.department], title=step.title,
                        instruction=step.instruction, status="blocked", depth=0, verified=False,
                        review_status="pending")
        db.add(item)
        db.flush()
        for key in step.depends_on:
            if key in items:
                db.add(WorkDependency(work_item_id=item.id, depends_on_id=items[key].id))
        items[step.key] = item
    db.flush()
    run.status = "running"
    run.plan_source = source
    run.plan_note = note
    for item in items.values():
        assign(db, run, item, atlas.id if atlas else None)
    refresh_staffing_status(db, run)
    enqueue_ready(db, run)
    maybe_synthesize(db, run)
    summary = [{"key": key, "department": item.department_id, "employee": item.employee_id, "status": item.status}
               for key, item in items.items()]
    finish(db, task.id, attempt, f"[{source}] " + json.dumps({"steps": summary}, ensure_ascii=False)[:2100])
    log_event("atlas_planned", goal_id=goal.id, items=len(items), status=run.status)


# --- çalışan yürütmesi ----------------------------------------------------------------

def _employee_used_today(db: Session, employee_id: int) -> int:
    """Çalışanın bugünkü token kullanımı: ajan çağrıları ve AgentRun'sız Atlas çağrıları."""
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    runs = db.scalar(select(func.coalesce(func.sum(func.coalesce(AgentRun.total_tokens, AgentRun.reserved_tokens)), 0))
                     .where(AgentRun.employee_id == employee_id, AgentRun.created_at >= start, AgentRun.created_at < end))
    atlas = db.scalar(select(func.coalesce(func.sum(func.coalesce(ProviderUsage.total_tokens, ProviderUsage.reserved_tokens, 0)), 0))
                      .where(ProviderUsage.employee_id == employee_id, ProviderUsage.created_at >= start,
                             ProviderUsage.created_at < end))
    return int(runs or 0) + int(atlas or 0)


BUDGET_MISSING_NOTE = "Şirket günlük token bütçesi tanımlı değil; MOCK kullanıldı"


def company_token_budget_missing(db: Session, company_id: int) -> bool:
    """Şirket kapsamında günlük token bütçesi yok veya 0 ise True (Atlas/toplantılarla aynı MOCK davranışı)."""
    budget = db.get(DailyTokenBudget, (company_id, 0))
    return budget is None or budget.limit_tokens <= 0


RESERVATION_WAIT_SECONDS = 45


class TransientRefusal(str):
    """Çağrı gönderilmeden önceki geçici ret (devre kesici/kota/eşzamanlılık); görev yeniden kuyruğa alınır."""

    retry_at: datetime | None = None


def goal_call_cap(run: GoalRun, provider: object) -> int:
    """Çalışan ve toplantı çağrıları için hedef sınırı.

    Atlas planı uzak modelden geldiyse son çağrı Atlas özetine bırakılır (canlı hedef 16: çalışanlar
    15 çağrıyı tüketti, özet çağrılamadı). Sınır 3'ten küçükse ayrılmaz; aksi halde hiçbir çalışan çalışamaz.
    """
    keep = isinstance(provider, JsonProvider) and run.plan_source not in (None, "MOCK") and run.max_agent_calls >= 3
    return run.max_agent_calls - (1 if keep else 0)


def _reserve(db: Session, run: GoalRun, item: WorkItem, profile: AgentProfile, provider: AgentProvider,
             request: AgentRequest, task_id: int, attempt: int) -> tuple[Reservation | None, str | None]:
    """Çağrı ve token sınırlarını atomik olarak ayırır. (rezervasyon, hata nedeni) döner.

    Gerçek sağlayıcılarda seçim, kota, eşzamanlılık, devre kesici ve şirket bütçesi de
    burada, aynı `lock_operations` işleminde denetlenir.
    """
    if run.agent_calls >= goal_call_cap(run, provider):
        return None, "Hedefin ajan çağrısı sınırı doldu."
    previous = db.scalar(select(AgentRun).where(AgentRun.work_item_id == item.id, AgentRun.provider != "mock",
                                                AgentRun.status == "attempted").with_for_update().limit(1))
    if previous is not None:
        # Çifte çağrı yapılmaz; rezervasyon tüketilmiş sayılarak serbest bırakılır.
        settle_unknown(run, previous)
        return None, "Önceki gerçek çağrının sonucu bilinmiyor; çift çağrı engellendi, patron yeniden deneme kararı vermeli."
    if isinstance(provider, ReservingProvider):
        reservation = provider.select(db, request, run.company_id, task_id)
        if reservation.refusal:
            if reservation.transient:
                refusal = TransientRefusal(reservation.refusal)
                refusal.retry_at = reservation.retry_at
                return None, refusal
            return None, reservation.refusal
    else:
        reservation = Reservation(provider.name, provider.model, provider.reserve_tokens)
    reserve = reservation.tokens
    if run.tokens_used + run.tokens_reserved + reserve > run.token_budget:
        if run.tokens_reserved > 0 and run.tokens_used + reserve <= run.token_budget:
            # Yalnız diğer öğelerin rezervasyonu engelliyor: rezervasyon boşalınca sığar; çağrı yapılmadı, en çok 3 deneme.
            waiting = TransientRefusal("Hedefin token bütçesi yetersiz (diğer çağrıların rezervasyonu bekleniyor).")
            # Diğer çağrılar 20-60 sn sürer; 2/4 sn geri çekilme denemeleri boşa harcar.
            waiting.retry_at = datetime.now(UTC) + timedelta(seconds=RESERVATION_WAIT_SECONDS)
            return None, waiting
        return None, "Hedefin token bütçesi yetersiz."
    if reserve:
        if _employee_used_today(db, profile.employee_id) + reserve > profile.daily_token_limit:
            return None, "Çalışanın günlük token bütçesi yetersiz."
    run.agent_calls += 1
    run.tokens_reserved += reserve
    db.add(AgentRun(work_item_id=item.id, employee_id=profile.employee_id, attempt=attempt,
                    provider=reservation.provider, model=reservation.model, status="attempted", reserved_tokens=reserve))
    if isinstance(provider, ReservingProvider):
        provider.commit(db, reservation, task_id)
    return reservation, None


def _fail_item(db: Session, run: GoalRun, item: WorkItem, task: Task, attempt: int, reason: str) -> None:
    if isinstance(reason, TransientRefusal) and attempt < 3:
        # Çağrı gönderilmedi: öğeyi başarısız saymadan normal geri çekilmeyle yeniden dene (en çok 3 deneme).
        if finish(db, task.id, attempt, None) and reason.retry_at is not None:
            # Devre kesici açıksa 2/4 sn geri çekilme yerine kesicinin açılma anı beklenir (en çok 1 saat).
            now = datetime.now(UTC)
            task.available_at = max(task.available_at, min(reason.retry_at, now + timedelta(seconds=3600)))
        return
    if finish(db, task.id, attempt, f"[WORKFORCE] {reason}", terminal_failure=True):
        item.status = "failed"
        item.review_note = reason[:500]
        item.completed_at = datetime.now(UTC)
        send_message(db, run, "escalation", f"'{item.title}' yürütülemedi: {reason}",
                     sender=item.employee_id, item_id=item.id)
        enqueue_ready(db, run)
        maybe_synthesize(db, run)


def execute(engine: Engine, provider: AgentProvider, task_id: int, attempt: int) -> None:
    # A: kontroller ve atomik rezervasyon
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        if task is None:
            return
        reconcile(db, task.goal_id)
        item = db.scalar(select(WorkItem).where(WorkItem.task_id == task_id).with_for_update())
        if item is None:
            finish(db, task_id, attempt, "[WORKFORCE] İş öğesi bulunamadı.", terminal_failure=True)
            return
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == item.goal_id).with_for_update())
        assert run is not None
        employee = db.get(Employee, item.employee_id) if item.employee_id else None
        profile = db.get(AgentProfile, item.employee_id) if item.employee_id else None
        if run.status not in ACTIVE_RUN:
            _fail_item(db, run, item, task, attempt, "Hedef artık yürütülmüyor.")
            return
        if employee is None or profile is None or not employee.active:
            _fail_item(db, run, item, task, attempt, "Atanan çalışan etkin değil.")
            return
        department = db.get_one(Department, item.department_id)
        goal = db.get_one(Goal, item.goal_id)
        inputs = []
        for call in db.scalars(select(ToolCall).where(ToolCall.follow_up_item_id == item.id).order_by(ToolCall.id)):
            inputs.append(f"[ARAÇ {call.tool} · {call.status}] {call.result_summary or tools.reason('request_failed')}")
        for dep in dependencies(db, item.id):
            owner = db.get(Employee, dep.employee_id) if dep.employee_id else None
            inputs.append(f"[{dep.output_source or '?'}] {owner.name if owner else '?'} / {dep.title}: {dep.output or ''}")
        for child in db.scalars(select(WorkItem).where(WorkItem.parent_id == item.id, WorkItem.status == "done")):
            inputs.append(f"[{child.output_source or '?'}] Yardım yanıtı / {child.title}: {child.output or ''}")
        gathered = department_data.gather(db, employee, profile, item.skill)  # yalnız okur; kayıt rezervasyondan sonra
        request = AgentRequest(employee.name, employee.role, department.name, item.skill,
                               effective_system_prompt(profile, employee),
                               goal.instruction, item.instruction, tuple(inputs), profile.model_preference,
                               relevant_memories(db, employee.id, item.instruction),
                               _available_tools(db, run, item, profile), gathered.as_context())
        mock_note = False
        if isinstance(provider, ReservingProvider) and company_token_budget_missing(db, run.company_id):
            # Gerçek sağlayıcı kullanılabilir ama şirket bütçesi yok: Atlas ve toplantılar gibi MOCK'a düşülür.
            # Bütçe tanımlı ve tükenmişse bu dal çalışmaz; çağrı kapalı başarısız olur (reddedilir).
            provider, mock_note = MockAgentProvider(), True
        reservation, reason = _reserve(db, run, item, profile, provider, request, task_id, attempt)
        if reason or reservation is None:
            _fail_item(db, run, item, task, attempt, reason or "Rezervasyon yapılamadı.")
            return
        department_data.record(db, run.goal_id, item, employee, gathered)
        item.status = "running"
        reserved = reservation.tokens
        log_event("agent_started", goal_id=item.goal_id, item_id=item.id, employee_id=employee.id,
                  provider=reservation.provider)
    # B: model çağrısı (işlem dışında)
    try:
        result = (provider.run_reserved(request, reservation) if isinstance(provider, ReservingProvider)
                  else provider.run(request))
    except Exception:  # sağlayıcı hatası ayrıntısı loglanmaz
        result = AgentResult("error", "Sağlayıcı çağrısı tamamlanamadı.", reservation.provider.upper())
    if mock_note and result.status == "ok":
        head, _, tail = result.text.partition("\n")
        result = dataclasses.replace(result, text=f"{head}\n{BUDGET_MISSING_NOTE}.\n{tail}" if tail else f"{head}\n{BUDGET_MISSING_NOTE}.")
    # C: sonuç, muhasebe ve bağımlılıklar
    with Session(engine) as db, db.begin():
        lock_operations(db)
        item = db.scalar(select(WorkItem).where(WorkItem.task_id == task_id).with_for_update())
        assert item is not None
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == item.goal_id).with_for_update())
        assert run is not None
        record = db.scalar(select(AgentRun).where(AgentRun.work_item_id == item.id, AgentRun.attempt == attempt)
                           .with_for_update())
        ok = result.status == "ok" and bool(result.text.strip())
        if isinstance(provider, ReservingProvider):
            # Devre kesici ve ProviderUsage sonucu, çağrı sonucu kabul edilsin edilmesin kaydedilir.
            provider.settle(db, reservation, task_id)
        # Mutabakat bu denemeyi zaten "unknown" olarak muhasebeleştirdiyse tekrar sayılmaz.
        account = record is not None and record.status == "attempted"
        if not finish(db, task_id, attempt, fit_text(f"[{result.source}] {result.text}", 2200), terminal_failure=not ok):
            # Acil durdurma veya lease kaybı: geç gelen sonuç kabul edilmez.
            if account and record is not None:
                run.tokens_reserved = max(0, run.tokens_reserved - reserved)
                run.tokens_used += reserved if result.total_tokens is None else result.total_tokens
                record.status = "discarded"
                record.total_tokens = result.total_tokens
            reconcile(db, item.goal_id)
            log_event("agent_result_discarded", goal_id=item.goal_id, item_id=item.id)
            return
        if account:
            run.tokens_reserved = max(0, run.tokens_reserved - reserved)
            run.tokens_used += reserved if result.total_tokens is None else result.total_tokens
        if record is not None:
            record.status = "ok" if ok else "error"
            record.total_tokens = result.total_tokens
        item.status = "done" if ok else "failed"
        item.output = fit_text(result.text, 4000) if ok else None
        item.output_source = result.source
        item.review_note = None if ok else "Sağlayıcı çağrısı başarısız oldu."
        item.tokens_used = result.total_tokens
        item.completed_at = datetime.now(UTC)
        employee = db.get_one(Employee, item.employee_id)
        if ok:
            if item.parent_id:
                parent = db.get_one(WorkItem, item.parent_id)
                send_message(db, run, "result", f"[{result.source}] Yardım talebi yanıtlandı: {item.title}.",
                             sender=employee.id, recipient=parent.employee_id, item_id=item.id)
            send_message(db, run, "report", f"[{result.source}] {item.title} tamamlandı.",
                         sender=employee.id, recipient=employee.manager_id, item_id=item.id)
            request_help(db, run, item, result.help_requests)
            if request_tools(db, run, item, result.tool_requests) is not None:
                # Araç sonucu takip öğesinde gelecek: bu çıktı nihai rapor değil, ara çıktıdır.
                item.output = fit_text(result.text, 4000 - len(INTERIM_MARK)) + INTERIM_MARK
            store_task_summary(db, item)
        else:
            send_message(db, run, "escalation", f"'{item.title}' başarısız oldu.", sender=employee.id,
                         recipient=employee.manager_id, item_id=item.id)
        enqueue_ready(db, run)
        maybe_synthesize(db, run)
        log_event("agent_finished", goal_id=item.goal_id, item_id=item.id, status=item.status,
                  source=result.source)


# --- araç kullanımı (Faz 9) -----------------------------------------------------------------------

def _tool_calls_used(db: Session, goal_id: int) -> int:
    """Hedefin sınırına sayılan araç çağrıları; reddedilenler (yetkisiz/geçersiz/sınır) sayılmaz."""
    return int(db.scalar(select(func.count()).select_from(ToolCall).where(
        ToolCall.goal_id == goal_id, ToolCall.status != "denied", department_data.NOT_CONTEXT)) or 0)


def _available_tools(db: Session, run: GoalRun, item: WorkItem, profile: AgentProfile) -> tuple[dict[str, str], ...]:
    """Modele gösterilecek araçlar: çalışanın yetkili olduğu kayıtlı araçlar; sınır dolduysa boş."""
    if run.max_tool_calls <= 0 or _tool_calls_used(db, run.goal_id) >= run.max_tool_calls:
        return ()
    can_follow_up = item.depth + 1 <= run.max_depth
    allowed = {tool_id for tool_id in effective_tools(db, profile) if tool_id in tools.REGISTRY
               and (can_follow_up or tools.REGISTRY[tool_id].access == "external")}
    return tools.prompt_entries(allowed)


def _follow_up_item(db: Session, run: GoalRun, item: WorkItem) -> WorkItem:
    """Araç sonuçlarıyla görevi yeniden yürütecek, aynı çalışana ait alt iş (derinlik+1, `<anahtar>.t1`)."""
    note = ("\n\nBu görevi, girdilerdeki [ARAÇ ...] araç sonuçlarını kullanarak tamamla; araç verisi yoksa eksik "
            "entegrasyonu açıkça belirt, veri uydurma.")
    child = WorkItem(goal_id=run.goal_id, company_id=run.company_id, step_key=f"{item.step_key}.t1"[:40], skill=item.skill,
                     department_id=item.department_id, employee_id=item.employee_id, parent_id=item.id,
                     title=f"Araç sonucu: {item.title}"[:200], instruction=(item.instruction[:1000 - len(note)] + note),
                     status="blocked", depth=item.depth + 1, verified=False, review_status="pending")
    db.add(child)
    db.flush()
    # Bağımlı işler nihai (araç sonuçlu) çıktıyı da bekler; ilk taslak girdi olarak aktarılır.
    dependents = [row for row in db.scalars(select(WorkDependency.work_item_id).where(
        WorkDependency.depends_on_id == item.id, WorkDependency.work_item_id != child.id)).all()]
    db.add(WorkDependency(work_item_id=child.id, depends_on_id=item.id))
    for dependent_id in dependents:
        db.add(WorkDependency(work_item_id=dependent_id, depends_on_id=child.id))
    db.flush()
    return child


def request_tools(db: Session, run: GoalRun, item: WorkItem, requests: tuple[ToolRequest, ...]) -> WorkItem | None:
    """Ajanın araç isteklerini denetler: yetki, parametre, hedef sınırı, derinlik, onay ve entegrasyon durumu.

    Reddedilenler sabit nedenle `denied` olarak kaydedilir. `external` araçlar yalnız onay isteği oluşturur
    ve asla çalıştırılmaz. Okuma/yazma araçları `tool_call` görevi olarak kuyruğa girer; sonuç, aynı
    çalışanın alt işine girdi olur."""
    if not requests or item.employee_id is None:
        return None
    employee = db.get_one(Employee, item.employee_id)
    profile = db.get_one(AgentProfile, item.employee_id)
    allowed = set(effective_tools(db, profile))
    used = _tool_calls_used(db, run.goal_id)
    follow_up: WorkItem | None = None
    now = datetime.now(UTC)
    for request in requests[:MAX_TOOLS_PER_ITEM]:
        tool = tools.REGISTRY.get(request.tool)
        call = ToolCall(company_id=run.company_id, goal_id=run.goal_id, work_item_id=item.id, employee_id=employee.id,
                        tool=str(request.tool)[:40], access=tool.access if tool else "read", status="denied",
                        arguments=tools.sanitize_args(request.arguments), source="SYSTEM")
        parsed = None
        code: str | None = None
        if tool is None:
            code = "unknown_tool"
        elif tool.id not in allowed:
            code = "not_permitted"
        else:
            parsed, code = tools.check_args(tool, request.arguments)
            if parsed is None:
                pass
            elif used >= run.max_tool_calls:
                code = "limit_reached"
            elif tool.executes and item.depth + 1 > run.max_depth:
                code = "depth_limit"
            elif tool.id == "web.audit_site":
                code = tools.precheck_audit(db, run.company_id, parsed)  # kayıt yok/web adresi yok: iş kuyruğa girmez
            elif tool.id == "crm.draft_outreach":
                code = tools.precheck_outreach(db, run.company_id, parsed)  # iletişim yok/çıkış/tekrar: iş kuyruğa girmez
        if code is not None or tool is None:
            call.error_code, call.result_summary, call.finished_at = code, tools.reason(code or "unknown_tool"), now
            db.add(call)
            continue
        used += 1
        db.add(call)
        if tool.access == "external":
            call.status, call.result_summary = "awaiting_approval", tools.reason("awaiting_approval")
            db.flush()
            send_message(db, run, "escalation",
                         f"Patron onayı gerekiyor: {employee.name}, '{tool.title}' ({tool.id}) aracını kullanmak "
                         f"istiyor (araç çağrısı #{call.id}). Yürütme entegrasyonu henüz yok; onay yalnız kararı "
                         "kaydeder, hiçbir dış işlem yapılmaz.", sender=employee.id, item_id=item.id)
            continue
        if follow_up is None:
            follow_up = _follow_up_item(db, run, item)
        call.follow_up_item_id = follow_up.id
        if not tool.implemented or not tools.is_ready(tool):
            call.status, call.error_code, call.finished_at = "not_integrated", "not_integrated", now
            call.result_summary, call.source = tools.not_integrated_text(tool), tool.provider.upper()[:24]
            continue
        task = Task(goal_id=run.goal_id, kind=TOOL)
        db.add(task)
        db.flush()
        call.task_id, call.status = task.id, "requested"
    db.flush()
    return follow_up


def request_help(db: Session, run: GoalRun, item: WorkItem, requests: tuple[HelpRequest, ...]) -> None:
    """Başka departmandan yardım ister. Derinlik, sayı ve mesaj sınırlarıyla sınırlıdır."""
    for number, help_request in enumerate(requests[:MAX_HELP_PER_ITEM], 1):
        if item.depth + 1 > run.max_depth:
            send_message(db, run, "escalation", "Yardım talebi görev derinliği sınırı nedeniyle reddedildi.",
                         sender=item.employee_id, item_id=item.id)
            return
        department = db.scalar(select(Department).where(Department.company_id == run.company_id,
                                                         Department.name == help_request.department))
        if department is None:
            continue
        child = WorkItem(goal_id=run.goal_id, company_id=run.company_id, step_key=f"{item.step_key}.h{number}"[:40],
                         skill="review", department_id=department.id, parent_id=item.id,
                         title=f"Yardım: {help_request.question[:180]}", instruction=help_request.question[:1000],
                         status="blocked", depth=item.depth + 1, verified=False, review_status="pending")
        db.add(child)
        db.flush()
        if not send_message(db, run, "help_request", help_request.question, sender=item.employee_id, item_id=child.id):
            child.status = "cancelled"
            child.review_note = "Mesaj sınırı doldu."
            continue
        assign(db, run, child, None)
        if child.employee_id is None:
            continue  # personelsiz yardım ana işleri bekletmez
        # Yardım yanıtı, talep edenin çıktısını kullanacak işlere isteğe bağlı girdi olarak akar.
        for dependent_id in db.scalars(select(WorkDependency.work_item_id).where(
                WorkDependency.depends_on_id == item.id)).all():
            db.add(WorkDependency(work_item_id=dependent_id, depends_on_id=child.id))
    refresh_staffing_status(db, run)


# --- Atlas değerlendirmesi ve sentez -------------------------------------------------

def synthesize(db: Session, task: Task, attempt: int, summary: str | None = None) -> None:
    run = db.scalar(select(GoalRun).where(GoalRun.goal_id == task.goal_id).with_for_update())
    if run is None or run.status != "synthesizing":
        finish(db, task.id, attempt, "[WORKFORCE] Sentez gerekmiyor.")
        return
    goal = db.get_one(Goal, task.goal_id)
    atlas = atlas_of(db, goal.company_id)
    items = list(db.scalars(select(WorkItem).where(WorkItem.goal_id == goal.id).order_by(WorkItem.id).with_for_update()))
    names = {row.id: row.name for row in db.scalars(select(Employee).where(Employee.company_id == goal.company_id))}
    sources = {item.output_source for item in items if item.status == "done"}
    # Ara çıktı takibi, adı/anahtarı değil araç çağrısının takip öğesi bağıyla yapılır (step_key kesilebilir).
    follow_up_ids = set(db.scalars(select(ToolCall.follow_up_item_id).where(
        ToolCall.goal_id == goal.id, ToolCall.follow_up_item_id.is_not(None))))
    lines = [f"# Atlas sentezi · Hedef #{goal.id}", "", f"Hedef: {goal.instruction}", ""]
    if "MOCK" in sources or not sources:
        lines += ["**MOCK UYARISI:** Bu rapordaki çalışan çıktıları model çağrısı olmadan üretilmiş örnek "
                  "taslaklardır. Gerçek müşteri araştırması yapılmamıştır ve veriler doğrulanmamıştır.", ""]
    issues = []
    for item in items:
        owner = names.get(item.employee_id or -1, "atanmadı")
        if item.status == "done" and item.output and item.output_source:
            item.review_status = "accepted"
            item.review_note = "Atlas: biçim ve kaynak etiketi uygun; içerik doğrulanmadı."
        elif item.status == "done":
            item.review_status = "needs_revision"
            item.review_note = "Atlas: çıktı boş veya kaynak etiketi eksik."
            issues.append(f"{item.title} ({owner}): çıktı eksik")
        else:
            item.review_status = "rejected"
            item.review_note = item.review_note or "Atlas: görev tamamlanmadı."
            issues.append(f"{item.title} ({owner}): {item.status}")
        interim = bool(item.output and item.output.endswith(INTERIM_MARK))
        lines.append(f"## {item.title} — {owner} [{item.output_source or 'çıktı yok'}]" + (" · ARA ÇIKTI" if interim else ""))
        if interim and any(row.parent_id == item.id and row.id in follow_up_ids and row.status == "done"
                           for row in items):
            lines.append("Ara çıktı; araç sonucu geldi, nihai rapor aşağıdaki 'Araç sonucu' öğesindedir.")
        else:
            lines.append(fit_text(item.output or item.review_note or "", 900))
        lines.append("")
    lines.append("## Eksik veya hatalı işler")
    lines += [f"- {issue}" for issue in issues] or ["- Yok"]
    pending_tools = db.scalar(select(func.count()).select_from(ToolCall).where(
        ToolCall.goal_id == goal.id, ToolCall.status == "awaiting_approval")) or 0
    lines += ["", "## Patron onayı gerektirenler",
              "- Müşteriyle iletişim, teklif gönderimi, reklam veya satın alma yapılmadı; hepsi onay bekler.",
              *([f"- Onay bekleyen harici araç isteği: {pending_tools} (yürütme entegrasyonu yok; yalnız karar kaydedilir)."]
                if pending_tools else []),
              "- Gerçek veri kaynakları (SerpAPI, CRM, web tarama) bağlandıktan sonra çalışma yeniden yürütülmeli."]
    report = "\n".join(lines)
    if summary:
        # Deterministik inceleme esastır; yönetici özeti kesilmeden sona eklenir.
        report = report[:8000 - len(summary) - 2] + "\n\n" + summary
    run.final_report = report[:8000]
    run.status = "awaiting_approval"
    send_message(db, run, "report", f"Hedef #{goal.id} sentezi patron onayına sunuldu.",
                 sender=atlas.id if atlas else None)
    finish(db, task.id, attempt, "[WORKFORCE] Sentez patron onayına sunuldu.")
    log_event("atlas_synthesized", goal_id=goal.id, issues=len(issues))


# --- LLM tabanlı Atlas planı ve özeti (üç aşamalı: rezervasyon / işlem dışı çağrı / sonuç) ------

ATLAS_INACTIVE_NOTE = "Atlas pasif; patron etkinleştirmeli"
# Plan: en çok 8 adım × 1000 karakter talimat; Türkçe JSON 2500 tokena sığmıyordu (canlı hedef 7: output_truncated).
# Özet: 1500 + 10×300 karakter Türkçe JSON 2000 tokena sığmadı (canlı hedef 15: output_truncated).
PLAN_OUTPUT_TOKENS, SUMMARY_OUTPUT_TOKENS = 5000, 4000
MAX_PLAN_STEPS = 8
REASON_REFUSED = "Sağlayıcı, kota veya hedef sınırları çağrıya izin vermedi; MOCK plan kullanıldı."
REASON_FAILED = "LLM çağrısı başarısız oldu; MOCK plan kullanıldı."
REASON_INVALID = "LLM yanıtı şemayı karşılamadı; MOCK plan kullanıldı."
REASON_UNKNOWN = "Önceki LLM çağrısının sonucu bilinmiyor; çift çağrı engellendi, MOCK plan kullanıldı."
REASON_DISCARDED = "Önceki deneme sonucu süre aşımı nedeniyle atıldı; çift çağrı engellendi, MOCK plan kullanıldı."
SUMMARY_REFUSED = "Sınırlar çağrıya izin vermedi; özet eklenmedi."
SUMMARY_FAILED = "LLM çağrısı başarısız oldu; özet eklenmedi."
SUMMARY_INVALID = "LLM yanıtı şemayı karşılamadı; özet eklenmedi."
SUMMARY_UNKNOWN = "Önceki LLM çağrısının sonucu bilinmiyor; çift çağrı engellendi, özet eklenmedi."
SUMMARY_DISCARDED = "Önceki deneme sonucu süre aşımı nedeniyle atıldı; çift çağrı engellendi, özet eklenmedi."
PLAN_RULES = (
    "Sen Atlas'sın, bir şirketin genel müdürüsün. Patronun hedefini departmanlara dağıtılacak adımlara böl. "
    "Türkçe ve yalnızca JSON ile yanıtla. Şema: "
    '{"steps": [{"key": "küçük_harf_rakam_altçizgi (1-30)", "department": "listedeki tam departman adı", '
    '"skill": "izin verilen beceri adı", "title": "en çok 200 karakter", "instruction": "en çok 1000 karakter", '
    '"depends_on": ["yalnız önceki adımların key değerleri"]}], "notes": "en çok 500 karakter"}. '
    "En az 1, en çok 8 adım üret (fazlası reddedilir); title ve instruction kısa tutulmalı, sınırı aşan metin kesilir. Bilgi uydurma, harici işlem (mesaj, satın alma, reklam, başvuru) önerme; "
    "araç çağırma. Yalnızca verilen departman ve becerileri kullan. Çalışanların 'tools' alanı yazma/dış iletişim "
    "araçlarını gösterir; araç gerektiren adımı (ör. crm.draft_outreach) yalnız o araca sahip çalışanın departmanına "
    "ver ve talimatta aracın kimliğini yaz; taslak adımını gereksiz bağımlılık zincirine sokma, yalnız gerçekten "
    "ihtiyaç duyduğu önceki adıma bağla."
)
SUMMARY_RULES = (
    "Sen Atlas'sın. Çalışan çıktılarından patron için kısa bir yönetici özeti yaz. Türkçe ve yalnızca JSON ile yanıtla. "
    'Şema: {"summary": "en çok 1500 karakter", "risks": ["en çok 5 madde"], "approval_items": ["en çok 5 madde"]}. '
    "Yalnızca verilen çıktıları kullan; bilgi uydurma; harici işlem yapıldığını iddia etme."
)


class PlanStepModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(pattern=r"^[a-z0-9_]{1,30}$")
    department: str = Field(min_length=1, max_length=120)
    skill: str = Field(min_length=1, max_length=60)
    title: str = Field(min_length=1, max_length=200)
    instruction: str = Field(min_length=1, max_length=1000)
    depends_on: list[str] = Field(default_factory=list, max_length=MAX_PLAN_STEPS)


class PlanModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    steps: list[PlanStepModel] = Field(min_length=1, max_length=MAX_PLAN_STEPS)
    notes: str = Field(default="", max_length=500)


class SummaryModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1, max_length=1500, pattern=r"\S")
    risks: list[Annotated[str, Field(max_length=300)]] = Field(default_factory=list, max_length=5)
    approval_items: list[Annotated[str, Field(max_length=300)]] = Field(default_factory=list, max_length=5)


PLAN_TEXT_LIMITS = {"title": 200, "instruction": 1000}
PLAN_NOTES_LIMIT = 500
PLAN_ERR_JSON = "plan: json geçersiz"
PLAN_ERR_EXTRA = "plan: bilinmeyen alan"
PLAN_ERR_TOO_MANY = f"plan: adım sayısı {MAX_PLAN_STEPS}'i aşıyor"
PLAN_ERR_EMPTY = "plan: adım yok"
PLAN_ERR_KEY = "plan: adım anahtarı geçersiz"
PLAN_ERR_DEPS_COUNT = "plan: bağımlılık sayısı aşıyor"
PLAN_ERR_SCHEMA = "plan: şema geçersiz"
PLAN_ERR_DUP_KEY = "plan: tekrar eden adım anahtarı"
PLAN_ERR_DEPARTMENT = "plan: bilinmeyen departman"
PLAN_ERR_SKILL = "plan: bilinmeyen beceri"
PLAN_ERR_DEPENDENCY = "plan: bağımlılık döngüsü veya ileri/bilinmeyen adım"


def _shorten_plan_texts(data: object) -> None:
    """Anlamı bozmayan uzunluk aşımlarını (başlık, talimat, not) kelime sınırında kısaltır; yapıya dokunmaz."""
    if not isinstance(data, dict):
        return
    if isinstance(data.get("notes"), str):
        data["notes"] = fit_text(data["notes"], PLAN_NOTES_LIMIT)
    steps = data.get("steps")
    if isinstance(steps, list):
        for entry in steps:
            if isinstance(entry, dict):
                for field, limit in PLAN_TEXT_LIMITS.items():
                    if isinstance(entry.get(field), str):
                        entry[field] = fit_text(entry[field], limit)


def _plan_schema_code(error: ValidationError) -> str:
    """Pydantic hatasını sabit, model metni içermeyen bir nedene çevirir (yalnız ilk hata)."""
    first = error.errors()[0]
    loc, kind = first.get("loc") or (), str(first.get("type"))
    if kind == "extra_forbidden":
        return PLAN_ERR_EXTRA
    if loc == ("steps",):
        return PLAN_ERR_TOO_MANY if kind == "too_long" else PLAN_ERR_EMPTY if kind == "too_short" else PLAN_ERR_SCHEMA
    if len(loc) >= 3 and loc[2] == "key":
        return PLAN_ERR_KEY
    if len(loc) >= 3 and loc[2] == "depends_on" and kind == "too_long":
        return PLAN_ERR_DEPS_COUNT
    return PLAN_ERR_SCHEMA


def validate_plan(text: str, departments: set[str]) -> tuple[list[PlannedStep] | None, str | None]:
    """Doğrulama: (adımlar, None) veya (None, sabit ret nedeni). Başlık/talimat/not uzunluk aşımı kısaltılarak kabul
    edilir; adım sayısı, anahtar, departman, beceri ve bağımlılık hataları reddedilir (adım kırpmak iş kapsamını
    sessizce değiştirirdi)."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return None, PLAN_ERR_JSON
    if not isinstance(data, dict):
        return None, PLAN_ERR_JSON
    _shorten_plan_texts(data)
    try:
        parsed = PlanModel.model_validate(data)
    except ValidationError as error:
        return None, _plan_schema_code(error)
    skills, seen, steps = known_skills(), set[str](), []
    for step in parsed.steps:
        if step.key in seen:
            return None, PLAN_ERR_DUP_KEY
        if step.department not in departments:
            return None, PLAN_ERR_DEPARTMENT
        if step.skill not in skills:
            return None, PLAN_ERR_SKILL
        if len(set(step.depends_on)) != len(step.depends_on) or not set(step.depends_on) <= seen:
            return None, PLAN_ERR_DEPENDENCY  # ileri/döngüsel/bilinmeyen bağımlılık
        seen.add(step.key)
        steps.append(PlannedStep(step.key, step.department, step.skill, step.title, step.instruction,
                                 tuple(step.depends_on)))
    return steps, None


def _reserve_json(db: Session, run: GoalRun, provider: JsonProvider, task_id: int, atlas: Employee | None,
                  profile: AgentProfile | None, system: str, user: str, output_tokens: int,
                  refused: str, unknown: str, discarded: str) -> tuple[Reservation | None, str | None]:
    """Atlas çağrısı için sınırları atomik ayırır; (rezervasyon, sabit neden) döner."""
    previous = db.get(ProviderUsage, task_id, with_for_update=True)
    if previous is not None:
        if previous.status == "attempted":
            # Çökmüş çağrı: rezervasyon tüketilmiş sayılır, tekrar çağrılmaz.
            reserved = previous.reserved_tokens or 0
            run.tokens_reserved = max(0, run.tokens_reserved - reserved)
            run.tokens_used += reserved
            previous.status, previous.error_code = "transport_error", "unknown_result"
            return None, unknown
        # Sonucu zaten kaydedilmiş (ör. lease kaybında atılmış) çağrı: tekrar çağrılmaz.
        return None, unknown if previous.error_code == "unknown_result" else discarded
    if atlas is None or profile is None or run.agent_calls >= run.max_agent_calls:
        return None, refused
    reservation = provider.reserve_json(db, run.company_id, system, user, output_tokens, profile.model_preference)
    if (reservation.refusal or run.tokens_used + run.tokens_reserved + reservation.tokens > run.token_budget
            or _employee_used_today(db, atlas.id) + reservation.tokens > profile.daily_token_limit):
        return None, refused
    run.agent_calls += 1
    run.tokens_reserved += reservation.tokens
    provider.commit(db, reservation, task_id, atlas.id)
    return reservation, None


def _call_json(provider: JsonProvider, reservation: Reservation, system: str, user: str, tokens: int) -> JsonResult:
    try:
        return provider.call_json(reservation, system, user, tokens)
    except Exception:  # sağlayıcı hatası ayrıntısı loglanmaz
        return JsonResult("error", None, None, reservation.provider.upper())


def _settle_json(db: Session, run: GoalRun, provider: JsonProvider, reservation: Reservation, task_id: int,
                 result: JsonResult) -> None:
    usage = db.get(ProviderUsage, task_id, with_for_update=True)
    account = usage is not None and usage.status == "attempted"
    provider.settle(db, reservation, task_id)
    if account:
        run.tokens_reserved = max(0, run.tokens_reserved - reservation.tokens)
        run.tokens_used += reservation.tokens if result.total_tokens is None else result.total_tokens


def plan_prompt(db: Session, goal: Goal) -> tuple[str, str]:
    departments = list(db.scalars(select(Department).where(Department.company_id == goal.company_id)
                                  .order_by(Department.id)))
    staff: dict[int, list[dict[str, object]]] = {}
    for employee, profile in db.execute(
        select(Employee, AgentProfile).join(AgentProfile, AgentProfile.employee_id == Employee.id)
        .where(Employee.company_id == goal.company_id, Employee.active.is_(True), Employee.department_id.is_not(None))
        .order_by(Employee.number)
    ).tuples():
        assert employee.department_id is not None
        staff.setdefault(employee.department_id, []).append(
            {"name": employee.name, "role": employee.role, "skills": list(profile.skills),
             "tools": action_tools(db, profile)})
    payload: dict[str, object] = {
        "goal": goal.instruction[:2000],
        "departments": [{"name": row.name, "active_employees": staff.get(row.id, [])} for row in departments],
        "allowed_skills": sorted(known_skills()), "max_steps": MAX_PLAN_STEPS,
    }
    atlas = atlas_of(db, goal.company_id)
    rules = atlas_rules(db, atlas.id) if atlas else []
    if rules:  # yalnız patron tarafından doğrulanmış iş kuralları ve şirket bilgileri
        payload["memories"] = rules
    # 12.000 bayt sınırı: önce hafıza, sonra çalışan listeleri, en son beceri/departman listesi; hedef metni korunur.
    user = fit_user_json(payload, (("memories", "tail"), ("departments", "nested:active_employees"),
                                   ("departments", "tail")), ("goal",))
    return PLAN_RULES, user


def plan_task(engine: Engine, provider: AgentProvider, task_id: int, attempt: int) -> None:
    llm = provider if isinstance(provider, JsonProvider) else None
    # A: kontroller ve atomik rezervasyon (kilit altında; model çağrısı yok)
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        if task is None:
            return
        reconcile(db, task.goal_id)
        goal = db.get_one(Goal, task.goal_id)
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal.id).with_for_update())
        if run is not None and run.status == "planning":
            chair = atlas_of(db, goal.company_id)
            if chair is not None and not chair.active:
                # Pasif Atlas planlayamaz (toplantılarla tutarlı): sağlayıcı çağrılmaz, hedef başarısız olur.
                run.status, run.plan_note = "failed", ATLAS_INACTIVE_NOTE
                send_message(db, run, "escalation", f"Hedef planlanamadı: {ATLAS_INACTIVE_NOTE}.", sender=chair.id)
                finish(db, task.id, attempt, f"[WORKFORCE] {ATLAS_INACTIVE_NOTE}; plan oluşturulmadı.", terminal_failure=True)
                log_event("goal_run_ended", goal_id=goal.id, status="failed")
                return
        if llm is None or run is None or run.status != "planning":
            plan(db, task, attempt)
            return
        ensure_profiles(db, goal.company_id)
        atlas = atlas_of(db, goal.company_id)
        profile = db.get(AgentProfile, atlas.id) if atlas else None
        system, user = plan_prompt(db, goal)
        reservation, note = _reserve_json(db, run, llm, task_id, atlas, profile, system, user, PLAN_OUTPUT_TOKENS,
                                          REASON_REFUSED, REASON_UNKNOWN, REASON_DISCARDED)
        if reservation is None:
            plan(db, task, attempt, note=note)
            return
        goal_id = goal.id
        departments = set(db.scalars(select(Department.name).where(Department.company_id == goal.company_id)))
    # B: model çağrısı (işlem dışında)
    result = _call_json(llm, reservation, system, user, PLAN_OUTPUT_TOKENS)
    steps, reject = validate_plan(result.text, departments) if result.status == "ok" and result.text else (None, None)
    if result.status == "ok" and steps is None:
        reject = reject or PLAN_ERR_JSON  # boş metin
        llm.mark_invalid(reservation, reject)
    # C: sonuç, muhasebe ve öğeler
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update())
        assert run is not None
        _settle_json(db, run, llm, reservation, task_id, result)
        if task is None or run.status != "planning":
            # Acil durdurma veya lease kaybı: geç gelen plan kabul edilmez.
            reconcile(db, goal_id)
            log_event("plan_result_discarded", goal_id=goal_id)
            return
        if steps is not None:
            plan(db, task, attempt, steps, result.source, None)
        else:
            plan(db, task, attempt, note=REASON_FAILED if result.status != "ok"
                 else f"{REASON_INVALID} Neden: {reject}.")


def summary_prompt(db: Session, goal: Goal) -> tuple[str, str]:
    names = {row.id: row.name for row in db.scalars(select(Employee).where(Employee.company_id == goal.company_id))}
    items = db.scalars(select(WorkItem).where(WorkItem.goal_id == goal.id).order_by(WorkItem.id))
    def entry(item: WorkItem) -> dict[str, object]:
        # Ara çıktı işareti ayrı alanda taşınır; metin kesmesi işareti bozamaz.
        output = item.output or ""
        interim = output.endswith(INTERIM_MARK)
        if interim:
            output = output[:-len(INTERIM_MARK)]
        return {"title": item.title, "employee": names.get(item.employee_id or -1, "atanmadı"),
                "status": item.status, "source": item.output_source, "output": fit_text(output, 600),
                "interim": interim}

    user = fit_user_json({
        "goal": goal.instruction[:2000],
        "items": [entry(item) for item in items][:20],
    }, (("items", "chars:output"), ("items", "tail")), ("goal",))
    return SUMMARY_RULES, user


def neutralise(text: str, limit: int) -> str:
    """Model metnini tek satıra indirir ve markdown başlık/vurgu işaretlerini etkisizleştirir."""
    flat = " ".join(text.split()).lstrip("#>-+= ").strip()
    flat = re.sub(r"([\\*_`~\[\]>|#])", r"\\\1", flat)
    return flat[:limit]


def format_summary(parsed: SummaryModel, source: str) -> str:
    # Başlık yalnız kodun ürettiği satırdır; model metni başlık/bölüm taklit edemez.
    lines = [f"## Atlas yönetici özeti [{source}]", neutralise(parsed.summary, 1500)]
    if parsed.risks:
        lines += ["Riskler:"] + [f"- {neutralise(item, 300)}" for item in parsed.risks]
    if parsed.approval_items:
        lines += ["Patron onayı gerekenler:"] + [f"- {neutralise(item, 300)}" for item in parsed.approval_items]
    return "\n".join(lines)


def synthesize_task(engine: Engine, provider: AgentProvider, task_id: int, attempt: int) -> None:
    llm = provider if isinstance(provider, JsonProvider) else None
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        if task is None:
            return
        reconcile(db, task.goal_id)
        goal = db.get_one(Goal, task.goal_id)
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal.id).with_for_update())
        atlas = atlas_of(db, goal.company_id)
        if llm is None or run is None or run.status != "synthesizing" or (atlas is not None and not atlas.active):
            synthesize(db, task, attempt)  # pasif Atlas sağlayıcı çağırmaz; yalnız deterministik sentez
            return
        profile = db.get(AgentProfile, atlas.id) if atlas else None
        system, user = summary_prompt(db, goal)
        reservation, note = _reserve_json(db, run, llm, task_id, atlas, profile, system, user, SUMMARY_OUTPUT_TOKENS,
                                          SUMMARY_REFUSED, SUMMARY_UNKNOWN, SUMMARY_DISCARDED)
        if reservation is None:
            synthesize(db, task, attempt, f"## Atlas yönetici özeti\n- {note}")
            return
        goal_id = goal.id
    result = _call_json(llm, reservation, system, user, SUMMARY_OUTPUT_TOKENS)
    parsed = None
    summary_reject = None
    if result.status == "ok" and result.text:
        try:
            parsed = SummaryModel.model_validate_json(result.text)
        except ValidationError as error:
            summary_reject = json_reject_reason("özet", error)
            llm.mark_invalid(reservation, summary_reject)
    elif result.status == "ok":
        summary_reject = "özet: json geçersiz"  # boş metin
        llm.mark_invalid(reservation, summary_reject)
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update())
        assert run is not None
        _settle_json(db, run, llm, reservation, task_id, result)
        if task is None or run.status != "synthesizing":
            reconcile(db, goal_id)
            log_event("synthesis_result_discarded", goal_id=goal_id)
            return
        if parsed is not None:
            synthesize(db, task, attempt, format_summary(parsed, result.source))
        else:
            reason = SUMMARY_FAILED if result.status != "ok" else f"{SUMMARY_INVALID} Neden: {summary_reject}."
            synthesize(db, task, attempt, f"## Atlas yönetici özeti\n- {reason}")



def _conclude_tool(db: Session, run: GoalRun, task: Task, attempt: int, call: ToolCall, status: str, summary: str,
                   source: str, error_code: str | None) -> None:
    """Araç çağrısını sonuçlandırır, görevi kapatır ve araç sonucunu bekleyen alt işi serbest bırakır."""
    call.status, call.result_summary, call.source = status, summary[:tools.MAX_SUMMARY], source[:24]
    call.error_code, call.finished_at = error_code, datetime.now(UTC)
    finish(db, task.id, attempt, f"[ARAÇ {call.tool}] {status}")
    if run.status in ACTIVE_RUN:
        enqueue_ready(db, run)
        maybe_synthesize(db, run)
    log_event("tool_finished", goal_id=call.goal_id, tool=call.tool, status=status, error=error_code)


def tool_task(engine: Engine, task_id: int, attempt: int) -> None:
    """Okuma/yazma aracı: A kilit+rezervasyon (yetki, kota) / B işlem dışı çağrı / C kilit+kayıt."""
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        if task is None:
            return
        reconcile(db, task.goal_id)
        call = db.scalar(select(ToolCall).where(ToolCall.task_id == task_id).with_for_update())
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == task.goal_id).with_for_update())
        if call is None or run is None:
            finish(db, task_id, attempt, "[ARAÇ] Araç kaydı bulunamadı.", terminal_failure=True)
            return
        if call.status != "requested":
            # Çökme sonrası yeniden deneme: sonucu bilinmeyen çağrı tekrar yapılmaz (çift çağrı/çift kota yok).
            if call.status == "running":
                _conclude_tool(db, run, task, attempt, call, "failed", tools.reason("unknown_result"), "SYSTEM",
                               "unknown_result")
            else:
                finish(db, task_id, attempt, f"[ARAÇ {call.tool}] {call.status}")
                if run.status in ACTIVE_RUN:  # sonucu atılmış/kapanmış çağrının bekleyen alt işi serbest kalır
                    enqueue_ready(db, run)
                    maybe_synthesize(db, run)
            return
        tool = tools.REGISTRY.get(call.tool)
        employee = db.get(Employee, call.employee_id)
        profile = db.get(AgentProfile, call.employee_id)
        if run.status not in ACTIVE_RUN:
            return _conclude_tool(db, run, task, attempt, call, "failed", tools.reason("goal_inactive"), "SYSTEM",
                                  "goal_inactive")
        if employee is None or profile is None or not employee.active:
            return _conclude_tool(db, run, task, attempt, call, "failed", tools.reason("employee_inactive"), "SYSTEM",
                                  "employee_inactive")
        parsed, parse_error = tools.check_args(tool, call.arguments) if tool else (None, "unknown_tool")
        if tool is None or tool.id not in effective_tools(db, profile) or not tool.executes:
            return _conclude_tool(db, run, task, attempt, call, "denied", tools.reason("not_permitted"), "SYSTEM",
                                  "not_permitted")
        if parsed is None:
            return _conclude_tool(db, run, task, attempt, call, "denied", tools.reason(parse_error or "invalid_arguments"),
                                  "SYSTEM", parse_error or "invalid_arguments")
        if not tools.is_ready(tool):
            return _conclude_tool(db, run, task, attempt, call, "not_integrated", tools.not_integrated_text(tool),
                                  tool.provider.upper(), "not_integrated")
        if tool.provider in tools.ENV_NAMES and not tools.reserve_quota(db, tool.provider):
            return _conclude_tool(db, run, task, attempt, call, "denied", tools.reason("quota_exhausted"),
                                  tool.provider.upper(), "quota_exhausted")
        correction = tools.correction_prefix(tool, call.arguments)  # düzeltilen parametre ajana/patrona görünür
        prepared = tools.prepare(db, run.company_id, tool, parsed)
        if prepared is not None and not prepared.ok:
            return _conclude_tool(db, run, task, attempt, call, "failed", tools.reason(prepared.error_code or "request_failed"),
                                  tool.provider.upper(), prepared.error_code)
        call.status = "running"
        ctx = tools.Context(run.company_id, employee.id, call.goal_id, call.work_item_id)
        goal_id = task.goal_id
    # B: ağ çağrısı (işlem dışında; SerpAPI/Firecrawl ve kendi güvenli site çekicimiz)
    fetched = None
    if tool.id == "web.audit_site":
        fetched = tools.fetch(tool, parsed, prepared)
    elif tool.provider in tools.ENV_NAMES:
        try:
            fetched = tools.fetch(tool, parsed)
        except Exception:  # ayrıntı (URL/anahtar) loglanmaz
            fetched = tools.Fetched(False, None, "request_failed")
    # C: kayıt
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = locked_task(db, task_id, attempt)
        call = db.scalar(select(ToolCall).where(ToolCall.task_id == task_id).with_for_update())
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update())
        assert call is not None and run is not None
        if task is None or call.status != "running":
            # Acil durdurma veya lease kaybı: geç gelen sonuç kabul edilmez, hiçbir şey yazılmaz.
            reconcile(db, goal_id)  # iptal ise çağrı 'cancelled' kapanır ve hedef durdurulur
            if call.status == "running":
                call.status, call.error_code = "failed", "discarded"
                call.result_summary, call.finished_at = tools.reason("discarded"), datetime.now(UTC)
            if run.status in ACTIVE_RUN:  # lease kaybı: alt iş sonsuza dek engelli kalmasın
                enqueue_ready(db, run)
                maybe_synthesize(db, run)
            log_event("tool_result_discarded", goal_id=goal_id, tool=call.tool)
            return
        try:
            with db.begin_nested():
                result = tools.apply(db, ctx, tool, parsed, fetched)
        except Exception:  # ayrıntı loglanmaz
            result = tools.ToolResult("failed", tools.reason("apply_error"), "SYSTEM", "apply_error")
        _conclude_tool(db, run, task, attempt, call, result.status, correction + result.summary, result.source,
                       result.error_code)


def run_task(engine: Engine, provider: AgentProvider, task_id: int, attempt: int, kind: str) -> None:
    if kind == WORK:
        execute(engine, provider, task_id, attempt)
    elif kind == TOOL:
        tool_task(engine, task_id, attempt)
    elif kind == ORCHESTRATE:
        plan_task(engine, provider, task_id, attempt)
    else:
        synthesize_task(engine, provider, task_id, attempt)


# --- patron işlemleri ------------------------------------------------------------------

def set_active(db: Session, actor: str, employee: Employee, active: bool) -> None:
    require_human(actor, "employees:activate")
    lock_operations(db)
    employee.active = active
    if not active:
        for item in db.scalars(select(WorkItem).where(WorkItem.employee_id == employee.id,
                                                      WorkItem.status.in_(("blocked", "queued"))).with_for_update()):
            if item.task_id:
                db.execute(update(Task).where(Task.id == item.task_id, Task.status == "queued").values(status="cancelled"))
                item.task_id = None
            item.employee_id = None
            item.status = "unstaffed"
    db.flush()
    staff(db, employee.company_id, employee.department_id)


def staff(db: Session, company_id: int, department_id: int | None) -> None:
    """Personel bekleyen işleri etkin çalışanlara atar."""
    if department_id is None:
        return
    goals = set()
    for item in db.scalars(select(WorkItem).where(WorkItem.company_id == company_id, WorkItem.department_id == department_id,
                                                  WorkItem.status == "unstaffed").order_by(WorkItem.id).with_for_update()):
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == item.goal_id).with_for_update())
        if run is None or run.status not in ACTIVE_RUN:
            continue
        atlas = atlas_of(db, company_id)
        assign(db, run, item, atlas.id if atlas else None)
        goals.add(item.goal_id)
    for goal_id in sorted(goals):
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal_id).with_for_update())
        assert run is not None
        refresh_staffing_status(db, run)
        enqueue_ready(db, run)
        maybe_synthesize(db, run)
    db.flush()


def decide(db: Session, actor: str, run: GoalRun, decision: str, note: str | None) -> None:
    require_human(actor, "approvals:decide")
    if run.status != "awaiting_approval" or decision not in ("approved", "rejected"):
        raise ValueError("Hedef onay beklemiyor")
    run.status = decision
    run.decision_note = (note or "")[:500] or None
    run.decided_at = datetime.now(UTC)
    # Patron onayı yalnız gerçek sağlayıcı çıktılarını doğrulanmış sayar; MOCK asla doğrulanmaz.
    for item in db.scalars(select(WorkItem).where(WorkItem.goal_id == run.goal_id, WorkItem.status == "done")):
        item.verified = decision == "approved" and item.output_source not in (None, "MOCK")
    atlas = atlas_of(db, run.company_id)
    apply_decision(db, run, decision, note, atlas.id if atlas else None)


def cancel(db: Session, actor: str, run: GoalRun) -> None:
    require_human(actor, "goals:cancel")
    if run.status not in ("planning", *ACTIVE_RUN, "synthesizing"):
        raise ValueError("Hedef iptal edilebilir durumda değil")
    for task_id in db.scalars(update(Task).where(Task.goal_id == run.goal_id, Task.status.in_(("queued", "running")))
                              .values(status="cancelled", lease_until=None).returning(Task.id)).all():
        db.add(AuditEvent(goal_id=run.goal_id, task_id=task_id, event="cancelled"))
    for item in db.scalars(select(WorkItem).where(WorkItem.goal_id == run.goal_id, WorkItem.status == "running")
                           .with_for_update()):
        item.status = "cancelled"
        item.review_note = "Hedef patron tarafından iptal edildi."
        item.completed_at = datetime.now(UTC)
    for attempt in db.scalars(select(AgentRun).join(WorkItem, WorkItem.id == AgentRun.work_item_id).where(
            WorkItem.goal_id == run.goal_id, AgentRun.status == "attempted").with_for_update(of=AgentRun)):
        settle_unknown(run, attempt)
    stop_run(db, run)


def set_tool_denials(db: Session, actor: str, profile: AgentProfile, denied: list[str]) -> None:
    """Patron, çalışanın bir rol aracını açıkça yasaklar (profile.forbidden); kayıtlı olmayan araç reddedilir."""
    require_human(actor, "permissions:write")
    unknown = [tool_id for tool_id in denied if tool_id not in tools.REGISTRY]
    if unknown:
        raise ValueError("Bilinmeyen araç: " + ", ".join(sorted(set(unknown))[:5]))
    kept = [item for item in profile.forbidden if item not in tools.REGISTRY]  # araç dışı yasaklar korunur
    profile.forbidden = sorted({*kept, *denied})


def set_model_preference(db: Session, actor: str, profile: AgentProfile, value: str | None) -> None:
    require_human(actor, "models:write")
    if value is not None and parse_preference(value) is None:
        raise ValueError("Model tercihi 'sağlayıcı:model' biçiminde ve bilinen bir sağlayıcıyla olmalıdır")
    profile.model_preference = value


def set_daily_budget(db: Session, actor: str, profile: AgentProfile, limit: int) -> None:
    require_human(actor, "budgets:write")
    if limit < 0:
        raise ValueError("Bütçe negatif olamaz")
    profile.daily_token_limit = limit
