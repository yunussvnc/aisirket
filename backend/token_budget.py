from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.evren import MAX_REPORTED_TOKENS
from backend.models import DailyTokenBudget, DepartmentAssignment, Goal, ProviderUsage, Task


def daily_usage(db: Session, company_id: int, department_id: int | None = None) -> dict[str, int]:
    start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    query = select(
        # Geçit satırları (reserved_tokens dolu) bilinmeyen kullanımda rezervasyonları kadar sayılır;
        # rezervasyonsuz eski satırlar MAX_REPORTED_TOKENS sayılmaya devam eder.
        func.coalesce(func.sum(func.coalesce(ProviderUsage.total_tokens, ProviderUsage.reserved_tokens)), 0),
        func.count().filter(ProviderUsage.total_tokens.is_(None), ProviderUsage.reserved_tokens.is_(None)),
    ).select_from(ProviderUsage).join(Task).join(Goal).where(
        Goal.company_id == company_id, ProviderUsage.created_at >= start,
        ProviderUsage.created_at < start + timedelta(days=1),
    )
    if department_id is not None:
        query = query.join(DepartmentAssignment, DepartmentAssignment.execution_task_id == Task.id).where(
            DepartmentAssignment.department_id == department_id
        )
    reported, unknown = db.execute(query).one()
    budget = db.get(DailyTokenBudget, (company_id, department_id or 0))
    return {
        "reported_tokens": int(reported), "unconfirmed_calls": int(unknown),
        "reserved_tokens": int(unknown) * MAX_REPORTED_TOKENS,
        "limit_tokens": budget.limit_tokens if budget else 0,
    }


def permits_call(db: Session, company_id: int, department_id: int | None = None) -> bool:
    scopes = (None,) if department_id is None else (None, department_id)
    for scope in scopes:
        usage = daily_usage(db, company_id, scope)
        if usage["reported_tokens"] + usage["reserved_tokens"] + MAX_REPORTED_TOKENS > usage["limit_tokens"]:
            return False
    return True
