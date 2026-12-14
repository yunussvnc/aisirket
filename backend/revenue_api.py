"""Gelir paneli API'si (P1). Patron oturumu ve şirket kapsamı zorunludur."""

from collections.abc import Callable, Iterator
from typing import Annotated

from fastapi import Depends, FastAPI, Query
from sqlalchemy.orm import Session

from backend import revenue
from backend.models import User


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    @app.get("/api/revenue")
    def revenue_report(
        db: Db, user: Patron, days: int = Query(default=30, ge=1, le=365),
    ) -> dict[str, object]:
        return revenue.report(db, user.company_id, days)
