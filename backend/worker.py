import json
import os
import time
from datetime import UTC, datetime

import httpx
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from backend.evren import EvrenClient, approved_model, read_config
from backend.gateway import AtlasPlan, Gateway, MockPlanner, OllamaPlanner
from backend.models import Department, DepartmentAssignment, Goal, Operations, ProviderUsage, Task
from backend.workflow import claim, finish, lock_operations


def evren_plan(
    engine: Engine, gateway: Gateway, client: EvrenClient, model: str, task_id: int, attempt: int,
) -> AtlasPlan | None:
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        company_ops = db.get(Operations, goal.company_id)
        previous = db.get(ProviderUsage, task_id)
        if (task.kind != "mock_plan" or task.status != "running" or task.attempts != attempt
                or task.lease_until is None or task.lease_until <= datetime.now(UTC)
                or (company_ops is not None and company_ops.stopped) or previous is not None):
            return None
        instruction = goal.instruction
        db.add(ProviderUsage(task_id=task_id, model=model, status="attempted"))
    outcome = gateway.plan_evren(client, model, instruction)
    with Session(engine) as db, db.begin():
        row = db.get_one(ProviderUsage, task_id)
        row.status = outcome.status
        if outcome.usage is not None:
            row.prompt_tokens = outcome.usage.prompt_tokens
            row.completion_tokens = outcome.usage.completion_tokens
            row.total_tokens = outcome.usage.total_tokens
    return outcome.plan


def run_once(
    engine: Engine, gateway: Gateway | None = None,
    evren: tuple[EvrenClient, str] | None = None,
) -> bool:
    gateway = gateway or Gateway(MockPlanner())
    with Session(engine) as db, db.begin():
        work = claim(db)
    if work is None:
        return False
    task_id, attempt = work
    external = evren_plan(engine, gateway, *evren, task_id, attempt) if evren else None
    with Session(engine) as db, db.begin():
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        result: str | None = None
        try:
            match task.kind:
                case "mock_plan":
                    plan, source = (external, "EVREN") if external else gateway.plan_with_source(goal.instruction)
                    # The goal stores the original instruction, so the queue artifact
                    # stores the actionable plan steps without duplicating it.
                    steps = [step.model_dump() for step in plan.steps]
                    result = f"[{source}] " + json.dumps(
                        {"steps": steps, "external_execution": False}, ensure_ascii=False
                    )
                case "mock_review":
                    parent = db.get_one(Task, task.depends_on)
                    if parent.result and parent.result.startswith(("[MOCK] ", "[OLLAMA] ", "[EVREN] ")):
                        label, payload = parent.result.split(" ", 1)
                        AtlasPlan.model_validate({
                            "objective": goal.instruction,
                            **json.loads(payload),
                        })
                        result = f"{label} Plan şeması doğrulandı. Harici işlem yapılmadı."
        except (ValidationError, ValueError):
            pass
        if external:
            lock_operations(db)
        bounded_result = result if result is None or len(result) <= 2200 else None
        if external and bounded_result:
            departments = {row.name: row.id for row in db.scalars(
                select(Department).where(Department.company_id == goal.company_id)
            )}
            if any(step.department not in departments for step in external.steps):
                bounded_result = None
        if finish(db, task_id, attempt, bounded_result) and external and bounded_result:
            for number, step in enumerate(external.steps, 1):
                db.add(DepartmentAssignment(
                    task_id=task_id, department_id=departments[step.department], step=number,
                    instruction=step.action,
                ))
    return True


if __name__ == "__main__":
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    with (
        httpx.Client(base_url="http://127.0.0.1:11434", timeout=10, trust_env=False) as client,
        httpx.Client() as evren_http,
    ):
        model = os.environ.get("OLLAMA_MODEL")
        gateway = Gateway(MockPlanner(), OllamaPlanner(model, client) if model else None)
        while True:
            config = read_config()
            evren_model = approved_model(config, datetime.now(UTC))
            active = (EvrenClient(evren_http, config["EVREN_API_KEY"]), evren_model) if evren_model else None
            if not run_once(engine, gateway, active):
                time.sleep(1)
