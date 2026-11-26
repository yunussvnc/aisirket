from pydantic import BaseModel, Field
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from backend.models import Budget, Business, FinanceEntry, Lead, Proposal


class BudgetInput(BaseModel):
    limit_kurus: int = Field(ge=0, le=2_000_000_000, strict=True)


class AmountInput(BaseModel):
    reference: str = Field(min_length=1, max_length=120, pattern=r"^[A-Za-z0-9_.-]+$")
    amount_kurus: int = Field(gt=0, le=2_000_000_000, strict=True)


def lock_budget(db: Session, company_id: int) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(731526, :company_id)"), {"company_id": company_id})


def totals(db: Session, company_id: int) -> dict[str, int]:
    sums = {kind: amount for kind, amount in db.execute(
        select(FinanceEntry.kind, func.sum(FinanceEntry.amount_kurus))
        .where(FinanceEntry.company_id == company_id).group_by(FinanceEntry.kind)
    )}
    budget = db.get(Budget, company_id)
    limit = budget.limit_kurus if budget else 0
    spent = sums.get("expense", 0)
    reserved = sums.get("reserved", 0)
    received = sums.get("payment", 0)
    return {
        "limit_kurus": limit, "reserved_kurus": reserved, "spent_kurus": spent,
        "received_kurus": received, "available_kurus": limit - spent - reserved,
        "net_cash_kurus": received - spent,
    }


def report(db: Session, company_id: int) -> dict[str, int]:
    latest = (
        select(Proposal.lead_id, func.max(Proposal.id).label("proposal_id"))
        .join(Lead).join(Business).where(Business.company_id == company_id, Lead.status != "opted_out")
        .group_by(Proposal.lead_id).subquery()
    )
    potential = db.scalar(
        select(func.coalesce(func.sum(Proposal.price_kurus), 0))
        .join(latest, latest.c.proposal_id == Proposal.id)
        .where(Proposal.status.in_(("awaiting_approval", "approved")))
    )
    return {**totals(db, company_id), "potential_kurus": int(potential or 0)}
