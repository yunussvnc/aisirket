"""Satış hattı zamanlayıcısı: worker boştayken çağrılır; hafta içi İstanbul saatine göre aşamaları sırayla çalıştırır.

09:00 keşif ve 10:00 zenginleştirme (her gün), 11:00 taslak, 11:30-17:00 gönderim (Atlas kapısından geçenler), 18:00 rapor;
gelen kutusu 30 dakikada bir. `SALES_PIPELINE_ENABLED=1` değilse hiçbir şey yapmaz.
"""

import logging
from datetime import UTC, datetime

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from backend import inbox, manual_digest, pipeline, pipeline_report
from backend.models import Company

log = logging.getLogger("autopilot")
RESEARCH_AT, ENRICH_AT, DRAFT_AT, REPORT_AT = (9, 0), (10, 0), (11, 0), (18, 0)


def tick_company(engine: Engine, company_id: int, now: datetime) -> bool:
    """Bu çağrıda iş yapıldıysa True."""
    with Session(engine) as db, db.begin():
        state = pipeline.get_state(db, company_id)
        stopped, held = pipeline.operations_stopped(db, company_id), pipeline.paused(state)
    if stopped:
        return False
    moment = pipeline.local(now)
    clock = (moment.hour, moment.minute)
    # Yeni yanıtlar/çıkışlar, kuyruktaki takip mesajlarından önce uygulanır.
    worked = inbox.run_inbox(engine, company_id, now) is not None
    if not held:
        # Keşif ve zenginleştirme kimseye yazmaz; hafta sonu da çalışır ki pazartesi paketi dolu gelsin.
        for stage, at, work in (
            ("research", RESEARCH_AT, lambda: pipeline.research(engine, company_id, now)),
            ("enrich", ENRICH_AT, lambda: pipeline.enrich(engine, company_id, now)),
        ):
            if clock >= at and pipeline.run_stage(engine, company_id, stage, now, work) is not None:
                worked = True
    if pipeline.is_workday(now) and not held:
        if clock >= DRAFT_AT and pipeline.run_stage(
                engine, company_id, "draft", now, lambda: pipeline.draft(engine, company_id, now)) is not None:
            worked = True
        decided = pipeline.review(engine, company_id, now)
        worked |= bool(decided["approved"] or decided["rejected"])
        worked |= pipeline.send_next(engine, company_id, now) == "sent"
    if pipeline.is_workday(now) and clock >= REPORT_AT and pipeline_report.run_report(engine, company_id, now) is not None:
        worked = True
    if pipeline.is_workday(now) and clock >= REPORT_AT and manual_digest.run_digest(engine, company_id, now) is not None:
        worked = True
    return worked


def tick(engine: Engine, now: datetime | None = None) -> bool:
    if not pipeline.enabled():
        return False
    now = now or datetime.now(UTC)
    with Session(engine) as db:
        company_ids = list(db.scalars(select(Company.id)))
    worked = False
    for company_id in company_ids:
        try:
            worked |= tick_company(engine, company_id, now)
        except Exception as error:  # bir şirketin hatası worker'ı durdurmaz
            log.warning("autopilot tick failed (%s)", type(error).__name__)
    return worked
