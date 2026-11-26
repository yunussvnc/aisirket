import os
import time

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from backend.models import Goal, Task
from backend.workflow import claim, finish


def run_once(engine: Engine) -> bool:
    with Session(engine) as db, db.begin():
        work = claim(db)
    if work is None:
        return False
    task_id, attempt = work
    with Session(engine) as db, db.begin():
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        result: str | None
        match task.kind:
            case "mock_plan":
                result = f"[MOCK] Hedef incelendi: {goal.instruction}"
            case "mock_review":
                result = "[MOCK] Plan kaydı alındı. Harici işlem yapılmadı."
            case _:
                result = None
        finish(db, task_id, attempt, result)
    return True


if __name__ == "__main__":
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    while True:
        if not run_once(engine):
            time.sleep(1)
