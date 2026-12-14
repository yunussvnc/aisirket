"""Ortaklık taslağı ve vaka şablonu API'si (P1).

Hiçbir uç nokta dış mesaj göndermez: ortaklık teklifi yalnız onay bekleyen
taslak olarak yazılır; gönderim mevcut onay akışında patron tarafından yapılır.
"""

from collections.abc import Callable, Iterator
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import partnership
from backend.models import Business, Lead, OutreachDraft, User


class PartnerDraftInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    business_id: int = Field(gt=0)
    partner_type: Literal["muhasebe", "tedarikci", "matbaa"]
    commission_kurus: int = Field(
        default=300_000,
        ge=partnership.COMMISSION_MIN_KURUS,
        le=partnership.COMMISSION_MAX_KURUS,
        strict=True,
    )


class CaseStudyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(default="", max_length=120)
    sector: str = Field(default="", max_length=80)
    before: dict[str, str] = Field(default_factory=dict, max_length=6)
    after: dict[str, str] = Field(default_factory=dict, max_length=6)
    evidence_note: str = Field(default="", max_length=300)
    verified: bool = False
    customer_permission: bool = False


def _recipient(business: Business) -> tuple[str, str] | None:
    data = business.data if isinstance(business.data, dict) else {}
    email = str(data.get("email") or "").strip().lower()
    if "@" in email and len(email) <= 254:
        return "email", email
    digits = "".join(character for character in str(data.get("phone") or "") if character.isdigit())
    if len(digits) == 10 and digits.startswith("5"):
        return "whatsapp", "+90" + digits
    if len(digits) == 12 and digits.startswith("90"):
        return "whatsapp", "+" + digits
    return None


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    @app.get("/api/partnership/templates")
    def templates(db: Db, user: Patron) -> dict[str, object]:
        return {
            "partners": partnership.PARTNER_TYPES,
            "commission_min_kurus": partnership.COMMISSION_MIN_KURUS,
            "commission_max_kurus": partnership.COMMISSION_MAX_KURUS,
            "case_study_skeleton": partnership.case_study_skeleton(),
            "note": "Ortaklık taslakları onay bekler; otomatik gönderim yapılmaz.",
        }

    @app.post("/api/partnership/drafts", status_code=201)
    def create_partner_draft(payload: PartnerDraftInput, db: Db, user: Patron) -> dict[str, object]:
        business = db.scalar(
            select(Business).where(Business.id == payload.business_id, Business.company_id == user.company_id)
        )
        if business is None:
            raise HTTPException(404, "İşletme bulunamadı")
        lead = db.scalar(select(Lead).where(Lead.business_id == business.id))
        if lead is not None and lead.status == "opted_out":
            raise HTTPException(409, "İletişim izni kapatılmış işletmeye taslak oluşturulamaz")
        existing = db.scalar(
            select(OutreachDraft).where(
                OutreachDraft.company_id == user.company_id,
                OutreachDraft.business_id == business.id,
                OutreachDraft.source == "partner",
            )
        )
        if existing is not None:
            raise HTTPException(409, "Bu işletme için ortaklık taslağı zaten var")
        recipient = _recipient(business)
        if recipient is None:
            raise HTTPException(422, "İşletme kaydında e-posta veya telefon yok")
        data = business.data if isinstance(business.data, dict) else {}
        name = str(data.get("company") or data.get("name") or "Merhaba")
        try:
            message = partnership.build_partner_message(
                name, payload.partner_type, payload.commission_kurus,
            )
        except ValueError as error:
            raise HTTPException(400, str(error)) from None
        channel, address = recipient
        draft = OutreachDraft(
            company_id=user.company_id,
            business_id=business.id,
            lead_id=lead.id if lead is not None else None,
            channel=channel,
            subject=message["subject"],
            body=message["body"],
            source="partner",
            opt_out_line=partnership.OPT_OUT_LINE,
            status="awaiting_approval",
            consent_confirmed=False,
            recipient=address,
            recipient_source="kayıt",
            created_by="patron",
        )
        db.add(draft)
        db.commit()
        return {
            "id": draft.id,
            "status": draft.status,
            "channel": channel,
            "recipient": address,
            "subject": draft.subject,
            "body": draft.body,
            "consent_confirmed": draft.consent_confirmed,
        }

    @app.post("/api/partnership/case-study")
    def create_case_study(payload: CaseStudyInput, db: Db, user: Patron) -> dict[str, object]:
        before = {str(key): str(value) for key, value in payload.before.items()}
        after = {str(key): str(value) for key, value in payload.after.items()}
        return partnership.build_case_study(
            title=payload.title,
            sector=payload.sector,
            before=before,
            after=after,
            evidence_note=payload.evidence_note,
            verified=payload.verified,
            customer_permission=payload.customer_permission,
        )
