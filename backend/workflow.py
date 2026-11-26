from datetime import UTC, datetime, timedelta

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, aliased

from backend.models import AuditEvent, Goal, InternalMessage, Task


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


def claim(db: Session) -> tuple[int, int] | None:
    now = datetime.now(UTC)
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
        select(Task).outerjoin(parent, Task.depends_on == parent.id)
        .where(Task.status == "queued", Task.available_at <= now,
               or_(Task.depends_on.is_(None), parent.status == "done"))
        .order_by(Task.available_at, Task.id).limit(1).with_for_update(of=Task, skip_locked=True)
    )
    if candidate is None:
        return None
    candidate.status = "running"
    candidate.attempts += 1
    candidate.lease_until = now + timedelta(seconds=30)
    record(db, candidate, "claimed")
    return candidate.id, candidate.attempts


def finish(db: Session, task_id: int, attempt: int, result: str | None) -> bool:
    task = db.scalar(select(Task).where(Task.id == task_id).with_for_update())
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
        task.status = "done"
        task.result = result
        db.add(InternalMessage(task_id=task.id, body=result))
        record(db, task, "done")
    return True
