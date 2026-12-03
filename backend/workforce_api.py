"""Otonom iş gücü API'si. Tüm uç noktalar patron oturumu ve şirket kapsamı gerektirir."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend import department_data, meetings, memory, schedules, tools, workforce
from backend.agents import HUMAN_ONLY, SOFTWARE_QUALITY, SOFTWARE_ROLES, PermissionDenied, effective_tools, ensure_profiles, require_human
from backend.workflow import lock_operations
from backend.models import (
    AgentMemory, AgentMessage, AgentProfile, AgentRun, Department, Employee, Goal, GoalRun, Meeting, MeetingDecision,
    MeetingParticipant, MeetingTurn, Operations, ProviderUsage, Schedule, ScheduleRun, TOOL_CALL_STATUSES, ToolCall, User,
    WorkDependency, WorkItem,
)


class GoalInput(BaseModel):
    instruction: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    max_agent_calls: int = Field(default=16, ge=1, le=30)
    max_messages: int = Field(default=40, ge=1, le=200)
    token_budget: int = Field(default=120000, ge=0, le=500000)
    max_tool_calls: int = Field(default=8, ge=0, le=20)


class ToolDecisionInput(BaseModel):
    status: Literal["approved", "rejected"]


class DecisionInput(BaseModel):
    decision: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=500)


class MemoryInput(BaseModel):
    kind: Literal["business_rule", "company_fact", "customer_fact"]
    content: str = Field(min_length=1, max_length=memory.MAX_CONTENT, pattern=r"\S")
    consent_confirmed: bool = False


class MeetingInput(BaseModel):
    topic: str = Field(min_length=1, max_length=300, pattern=r"\S")
    agenda: list[Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]] = Field(
        default_factory=list, max_length=meetings.MAX_AGENDA)
    participant_ids: list[int] | None = Field(default=None, max_length=meetings.MAX_PARTICIPANTS)
    goal_id: int | None = None
    max_rounds: int = Field(default=2, ge=1, le=3)
    token_budget: int = Field(default=meetings.DEFAULT_TOKEN_BUDGET, ge=1000, le=200000)


class MeetingDecisionInput(BaseModel):
    status: Literal["approved", "rejected"]


class ScheduleInput(BaseModel):
    enabled: bool
    hour: int = Field(ge=0, le=23)
    minute: int = Field(ge=0, le=59)
    weekday: int | None = Field(default=None, ge=0, le=6)
    max_agent_calls: int | None = Field(default=None, ge=1, le=30)
    token_budget: int | None = Field(default=None, ge=0, le=200000)
    replace_legacy: bool = False  # etkinleştirirken eski tek talimatlı zamanlayıcıyı açıkça kaldırır


class ActiveInput(BaseModel):
    active: bool


class ModelInput(BaseModel):
    model_preference: str | None = Field(max_length=220)


class ToolDenyInput(BaseModel):
    denied: list[str] = Field(max_length=40)


class BudgetInput(BaseModel):
    daily_token_limit: int = Field(ge=0, le=1_000_000)


def _today() -> tuple[datetime, datetime]:
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    router = APIRouter(prefix="/api/workforce")
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def employee_or_404(db: Session, user: User, employee_id: int) -> Employee:
        employee = db.get(Employee, employee_id)
        if employee is None or employee.company_id != user.company_id:
            raise HTTPException(404, "Çalışan bulunamadı")
        return employee

    def run_or_404(db: Session, user: User, goal_id: int, lock: bool = False) -> GoalRun:
        query = select(GoalRun).where(GoalRun.goal_id == goal_id, GoalRun.company_id == user.company_id)
        run = db.scalar(query.with_for_update() if lock else query)
        if run is None:
            raise HTTPException(404, "Hedef bulunamadı")
        return run

    def item_view(item: WorkItem, names: dict[int, str], departments: dict[int, str], deps: list[int]) -> dict[str, object]:
        return {
            "id": item.id, "key": item.step_key, "title": item.title, "instruction": item.instruction,
            "skill": item.skill, "department": departments.get(item.department_id),
            "employee_id": item.employee_id, "employee": names.get(item.employee_id or -1),
            "status": item.status, "depends_on": deps, "parent_id": item.parent_id, "depth": item.depth,
            "output": item.output, "output_source": item.output_source, "verified": item.verified,
            "review_status": item.review_status, "review_note": item.review_note,
            "tokens_used": item.tokens_used,
            "completed_at": item.completed_at.isoformat() if item.completed_at else None,
        }

    def message_view(row: AgentMessage, names: dict[int, str]) -> dict[str, object]:
        return {
            "id": row.id, "goal_id": row.goal_id, "work_item_id": row.work_item_id, "kind": row.kind,
            "sender_id": row.sender_employee_id, "sender": names.get(row.sender_employee_id or -1, "Patron/Sistem"),
            "recipient_id": row.recipient_employee_id,
            "recipient": names.get(row.recipient_employee_id or -1, "Patron"),
            "body": row.body, "created_at": row.created_at.isoformat(),
        }

    def lookups(db: Session, company_id: int) -> tuple[dict[int, str], dict[int, str]]:
        names = {row.id: row.name for row in db.scalars(select(Employee).where(Employee.company_id == company_id))}
        departments = {row.id: row.name for row in db.scalars(select(Department).where(Department.company_id == company_id))}
        return names, departments

    @router.post("/goals", status_code=201)
    def create_goal(payload: GoalInput, db: Db, user: Patron) -> dict[str, int]:
        goal = workforce.create_goal(db, user.company_id, payload.instruction.strip(),
                                     max_agent_calls=payload.max_agent_calls, max_messages=payload.max_messages,
                                     token_budget=payload.token_budget, max_tool_calls=payload.max_tool_calls)
        run = db.get_one(GoalRun, goal.id)
        workforce.send_message(db, run, "assignment", "Patron hedef verdi: " + goal.instruction,
                               recipient=(atlas.id if (atlas := workforce.atlas_of(db, user.company_id)) else None))
        db.commit()
        return {"id": goal.id}

    @router.get("/goals")
    def list_goals(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.execute(select(GoalRun, Goal.instruction).join(Goal, Goal.id == GoalRun.goal_id)
                          .where(GoalRun.company_id == user.company_id).order_by(GoalRun.goal_id.desc()).limit(50))
        counts = dict(db.execute(select(WorkItem.goal_id, func.count()).where(WorkItem.company_id == user.company_id)
                                 .group_by(WorkItem.goal_id)).tuples().all())
        return [{"id": run.goal_id, "instruction": instruction, "status": run.status,
                 "plan_source": run.plan_source, "items": counts.get(run.goal_id, 0)} for run, instruction in rows]

    @router.get("/goals/{goal_id}")
    def goal_detail(goal_id: int, db: Db, user: Patron) -> dict[str, object]:
        run_or_404(db, user, goal_id)
        lock_operations(db)
        workforce.reconcile(db, goal_id)
        db.commit()
        run = run_or_404(db, user, goal_id)
        goal = db.get_one(Goal, goal_id)
        names, departments = lookups(db, user.company_id)
        items = list(db.scalars(select(WorkItem).where(WorkItem.goal_id == goal_id).order_by(WorkItem.id)))
        deps: dict[int, list[int]] = {}
        for edge in db.scalars(select(WorkDependency).join(WorkItem, WorkItem.id == WorkDependency.work_item_id)
                               .where(WorkItem.goal_id == goal_id)):
            deps.setdefault(edge.work_item_id, []).append(edge.depends_on_id)
        return {
            "id": goal_id, "instruction": goal.instruction, "status": run.status, "plan_source": run.plan_source,
            "plan_note": run.plan_note, "limits": {"max_agent_calls": run.max_agent_calls, "max_messages": run.max_messages,
                       "max_depth": run.max_depth, "token_budget": run.token_budget,
                       "max_tool_calls": run.max_tool_calls},
            "tool_usage": tool_usage(db, goal_id),
            "usage": {"agent_calls": run.agent_calls, "messages": run.message_count,
                      "tokens_used": run.tokens_used, "tokens_reserved": run.tokens_reserved},
            "items": [item_view(item, names, departments, sorted(deps.get(item.id, []))) for item in items],
            "final_report": run.final_report, "decision_note": run.decision_note,
            "decided_at": run.decided_at.isoformat() if run.decided_at else None,
        }

    @router.get("/goals/{goal_id}/messages")
    def goal_messages(goal_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        run_or_404(db, user, goal_id)
        names, _ = lookups(db, user.company_id)
        rows = db.scalars(select(AgentMessage).where(AgentMessage.goal_id == goal_id).order_by(AgentMessage.id))
        return [message_view(row, names) for row in rows]

    @router.post("/goals/{goal_id}/decision")
    def decide(goal_id: int, payload: DecisionInput, db: Db, user: Patron) -> dict[str, str]:
        run = run_or_404(db, user, goal_id, lock=True)
        try:
            workforce.decide(db, "patron", run, payload.decision, payload.note)
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        db.commit()
        return {"status": run.status}

    @router.post("/goals/{goal_id}/cancel")
    def cancel(goal_id: int, db: Db, user: Patron) -> dict[str, str]:
        lock_operations(db)
        run = run_or_404(db, user, goal_id, lock=True)
        try:
            workforce.cancel(db, "patron", run)
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        db.commit()
        return {"status": run.status}

    def tool_usage(db: Session, goal_id: int) -> dict[str, int]:
        counts = dict(db.execute(select(ToolCall.status, func.count()).where(ToolCall.goal_id == goal_id,
                                                                            department_data.NOT_CONTEXT)
                                 .group_by(ToolCall.status)).tuples().all())
        return {"tool_calls": sum(count for status, count in counts.items() if status != "denied"),
                "denied": counts.get("denied", 0), "pending_approvals": counts.get("awaiting_approval", 0)}

    def agent_metrics(db: Session, employee_id: int) -> dict[str, object]:
        counts = dict(db.execute(select(WorkItem.status, func.count()).where(WorkItem.employee_id == employee_id)
                                 .group_by(WorkItem.status)).tuples().all())
        accepted = db.scalar(select(func.count()).select_from(WorkItem).where(
            WorkItem.employee_id == employee_id, WorkItem.review_status == "accepted"))
        start, end = _today()
        tokens = db.scalar(select(func.coalesce(func.sum(func.coalesce(AgentRun.total_tokens, AgentRun.reserved_tokens)), 0))
                           .where(AgentRun.employee_id == employee_id, AgentRun.created_at >= start, AgentRun.created_at < end))
        calls = db.scalar(select(func.count()).select_from(AgentRun).where(
            AgentRun.employee_id == employee_id, AgentRun.created_at >= start, AgentRun.created_at < end))
        finished = counts.get("done", 0) + counts.get("failed", 0)
        tool_calls = db.scalar(select(func.count()).select_from(ToolCall).where(
            ToolCall.employee_id == employee_id, ToolCall.created_at >= start, ToolCall.created_at < end,
            department_data.NOT_CONTEXT))
        return {
            "tool_calls_today": int(tool_calls or 0),
            "completed": counts.get("done", 0), "failed": counts.get("failed", 0),
            "open": sum(counts.get(key, 0) for key in ("blocked", "queued", "running")),
            "accepted": accepted or 0,
            "success_rate": round(counts.get("done", 0) / finished, 3) if finished else None,
            "tokens_today": int(tokens or 0), "calls_today": int(calls or 0),
        }

    def agent_state(employee: Employee, stopped: bool, current: WorkItem | None) -> str:
        if stopped:
            return "emergency_stop"
        if not employee.active:
            return "inactive"
        if current is None:
            return "idle"
        return {"running": "working", "queued": "queued", "blocked": "waiting_dependency"}.get(current.status, "idle")

    def current_item(db: Session, employee_id: int) -> WorkItem | None:
        return db.scalar(select(WorkItem).where(WorkItem.employee_id == employee_id, WorkItem.status.in_(
            ("running", "queued", "blocked"))).order_by(
            (WorkItem.status == "running").desc(), (WorkItem.status == "queued").desc(), WorkItem.id).limit(1))

    def profile_view(employee: Employee, profile: AgentProfile, departments: dict[int, str],
                     tool_ids: list[str] | None = None) -> dict[str, object]:
        return {
            "employee_id": employee.id, "number": employee.number, "name": employee.name, "role": employee.role,
            "department": departments.get(employee.department_id or -1, "Genel Müdürlük"),
            "manager_id": employee.manager_id, "active": employee.active, "specialty": profile.specialty,
            "responsibilities": profile.responsibilities, "skills": profile.skills,
            "tools": tool_ids if tool_ids is not None else profile.tools,
            "forbidden": sorted(set(profile.forbidden) | HUMAN_ONLY), "model_preference": profile.model_preference,
            "denied_tools": sorted(tool_id for tool_id in profile.forbidden if tool_id in tools.REGISTRY),
            "daily_token_limit": profile.daily_token_limit, "system_prompt": profile.system_prompt,
            "delivery_standard": SOFTWARE_QUALITY if employee.role in SOFTWARE_ROLES else None,
        }

    @router.get("/agents")
    def agents(db: Db, user: Patron) -> list[dict[str, object]]:
        ensure_profiles(db, user.company_id)
        db.commit()
        _, departments = lookups(db, user.company_id)
        rows = db.execute(select(Employee, AgentProfile).join(AgentProfile, AgentProfile.employee_id == Employee.id)
                          .where(Employee.company_id == user.company_id).order_by(Employee.number))
        return [{**profile_view(employee, profile, departments, effective_tools(db, profile)),
                 "metrics": agent_metrics(db, employee.id)} for employee, profile in rows]

    @router.get("/agents/{employee_id}")
    def agent_detail(employee_id: int, db: Db, user: Patron) -> dict[str, object]:
        employee = employee_or_404(db, user, employee_id)
        ensure_profiles(db, user.company_id)
        db.commit()
        profile = db.get_one(AgentProfile, employee.id)
        names, departments = lookups(db, user.company_id)
        history = list(db.scalars(select(WorkItem).where(WorkItem.employee_id == employee.id)
                                  .order_by(WorkItem.id.desc()).limit(30)))
        messages = db.scalars(select(AgentMessage).where(or_(
            AgentMessage.sender_employee_id == employee.id, AgentMessage.recipient_employee_id == employee.id
        )).order_by(AgentMessage.id.desc()).limit(50))
        stopped = bool(db.scalar(select(Operations.stopped).where(Operations.company_id == user.company_id)))
        current = current_item(db, employee.id)
        memory_counts = db.execute(select(func.count(), func.count().filter(AgentMemory.verified.is_(True))).where(
            AgentMemory.employee_id == employee.id, AgentMemory.archived.is_(False),
            or_(AgentMemory.expires_at.is_(None), AgentMemory.expires_at > func.now()))).one()
        return {
            **profile_view(employee, profile, departments, effective_tools(db, profile)),
            "state": agent_state(employee, stopped, current),
            "current_item": item_view(current, names, departments, []) if current else None,
            "history": [item_view(item, names, departments, []) for item in history],
            "messages": [message_view(row, names) for row in messages],
            "metrics": agent_metrics(db, employee.id),
            "memory_count": memory_counts[0], "verified_memory_count": memory_counts[1],
        }

    def memory_view(row: AgentMemory) -> dict[str, object]:
        return {
            "id": row.id, "kind": row.kind, "content": row.content, "source": row.source,
            "source_ref": row.source_ref, "verified": row.verified, "consent_confirmed": row.consent_confirmed,
            "goal_id": row.goal_id, "work_item_id": row.work_item_id, "created_at": row.created_at.isoformat(),
            "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        }

    @router.get("/agents/{employee_id}/memories")
    def list_memories(employee_id: int, db: Db, user: Patron) -> list[dict[str, object]]:
        employee = employee_or_404(db, user, employee_id)
        rows = db.scalars(select(AgentMemory).where(
            AgentMemory.employee_id == employee.id, AgentMemory.archived.is_(False))
            .order_by(AgentMemory.created_at.desc(), AgentMemory.id.desc()).limit(memory.LIST_LIMIT))
        return [memory_view(row) for row in rows]

    @router.post("/agents/{employee_id}/memories", status_code=201)
    def add_memory(employee_id: int, payload: MemoryInput, db: Db, user: Patron) -> dict[str, object]:
        employee = employee_or_404(db, user, employee_id)
        try:
            row = memory.add_patron_memory(db, "patron", employee, payload.kind, payload.content,
                                           payload.consent_confirmed)
        except PermissionDenied as error:
            raise HTTPException(403, str(error)) from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        db.commit()
        return memory_view(row)

    @router.delete("/agents/{employee_id}/memories/{memory_id}")
    def delete_memory(employee_id: int, memory_id: int, db: Db, user: Patron) -> dict[str, bool]:
        employee = employee_or_404(db, user, employee_id)
        row = db.get(AgentMemory, memory_id)
        if row is None or row.employee_id != employee.id or row.company_id != user.company_id:
            raise HTTPException(404, "Hafıza kaydı bulunamadı")
        memory.archive_memory(db, "patron", row)
        db.commit()
        return {"archived": True}

    @router.put("/agents/{employee_id}/active")
    def set_active(employee_id: int, payload: ActiveInput, db: Db, user: Patron) -> dict[str, bool]:
        employee = employee_or_404(db, user, employee_id)
        ensure_profiles(db, user.company_id)
        try:
            workforce.set_active(db, "patron", employee, payload.active)
        except PermissionDenied as error:
            raise HTTPException(403, str(error)) from None
        db.commit()
        return {"active": employee.active}

    @router.put("/agents/{employee_id}/tools")
    def set_tools(employee_id: int, payload: ToolDenyInput, db: Db, user: Patron) -> dict[str, list[str]]:
        employee = employee_or_404(db, user, employee_id)
        ensure_profiles(db, user.company_id)
        profile = db.scalar(select(AgentProfile).where(AgentProfile.employee_id == employee.id).with_for_update())
        assert profile is not None
        try:
            workforce.set_tool_denials(db, "patron", profile, payload.denied)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        db.commit()
        return {"denied_tools": sorted(tool_id for tool_id in profile.forbidden if tool_id in tools.REGISTRY),
                "tools": effective_tools(db, profile)}

    @router.put("/agents/{employee_id}/model")
    def set_model(employee_id: int, payload: ModelInput, db: Db, user: Patron) -> dict[str, str | None]:
        employee = employee_or_404(db, user, employee_id)
        ensure_profiles(db, user.company_id)
        profile = db.scalar(select(AgentProfile).where(AgentProfile.employee_id == employee.id).with_for_update())
        assert profile is not None
        try:
            workforce.set_model_preference(db, "patron", profile, payload.model_preference)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        db.commit()
        return {"model_preference": profile.model_preference}

    @router.put("/agents/{employee_id}/budget")
    def set_budget(employee_id: int, payload: BudgetInput, db: Db, user: Patron) -> dict[str, int]:
        employee = employee_or_404(db, user, employee_id)
        ensure_profiles(db, user.company_id)
        profile = db.scalar(select(AgentProfile).where(AgentProfile.employee_id == employee.id).with_for_update())
        assert profile is not None
        workforce.set_daily_budget(db, "patron", profile, payload.daily_token_limit)
        db.commit()
        return {"daily_token_limit": profile.daily_token_limit}

    @router.get("/office")
    def office(db: Db, user: Patron) -> dict[str, object]:
        """Sanal ofis sözleşmesi: yalnız kayıtlı durumlar; ilerleme yüzdesi uydurulmaz.

        Çalışan başına sorgu yapılmaz: sayaçlar gruplu toplama sorgularıyla, geçerli iş DISTINCT ON ile alınır.
        Eksik profil/zamanlama yalnız ucuz bir sayım eksik gösterirse tamamlanır.
        """
        company_id = user.company_id
        employee_count = db.scalar(select(func.count()).select_from(Employee).where(Employee.company_id == company_id)) or 0
        profile_count = db.scalar(select(func.count()).select_from(AgentProfile).where(
            AgentProfile.company_id == company_id)) or 0
        schedule_count = db.scalar(select(func.count()).select_from(Schedule).where(Schedule.company_id == company_id)) or 0
        if profile_count < employee_count:
            ensure_profiles(db, company_id)
        if schedule_count < len(schedules.DEFAULTS):
            schedules.ensure_schedules(db, company_id)
        if profile_count < employee_count or schedule_count < len(schedules.DEFAULTS):
            db.commit()
        _, departments = lookups(db, company_id)
        stopped = bool(db.scalar(select(Operations.stopped).where(Operations.company_id == company_id)))
        employees = list(db.scalars(select(Employee).where(Employee.company_id == company_id).order_by(Employee.number)))
        ids = [employee.id for employee in employees]
        start, end = _today()
        pending_by_employee = dict(db.execute(
            select(ToolCall.employee_id, func.count()).where(
                ToolCall.company_id == company_id, ToolCall.status == "awaiting_approval")
            .group_by(ToolCall.employee_id)).tuples().all())
        status_counts: dict[int, dict[str, int]] = {}
        for employee_id, status, count in db.execute(
                select(WorkItem.employee_id, WorkItem.status, func.count()).where(WorkItem.employee_id.in_(ids))
                .group_by(WorkItem.employee_id, WorkItem.status)).tuples():
            if employee_id is not None:
                status_counts.setdefault(employee_id, {})[status] = count
        current_rows = db.scalars(
            select(WorkItem).where(WorkItem.employee_id.in_(ids), WorkItem.status.in_(("running", "queued", "blocked")))
            .distinct(WorkItem.employee_id)
            .order_by(WorkItem.employee_id, (WorkItem.status == "running").desc(), (WorkItem.status == "queued").desc(),
                      WorkItem.id))
        current_by_employee = {row.employee_id: row for row in current_rows}
        goal_ids = {row.goal_id for row in current_by_employee.values()}
        goal_totals = {goal_id: (done, total) for goal_id, done, total in db.execute(
            select(WorkItem.goal_id, func.count().filter(WorkItem.status == "done"), func.count())
            .where(WorkItem.goal_id.in_(goal_ids)).group_by(WorkItem.goal_id)).tuples()} if goal_ids else {}
        sent = {eid: (count, last) for eid, count, last in db.execute(
            select(AgentMessage.sender_employee_id, func.count(), func.max(AgentMessage.created_at))
            .where(AgentMessage.sender_employee_id.in_(ids)).group_by(AgentMessage.sender_employee_id)).tuples()}
        received = {eid: (count, last) for eid, count, last in db.execute(
            select(AgentMessage.recipient_employee_id, func.count(), func.max(AgentMessage.created_at))
            .where(AgentMessage.recipient_employee_id.in_(ids)).group_by(AgentMessage.recipient_employee_id)).tuples()}
        tokens_today: dict[int, int] = {}
        for employee_id, total in db.execute(
                select(AgentRun.employee_id, func.coalesce(func.sum(func.coalesce(AgentRun.total_tokens, AgentRun.reserved_tokens)), 0))
                .where(AgentRun.employee_id.in_(ids), AgentRun.created_at >= start, AgentRun.created_at < end)
                .group_by(AgentRun.employee_id)).tuples():
            if employee_id is not None:
                tokens_today[employee_id] = int(total or 0)
        for employee_id, total in db.execute(  # AgentRun'sız Atlas çağrıları
                select(ProviderUsage.employee_id,
                       func.coalesce(func.sum(func.coalesce(ProviderUsage.total_tokens, ProviderUsage.reserved_tokens, 0)), 0))
                .where(ProviderUsage.employee_id.in_(ids), ProviderUsage.created_at >= start, ProviderUsage.created_at < end)
                .group_by(ProviderUsage.employee_id)).tuples():
            if employee_id is not None:
                tokens_today[employee_id] = tokens_today.get(employee_id, 0) + int(total or 0)
        tool_counts = dict(db.execute(
            select(ToolCall.employee_id, func.count()).where(
                ToolCall.employee_id.in_(ids), ToolCall.created_at >= start, ToolCall.created_at < end,
                department_data.NOT_CONTEXT).group_by(ToolCall.employee_id)).tuples().all())
        result = []
        for employee in employees:
            current = current_by_employee.get(employee.id)
            counts = status_counts.get(employee.id, {})
            progress = None
            if current is not None:
                done, total = goal_totals.get(current.goal_id, (0, 0))
                progress = {"goal_id": current.goal_id, "items_done": done, "items_total": total}
            out_count, out_last = sent.get(employee.id, (0, None))
            in_count, in_last = received.get(employee.id, (0, None))
            stamps = [stamp for stamp in (out_last, in_last) if stamp is not None]
            last_message = max(stamps) if stamps else None
            result.append({
                "employee_id": employee.id, "name": employee.name,
                "department": departments.get(employee.department_id or -1, "Genel Müdürlük"),
                "state": agent_state(employee, stopped, current),
                "current_item": {"id": current.id, "title": current.title, "status": current.status,
                                 "goal_id": current.goal_id} if current else None,
                "goal_progress": progress,
                "last_activity_at": last_message.isoformat() if last_message else None,
                "messages": {"inbound": in_count, "outbound": out_count},
                "tokens_today": tokens_today.get(employee.id, 0), "reports": counts.get("done", 0),
                "errors": counts.get("failed", 0),
                "tool_calls_today": int(tool_counts.get(employee.id, 0)),
                "pending_tool_approvals": pending_by_employee.get(employee.id, 0),
            })
        active = list(db.scalars(select(Meeting).where(
            Meeting.company_id == user.company_id, Meeting.status.in_(meetings.ACTIVE)).order_by(Meeting.id)))
        members: dict[int, list[int]] = {}
        for meeting_id, member_id in db.execute(
                select(MeetingParticipant.meeting_id, MeetingParticipant.employee_id)
                .where(MeetingParticipant.meeting_id.in_([row.id for row in active])).order_by(
                    MeetingParticipant.meeting_id, MeetingParticipant.employee_id)).tuples():
            members.setdefault(meeting_id, []).append(member_id)
        in_meeting = {member for ids in members.values() for member in ids}
        for entry in result:
            entry["in_meeting"] = entry["employee_id"] in in_meeting
        meeting_rows: list[dict[str, object]] = [
            {"id": row.id, "topic": row.topic, "status": row.status,
             "round": min(row.max_rounds, row.rounds_done + 1), "participants": members.get(row.id, [])}
            for row in active]
        schedule_rows = [{"kind": row.kind, "enabled": row.enabled,
                          "next_run_at": row.next_run_at.isoformat() if row.next_run_at else None}
                         for row in db.scalars(select(Schedule).where(Schedule.company_id == user.company_id)
                                               .order_by(Schedule.id))]
        return {"generated_at": datetime.now(UTC).isoformat(), "emergency_stop": stopped,
                "legacy_suppressed": any(row["enabled"] for row in schedule_rows),
                "company_token_budget_missing": workforce.company_token_budget_missing(db, company_id),
                "employees": result, "meetings": meeting_rows, "schedules": schedule_rows,
                "pending_tool_approvals": sum(pending_by_employee.values())}

    # --- araçlar ve entegrasyonlar (Faz 9) --------------------------------------------------------

    def tool_call_view(row: ToolCall, names: dict[int, str]) -> dict[str, object]:
        return {
            "id": row.id, "goal_id": row.goal_id, "work_item_id": row.work_item_id, "employee_id": row.employee_id,
            "employee": names.get(row.employee_id), "tool": row.tool, "access": row.access, "status": row.status,
            "arguments": row.arguments, "result_summary": row.result_summary, "source": row.source,
            "error_code": row.error_code, "follow_up_item_id": row.follow_up_item_id,
            "created_at": row.created_at.isoformat(),
            "finished_at": row.finished_at.isoformat() if row.finished_at else None,
        }

    @router.get("/tools")
    def list_tools(db: Db, user: Patron) -> list[dict[str, object]]:
        result = []
        for tool in tools.REGISTRY.values():
            integration = tools.integration_status(tool)
            if tool.provider in tools.ENV_NAMES:
                integration["calls_today"] = tools.usage_today(db, tool.provider)
            result.append({
                "id": tool.id, "title": tool.title, "access": tool.access,
                "requires_approval": tool.requires_approval, "executes": tool.executes and tool.implemented,
                "provider": tool.provider, "arguments": tool.args, "human_action": tool.human_action,
                "integration": integration,
            })
        return result

    @router.get("/tool-calls")
    def list_tool_calls(db: Db, user: Patron, goal_id: int | None = None,
                        status: str | None = None, context: bool = False) -> list[dict[str, object]]:
        if goal_id is not None:
            run_or_404(db, user, goal_id)
        if status is not None and status not in TOOL_CALL_STATUSES:
            raise HTTPException(422, "Geçersiz durum")
        query = select(ToolCall).where(ToolCall.company_id == user.company_id)
        if not context:  # dahili veri bağlamı satırları yalnız `context=true` ile listelenir
            query = query.where(department_data.NOT_CONTEXT)
        if goal_id is not None:
            query = query.where(ToolCall.goal_id == goal_id)
        if status is not None:
            query = query.where(ToolCall.status == status)
        names, _ = lookups(db, user.company_id)
        return [tool_call_view(row, names) for row in db.scalars(query.order_by(ToolCall.id.desc()).limit(100))]

    @router.post("/tool-calls/{call_id}/decision")
    def decide_tool_call(call_id: int, payload: ToolDecisionInput, db: Db, user: Patron) -> dict[str, object]:
        call = db.scalar(select(ToolCall).where(ToolCall.id == call_id, ToolCall.company_id == user.company_id)
                         .with_for_update())
        if call is None:
            raise HTTPException(404, "Araç çağrısı bulunamadı")
        try:
            require_human("patron", "tools:approve")
        except PermissionDenied as error:
            raise HTTPException(403, str(error)) from None
        if call.status != "awaiting_approval":
            raise HTTPException(409, "Araç çağrısı onay beklemiyor")
        # Onay yalnız kararı kaydeder; harici işlem yürütme adaptörü henüz yoktur ve hiçbir işlem yapılmaz.
        call.status = payload.status
        call.finished_at = datetime.now(UTC)
        call.result_summary = ("Patron onayladı; karar kaydedildi. Yürütme entegrasyonu henüz yok, hiçbir dış işlem "
                               "yapılmadı." if payload.status == "approved" else "Patron reddetti; işlem yapılmadı.")
        db.commit()
        return {"id": call.id, "status": call.status}

    # --- planlı operasyonlar (Faz 8) --------------------------------------------------------------

    def schedule_or_404(db: Session, user: User, kind: str) -> Schedule:
        schedules.ensure_schedules(db, user.company_id)
        row = db.scalar(select(Schedule).where(Schedule.company_id == user.company_id, Schedule.kind == kind))
        if row is None:
            raise HTTPException(404, "Zamanlama bulunamadı")
        return row

    def schedule_view(row: Schedule) -> dict[str, object]:
        return {"kind": row.kind, "label": schedules.LABELS[row.kind], "enabled": row.enabled, "hour": row.hour,
                "minute": row.minute, "weekday": row.weekday, "timezone": row.timezone,
                "max_agent_calls": row.max_agent_calls, "token_budget": row.token_budget,
                "last_run_at": row.last_run_at.isoformat() if row.last_run_at else None,
                "next_run_at": row.next_run_at.isoformat() if row.next_run_at else None}

    def run_view(row: ScheduleRun) -> dict[str, object]:
        return {"id": row.id, "period_key": row.period_key, "status": row.status, "goal_id": row.goal_id,
                "meeting_id": row.meeting_id, "report": row.report, "note": row.note,
                "created_at": row.created_at.isoformat()}

    @router.get("/schedules")
    def list_schedules(db: Db, user: Patron) -> list[dict[str, object]]:
        schedules.ensure_schedules(db, user.company_id)
        db.commit()
        return [schedule_view(row) for row in db.scalars(
            select(Schedule).where(Schedule.company_id == user.company_id).order_by(Schedule.id))]

    @router.put("/schedules/{kind}")
    def update_schedule(kind: str, payload: ScheduleInput, db: Db, user: Patron) -> dict[str, object]:
        lock_operations(db)
        row = schedule_or_404(db, user, kind)
        legacy = db.get(Operations, user.company_id)
        if payload.enabled and legacy is not None and legacy.instruction is not None:
            if not payload.replace_legacy:
                raise HTTPException(409, schedules.LEGACY_EXISTS_MESSAGE)
        try:
            schedules.configure(db, "patron", row, enabled=payload.enabled, hour=payload.hour,
                                minute=payload.minute, weekday=payload.weekday,
                                max_agent_calls=payload.max_agent_calls, token_budget=payload.token_budget)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if payload.enabled and payload.replace_legacy and legacy is not None and legacy.instruction is not None:
            legacy.instruction, legacy.interval_seconds, legacy.due_at = None, None, None
            workforce.log_event("legacy_schedule_replaced", company_id=user.company_id, schedule=kind)
        db.commit()
        return schedule_view(row)

    @router.get("/schedules/{kind}/runs")
    def schedule_runs(kind: str, db: Db, user: Patron) -> list[dict[str, object]]:
        row = schedule_or_404(db, user, kind)
        return [run_view(run) for run in db.scalars(select(ScheduleRun).where(ScheduleRun.schedule_id == row.id)
                                                    .order_by(ScheduleRun.id.desc()).limit(30))]

    @router.post("/schedules/{kind}/run-now", status_code=201)
    def run_schedule_now(kind: str, db: Db, user: Patron) -> dict[str, object]:
        lock_operations(db)
        row = schedule_or_404(db, user, kind)
        now = datetime.now(UTC)
        if schedules.manual_cooldown_active(db, row, now):
            db.rollback()
            raise HTTPException(409, schedules.COOLDOWN_MESSAGE)
        run = schedules.execute_schedule(db, row, schedules.manual_key(now), now)
        if run is None:
            db.rollback()
            raise HTTPException(409, "Bu zamanlama bu dakika içinde zaten çalıştırıldı")
        db.commit()
        return run_view(run)

    # --- toplantı odası (Faz 5) -------------------------------------------------------------------

    def meeting_or_404(db: Session, user: User, meeting_id: int, lock: bool = False) -> Meeting:
        query = select(Meeting).where(Meeting.id == meeting_id, Meeting.company_id == user.company_id)
        meeting = db.scalar(query.with_for_update() if lock else query)
        if meeting is None:
            raise HTTPException(404, "Toplantı bulunamadı")
        return meeting

    def meeting_summary(meeting: Meeting) -> dict[str, object]:
        return {"id": meeting.id, "topic": meeting.topic, "status": meeting.status, "goal_id": meeting.goal_id,
                "round": min(meeting.max_rounds, meeting.rounds_done + 1) if meeting.status in meetings.ACTIVE
                else meeting.rounds_done, "rounds_done": meeting.rounds_done, "max_rounds": meeting.max_rounds,
                "source": meeting.source, "created_by": meeting.created_by,
                "created_at": meeting.created_at.isoformat(),
                "concluded_at": meeting.concluded_at.isoformat() if meeting.concluded_at else None}

    @router.post("/meetings", status_code=201)
    def create_meeting(payload: MeetingInput, db: Db, user: Patron) -> dict[str, int]:
        try:
            meeting = meetings.create_meeting(
                db, "patron", user.company_id, payload.topic.strip(), [item.strip() for item in payload.agenda],
                payload.participant_ids, payload.goal_id, payload.max_rounds, payload.token_budget)
        except meetings.NotFound as error:
            raise HTTPException(404, str(error)) from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        db.commit()
        return {"id": meeting.id}

    @router.get("/meetings")
    def list_meetings(db: Db, user: Patron) -> list[dict[str, object]]:
        rows = db.scalars(select(Meeting).where(Meeting.company_id == user.company_id)
                          .order_by(Meeting.id.desc()).limit(50))
        return [meeting_summary(row) for row in rows]

    @router.get("/meetings/{meeting_id}")
    def meeting_detail(meeting_id: int, db: Db, user: Patron) -> dict[str, object]:
        meeting_or_404(db, user, meeting_id)
        lock_operations(db)
        meetings.reconcile_meeting(db, meeting_id)
        db.commit()
        meeting = meeting_or_404(db, user, meeting_id)
        names, _ = lookups(db, user.company_id)
        participants = [{"employee_id": employee_id, "name": names.get(employee_id), "role": role}
                        for employee_id, role in meetings.order_of(db, meeting_id)]
        turns: dict[int, list[dict[str, object]]] = {}
        for turn in db.scalars(select(MeetingTurn).where(MeetingTurn.meeting_id == meeting_id).order_by(MeetingTurn.id)):
            turns.setdefault(turn.round, []).append({
                "id": turn.id, "employee_id": turn.employee_id, "employee": names.get(turn.employee_id),
                "content": turn.content, "source": turn.source, "created_at": turn.created_at.isoformat()})
        decisions = [{
            "id": row.id, "kind": row.kind, "content": row.content, "owner_employee_id": row.owner_employee_id,
            "owner": names.get(row.owner_employee_id or -1), "due_hint": row.due_hint,
            "requires_patron": row.requires_patron, "status": row.status}
            for row in db.scalars(select(MeetingDecision).where(MeetingDecision.meeting_id == meeting_id)
                                  .order_by(MeetingDecision.id))]
        return {
            **meeting_summary(meeting), "agenda": list(meeting.agenda), "summary": meeting.summary,
            "note": meeting.note, "participants": participants,
            "turns": [{"round": number, "turns": rows} for number, rows in sorted(turns.items())],
            "decisions": decisions,
            "usage": {"agent_calls": meeting.agent_calls, "max_agent_calls": meeting.max_agent_calls,
                      "tokens_used": meeting.tokens_used, "tokens_reserved": meeting.tokens_reserved,
                      "token_budget": meeting.token_budget},
        }

    @router.post("/meetings/{meeting_id}/cancel")
    def cancel_meeting(meeting_id: int, db: Db, user: Patron) -> dict[str, str]:
        lock_operations(db)
        meeting = meeting_or_404(db, user, meeting_id, lock=True)
        try:
            meetings.cancel_meeting(db, "patron", meeting)
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        db.commit()
        return {"status": meeting.status}

    @router.post("/meetings/{meeting_id}/decisions/{decision_id}")
    def decide_meeting_item(meeting_id: int, decision_id: int, payload: MeetingDecisionInput, db: Db,
                            user: Patron) -> dict[str, object]:
        meeting = meeting_or_404(db, user, meeting_id)
        decision = db.scalar(select(MeetingDecision).where(
            MeetingDecision.id == decision_id, MeetingDecision.meeting_id == meeting.id).with_for_update())
        if decision is None:
            raise HTTPException(404, "Karar bulunamadı")
        try:
            meetings.decide_item(db, "patron", meeting, decision, payload.status)
        except meetings.NotFound as error:
            raise HTTPException(404, str(error)) from None
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        db.commit()
        return {"id": decision.id, "status": decision.status}

    app.include_router(router)
