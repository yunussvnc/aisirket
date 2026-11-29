import json
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import ColumnElement, Select, or_, select, text, update
from sqlalchemy.orm import Session, aliased

from backend.models import AuditEvent, DepartmentAssignment, Goal, InternalMessage, Operations, Schedule, Task


TASK_LEASE_SECONDS = 180


def record(db: Session, task: Task, event: str) -> None:
    db.add(AuditEvent(goal_id=task.goal_id, task_id=task.id, event=event))


def create_goal(db: Session, company_id: int, instruction: str) -> Goal:
    goal = Goal(company_id=company_id, instruction=instruction)
    db.add(goal)
    db.flush()
    plan = Task(goal_id=goal.id, kind="mock_plan")
    db.add(plan)
    db.flush()
    db.add(Task(goal_id=goal.id, kind="mock_review", depends_on=plan.id))
    db.add(AuditEvent(goal_id=goal.id, event="goal_created"))
    return goal


def cancel_goal(db: Session, goal_id: int) -> None:
    cancelled = db.scalars(
        update(Task).where(Task.goal_id == goal_id, Task.status.in_(("queued", "running")))
        .values(status="cancelled", lease_until=None).returning(Task)
    )
    for task in cancelled:
        record(db, task, "cancelled")
    db.execute(update(DepartmentAssignment).where(
        DepartmentAssignment.task_id.in_(select(Task.id).where(Task.goal_id == goal_id)),
        DepartmentAssignment.status == "assigned",
    ).values(status="cancelled"))


def lock_operations(db: Session) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(731527)"))


def scheduled_goals(db: Session, now: datetime) -> None:
    due = db.scalars(select(Operations).where(
        Operations.stopped.is_(False), Operations.due_at <= now
    ).order_by(Operations.due_at).limit(20))
    for operation in due:
        if operation.instruction is not None and operation.interval_seconds is not None:
            if db.scalar(select(Schedule.id).where(Schedule.company_id == operation.company_id,
                                                   Schedule.enabled.is_(True)).limit(1)) is not None:
                # Faz 8 zamanlamaları etkinken eski tek talimatlı zamanlayıcı hedef oluşturmaz (yerini aldı).
                logging.getLogger("aisirket.workflow").info(json.dumps({
                    "event": "legacy_schedule_skipped", "company_id": operation.company_id}))
            else:
                create_goal(db, operation.company_id, operation.instruction)
            operation.due_at = now + timedelta(seconds=operation.interval_seconds)
    db.flush()


def has_claimable_work(db: Session, now: datetime) -> bool:
    """Kilitsiz ön kontrol: işlenecek bir şey yoksa boşta worker her saniye danışma kilidi almaz.

    Acil durdurulmuş şirketlerin kuyruktaki görevleri ve talimatsız/aralıksız eski operasyonlar `claim` tarafından
    zaten işlenmediği için burada da sayılmaz; aksi halde boşta worker her saniye kilit alırdı.
    """
    parent = aliased(Task)
    running = or_(Operations.stopped.is_(None), Operations.stopped.is_(False))  # şirketin operasyon satırı yok = durdurulmamış

    def company_tasks(*conditions: ColumnElement[bool]) -> Select[tuple[int]]:
        return (select(Task.id).join(Goal, Goal.id == Task.goal_id)
                .outerjoin(Operations, Operations.company_id == Goal.company_id).where(running, *conditions).limit(1))

    return (
        db.scalar(select(Operations.company_id).where(
            Operations.stopped.is_(False), Operations.due_at <= now, Operations.instruction.is_not(None),
            Operations.interval_seconds.is_not(None)).limit(1)) is not None
        or db.scalar(company_tasks(Task.status == "running", Task.lease_until <= now)) is not None
        or db.scalar(company_tasks(Task.status == "queued", Task.available_at <= now)) is not None
        or db.scalar(select(Task.id).join(parent, Task.depends_on == parent.id)
                     .join(Goal, Goal.id == Task.goal_id).outerjoin(Operations, Operations.company_id == Goal.company_id)
                     .where(running, Task.status == "queued", parent.status.in_(("failed", "cancelled"))).limit(1)) is not None
    )


def stop_running(db: Session, company_id: int) -> None:
    tasks = db.scalars(update(Task).where(
        Task.status == "running",
        Task.goal_id.in_(select(Goal.id).where(Goal.company_id == company_id)),
    ).values(status="cancelled", lease_until=None).returning(Task))
    for task in tasks:
        record(db, task, "emergency_stop")
        db.execute(update(DepartmentAssignment).where(
            DepartmentAssignment.execution_task_id == task.id, DepartmentAssignment.status == "assigned",
        ).values(status="cancelled"))


def claim(db: Session) -> tuple[int, int] | None:
    if not has_claimable_work(db, datetime.now(UTC)):
        return None
    lock_operations(db)
    now = datetime.now(UTC)  # işlem başlangıcından sonra: aynı işlemde oluşan görevler (now()) uygun sayılır
    scheduled_goals(db, now)
    expired = db.scalars(
        select(Task).where(Task.status == "running", Task.lease_until <= now)
        .order_by(Task.id).limit(50).with_for_update(skip_locked=True)
    )
    for task in expired:
        task.status = "failed" if task.attempts == 3 else "queued"
        task.lease_until = None
        record(db, task, "lease_expired")
    db.flush()
    parent = aliased(Task)
    blocked = db.scalars(
        select(Task).join(parent, Task.depends_on == parent.id)
        .where(Task.status == "queued", parent.status.in_(("failed", "cancelled")))
        .order_by(Task.id).limit(50).with_for_update(of=Task, skip_locked=True)
    )
    for task in blocked:
        task.status = "cancelled"
        record(db, task, "dependency_cancelled")
    db.flush()
    candidate = db.scalar(
        select(Task).join(Goal, Goal.id == Task.goal_id)
        .outerjoin(Operations, Operations.company_id == Goal.company_id)
        .outerjoin(parent, Task.depends_on == parent.id)
        .where(or_(Operations.stopped.is_(None), Operations.stopped.is_(False)), Task.status == "queued", Task.available_at <= now,
               or_(Task.depends_on.is_(None), parent.status == "done"))
        .order_by(Task.available_at, Task.id).limit(1).with_for_update(of=Task, skip_locked=True)
    )
    if candidate is None:
        return None
    candidate.status = "running"
    candidate.attempts += 1
    candidate.lease_until = now + timedelta(seconds=TASK_LEASE_SECONDS)
    record(db, candidate, "claimed")
    return candidate.id, candidate.attempts


def finish(
    db: Session, task_id: int, attempt: int, result: str | None, *, terminal_failure: bool = False,
) -> bool:
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update().execution_options(populate_existing=True))
    now = datetime.now(UTC)
    if (task is None or task.status != "running" or task.attempts != attempt
            or task.lease_until is None or task.lease_until <= now):
        return False
    task.lease_until = None
    if result is None:
        task.status = "failed" if attempt == 3 else "queued"
        task.available_at = now + timedelta(seconds=2**attempt)
        record(db, task, "attempt_failed")
    else:
        task.status = "failed" if terminal_failure else "done"
        task.result = result
        db.add(InternalMessage(task_id=task.id, body=result))
        record(db, task, task.status)
    return True
