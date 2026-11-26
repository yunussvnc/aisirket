import json
import os
import time

import httpx
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from backend.gateway import AtlasPlan, Gateway, MockPlanner, OllamaPlanner
from backend.models import Goal, Task
from backend.workflow import claim, finish


def run_once(engine: Engine, gateway: Gateway | None = None) -> bool:
    gateway = gateway or Gateway(MockPlanner())
    with Session(engine) as db, db.begin():
        work = claim(db)
    if work is None:
        return False
    task_id, attempt = work
    with Session(engine) as db, db.begin():
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        result: str | None = None
        try:
            match task.kind:
                case "mock_plan":
                    plan, source = gateway.plan_with_source(goal.instruction)
                    # The goal stores the original instruction, so the queue artifact
                    # stores the actionable plan steps without duplicating it.
                    steps = [step.model_dump() for step in plan.steps]
                    result = f"[{source}] " + json.dumps(
                        {"steps": steps, "external_execution": False}, ensure_ascii=False
                    )
                case "mock_review":
                    parent = db.get_one(Task, task.depends_on)
                    if parent.result and parent.result.startswith(("[MOCK] ", "[OLLAMA] ")):
                        label, payload = parent.result.split(" ", 1)
                        AtlasPlan.model_validate({
                            "objective": goal.instruction,
                            **json.loads(payload),
                        })
                        result = f"{label} Plan şeması doğrulandı. Harici işlem yapılmadı."
        except (ValidationError, ValueError):
            pass
        finish(db, task_id, attempt, result if result is None or len(result) <= 2200 else None)
    return True


if __name__ == "__main__":
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    with httpx.Client(base_url="http://127.0.0.1:11434", timeout=10, trust_env=False) as client:
        model = os.environ.get("OLLAMA_MODEL")
        gateway = Gateway(MockPlanner(), OllamaPlanner(model, client) if model else None)
        while True:
            if not run_once(engine, gateway):
                time.sleep(1)
