from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.finance import report
from backend.models import Business, ConversationMessage, Lead, Opportunity
from backend.pilot import pilot_snapshot


def department_evidence(db: Session, company_id: int, name: str) -> dict[str, object]:
    if name == "Finans":
        return dict(report(db, company_id))
    if name == "İş ve Freelance Fırsatları":
        return {"recorded_opportunities": db.scalar(select(func.count()).select_from(Opportunity).where(
            Opportunity.company_id == company_id
        ))}
    if name == "Müşteri Hizmetleri":
        return {"recorded_mock_messages": db.scalar(select(func.count()).select_from(ConversationMessage)
                .join(Lead).join(Business).where(Business.company_id == company_id))}
    return dict(pilot_snapshot(db, company_id)["observed"])
