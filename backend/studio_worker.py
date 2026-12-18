"""Animasyon Stüdyosu worker'ı: seslendirme, render ve onaylı YouTube yüklemelerini sırayla işler.

Render ağır CPU işi olduğu için ana worker'dan ayrı süreçte ve ayrı imajda çalışır.
"""
import logging
import os
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.studio.pipeline import recover, run_once

logger = logging.getLogger("studio_worker")
IDLE_SECONDS = 5


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
    with Session(engine) as db:
        recovered = recover(db)
        db.commit()
    logger.info("studio_worker_started recovered=%s", recovered)
    while True:
        with Session(engine) as db:
            project_id = run_once(db)
        if project_id is None:
            time.sleep(IDLE_SECONDS)
        else:
            logger.info("studio_project_processed id=%s", project_id)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
