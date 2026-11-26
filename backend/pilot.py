from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from backend.models import Business, Lead, Proposal

TARGETS = {"verified_businesses": 100, "qualified_leads": 20, "proposal_drafts": 10}


def pilot_snapshot(db: Session, company_id: int) -> dict[str, dict[str, int]]:
    sourced = (
        select(Business.id)
        .where(
            Business.company_id == company_id,
            Business.source.in_(("manual", "csv", "serpapi")),
            Business.data["source_url"].as_string().is_not(None),
            ~func.lower(Business.data["name"].as_string()).startswith("[yerel test]"),
        )
    )
    verified = sourced.where(
        Business.data["verification"].as_string() == "verified",
        Business.data["lawful_processing"].as_string() == "reviewed",
    )
    candidates = select(Lead.id).where(Lead.business_id.in_(verified), Lead.status != "opted_out")
    observed = {
        "sourced_businesses": db.scalar(select(func.count()).select_from(sourced.subquery())) or 0,
        "verified_businesses": db.scalar(select(func.count()).select_from(verified.subquery())) or 0,
        "qualified_leads": db.scalar(select(func.count()).select_from(Lead)
                                    .where(Lead.id.in_(candidates), Lead.status == "qualified")) or 0,
        "proposal_drafts": db.scalar(select(func.count(distinct(Proposal.lead_id)))
                                     .where(Proposal.lead_id.in_(candidates),
                                            Proposal.status.in_(("awaiting_approval", "approved")))) or 0,
    }
    return {"targets": TARGETS, "observed": observed}
