"""Satış hattı paneli: durum kartı ve acil durdurma anahtarı. Yalnız patron oturumu ve şirket kapsamı."""

import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from backend import outreach, pipeline, pipeline_report
from backend.models import User


class Switch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    paused: bool


class AutoSend(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool


def status_view(db: Session, company_id: int, now: datetime) -> dict[str, object]:
    state = pipeline.get_state(db, company_id)
    if not pipeline.enabled():
        label = "disabled"
    elif pipeline.paused(state):
        label = "paused"
    else:
        label = "running"
    return {
        "state": label, "env_enabled": pipeline.enabled(), "kill_switch": state.kill_switch,
        "auto_paused": state.auto_paused,
        "auto_send": pipeline.auto_send_on(state), "auto_send_env": os.environ.get("SALES_AUTO_SEND_ENABLED") == "1", "pause_reason": state.pause_reason,
        "next_send_at": state.next_send_at.isoformat() if state.next_send_at else None, "last_error": state.last_error,
        "daily_limit": outreach.daily_limit(), "in_send_window": pipeline.in_send_window(now),
        "today": pipeline_report.today_counts(db, company_id, now), "last_report": pipeline_report.last_report(db, company_id),
    }


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def guard(request: Request, user: Patron) -> None:
        if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
            raise HTTPException(403, "Çapraz site isteği reddedildi")
        if not request.headers.get("content-type", "").lower().startswith("application/json"):
            raise HTTPException(415, "İçerik türü application/json olmalı")

    Guard = Annotated[None, Depends(guard)]

    @app.get("/api/sales-pipeline")
    def pipeline_status(db: Db, user: Patron) -> dict[str, object]:
        view = status_view(db, user.company_id, datetime.now(UTC))
        db.commit()
        return view

    @app.post("/api/sales-pipeline/switch")
    def pipeline_switch(payload: Switch, db: Db, user: Patron, _: Guard) -> dict[str, object]:
        """paused=true: acil durdurma (hiçbir şey gönderilmez/üretilmez). paused=false: devam; otomatik duraklatma da kalkar."""
        state = pipeline.get_state(db, user.company_id)
        state.kill_switch = payload.paused
        if not payload.paused:
            state.auto_paused, state.pause_reason = False, None
        state.updated_at = datetime.now(UTC)
        db.commit()
        return status_view(db, user.company_id, datetime.now(UTC))

    @app.post("/api/sales-pipeline/auto-send")
    def pipeline_auto_send(payload: AutoSend, db: Db, user: Patron, _: Guard) -> dict[str, object]:
        """Otomatik gönderim anahtarı (hattın geri kalanından ayrı; varsayılan kapalı)."""
        state = pipeline.get_state(db, user.company_id)
        state.auto_send, state.updated_at = payload.enabled, datetime.now(UTC)
        db.commit()
        return status_view(db, user.company_id, datetime.now(UTC))
