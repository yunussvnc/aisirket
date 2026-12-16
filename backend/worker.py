import json
import logging
import os
import time
from datetime import UTC, datetime

import httpx
from pydantic import ValidationError
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import Session

from backend.department_work import department_evidence
from backend.evren import Outcome, EvrenClient, approved_model, read_config, thinking_setting
from backend.gateway import AtlasPlan, Gateway, MockPlanner, OllamaPlanner
from backend.llm_gateway import GatewayAgentProvider, LlmGateway, parse_ai_config, read_ai_config
from backend.models import Department, DepartmentAssignment, Goal, Operations, ProviderUsage, Task
from backend.token_budget import permits_call
from backend.workflow import claim, finish, lock_operations
from backend import autopilot, meetings, schedules, site_leads, workforce, social, social_auto, social_dm
from backend.agent_provider import AgentProvider, MockAgentProvider

logger = logging.getLogger("aisirket.worker")


def log_event(event: str, **fields: int | str | None) -> None:
    logger.info(json.dumps({"event": event, **fields}))


def evren_plan(
    engine: Engine, gateway: Gateway, client: EvrenClient, model: str, task_id: int, attempt: int,
) -> Outcome | None:
    with Session(engine) as db, db.begin():
        lock_operations(db)
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        company_ops = db.get(Operations, goal.company_id)
        previous = db.get(ProviderUsage, task_id)
        assignment = db.scalar(select(DepartmentAssignment).where(
            DepartmentAssignment.execution_task_id == task_id
        )) if task.kind == "department_execute" else None
        if (task.kind not in {"mock_plan", "department_execute"} or task.status != "running" or task.attempts != attempt
                or task.lease_until is None or task.lease_until <= datetime.now(UTC)
                or (company_ops is not None and company_ops.stopped) or previous is not None):
            return None
        if task.kind == "department_execute" and (assignment is None or assignment.status != "assigned"):
            return None
        department_id = assignment.department_id if assignment else None
        if not permits_call(db, goal.company_id, department_id):
            return None
        if assignment is None:
            instruction = goal.instruction
            evidence = None
        else:
            department = db.get_one(Department, assignment.department_id)
            instruction = assignment.instruction
            evidence = department_evidence(db, goal.company_id, department.name)
        db.add(ProviderUsage(task_id=task_id, model=model, status="attempted"))
    log_event("evren_started", task_id=task_id, attempt=attempt)
    outcome = (gateway.plan_evren(client, model, instruction) if evidence is None
               else gateway.run_department(client, model, instruction, evidence))
    with Session(engine) as db, db.begin():
        row = db.get_one(ProviderUsage, task_id)
        row.status = outcome.status
        if outcome.usage is not None:
            row.prompt_tokens = outcome.usage.prompt_tokens
            row.completion_tokens = outcome.usage.completion_tokens
            row.total_tokens = outcome.usage.total_tokens
        if outcome.diagnostic is not None:
            row.http_status = outcome.diagnostic.http_status
            row.request_id = outcome.diagnostic.request_id
            row.error_code = outcome.diagnostic.error_code
            row.error_message = outcome.diagnostic.error_message
    log_event("evren_finished", task_id=task_id, status=outcome.status,
              **(outcome.diagnostic.as_dict() if outcome.diagnostic is not None else {}))
    return outcome


PIPELINE_TICK_SECONDS = 15
_last_pipeline_tick = 0.0
_last_social_tick = 0.0
_last_site_leads_tick = 0.0


def site_leads_tick(engine: Engine) -> bool:
    """Site formunu CRM'e aktarır; 15 dakikada bir, hata worker'ı durdurmaz."""
    global _last_site_leads_tick
    if not site_leads.enabled():
        return False
    if time.monotonic() - _last_site_leads_tick < site_leads.SYNC_SECONDS:
        return False
    _last_site_leads_tick = time.monotonic()
    try:
        return site_leads.sync_site_leads(engine) > 0
    except Exception as error:
        log_event("site_leads_tick_failed", error_type=type(error).__name__)
        return False


def pipeline_tick(engine: Engine) -> bool:
    """Satış hattı zamanlayıcısı en çok 15 saniyede bir çalışır; hata worker'ı durdurmaz."""
    global _last_pipeline_tick
    if time.monotonic() - _last_pipeline_tick < PIPELINE_TICK_SECONDS:
        return False
    _last_pipeline_tick = time.monotonic()
    try:
        return autopilot.tick(engine)
    except Exception as error:
        log_event("pipeline_tick_failed", error_type=type(error).__name__)
        return False


def run_once(
    engine: Engine, gateway: Gateway | None = None,
    evren: tuple[EvrenClient, str] | None = None,
    agents: AgentProvider | None = None,
) -> bool:
    gateway = gateway or Gateway(MockPlanner())
    site_leads_tick(engine)
    global _last_social_tick
    if time.monotonic() - _last_social_tick >= 10:
        _last_social_tick = time.monotonic()
        try:
            social_dm.enqueue(engine)
            social_auto.top_up_schedule(engine)
            social_auto.top_up_stories(engine)
            social.publish_due(engine)
        except Exception as error:
            log_event("social_tick_failed", error_type=type(error).__name__)
    with Session(engine) as db, db.begin():
        work = claim(db)
        kind = db.get_one(Task, work[0]).kind if work else None
    if work is None:
        workforce.sweep(engine)  # toplantı görevlerini de mutabakata alır
        pipeline_worked = pipeline_tick(engine)  # otomatik satış hattı (SALES_PIPELINE_ENABLED=1 değilse boş)
        try:  # planlı operasyonlar: yalnız patronun açtığı zamanlamalar; hata worker'ı durdurmaz
            return schedules.run_due_schedules(engine) > 0 or pipeline_worked
        except Exception as error:
            log_event("schedule_tick_failed", error_type=type(error).__name__)
            return pipeline_worked
    task_id, attempt = work
    log_event("task_claimed", task_id=task_id, attempt=attempt)
    if kind == social_dm.KIND:
        social_dm.run_task(engine, agents or MockAgentProvider(), task_id, attempt)
        return True
    if kind in meetings.KINDS:
        meetings.run_task(engine, agents or MockAgentProvider(), task_id, attempt, kind)
        return True
    if kind in workforce.KINDS:
        # Ajanlar yalnız gerçek iş öğesi yürütülürken sağlayıcı çağırır.
        workforce.run_task(engine, agents or MockAgentProvider(), task_id, attempt, kind)
        return True
    outcome = evren_plan(engine, gateway, *evren, task_id, attempt) if evren else None
    external = outcome.plan if outcome else None
    with Session(engine) as db, db.begin():
        task = db.get_one(Task, task_id)
        goal = db.get_one(Goal, task.goal_id)
        if task.kind == "department_execute":
            lock_operations(db)
            assignment = db.scalar(select(DepartmentAssignment).where(
                DepartmentAssignment.execution_task_id == task_id
            ).with_for_update())
            if assignment is not None and assignment.status == "assigned":
                success = outcome is not None and outcome.output is not None
                output = (outcome.output.result if outcome and outcome.output else
                          f"EVREN çalışması sonuçlanmadı: {outcome.status}" if outcome else
                          "Doğrulanmış ücretsiz EVREN erişimi veya kullanılabilir token bütçesi yok.")
                if finish(db, task_id, attempt, output, terminal_failure=not success):
                    assignment.status = "completed" if success else "failed"
                    assignment.output = output
                    log_event("department_finalized", task_id=task_id, status=assignment.status)
            return True
        result: str | None = None
        try:
            match task.kind:
                case "mock_plan":
                    plan, source = (external, "EVREN") if external else gateway.plan_with_source(goal.instruction)
                    # The goal stores the original instruction, so the queue artifact
                    # stores the actionable plan steps without duplicating it.
                    steps = [step.model_dump() for step in plan.steps]
                    log_event("atlas_plan", task_id=task_id, source=source,
                              evren_status=outcome.status if outcome else "not_called")
                    result = f"[{source}] " + json.dumps(
                        {"steps": steps, "external_execution": False}, ensure_ascii=False
                    )
                case "mock_review":
                    parent = db.get_one(Task, task.depends_on)
                    if parent.result and parent.result.startswith(("[MOCK] ", "[OLLAMA] ", "[EVREN] ")):
                        label, payload = parent.result.split(" ", 1)
                        AtlasPlan.model_validate({"objective": goal.instruction, **json.loads(payload)})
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


def select_agents(values: dict[str, str], now: datetime) -> AgentProvider:
    """Kullanılabilir en az bir sağlayıcı varsa ortak geçit, yoksa MOCK ajan sağlayıcısı."""
    config = parse_ai_config(values)
    if config.usable_providers(now):
        return GatewayAgentProvider(LlmGateway(config))
    return MockAgentProvider()


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
    if schedules.check_timezone_data() is not None:  # planlı işler çalışmaz; worker diğer işleri sürdürür
        log_event("tzdata_missing", detail="Planlı işler için tzdata gerekli")
    with httpx.Client(base_url="http://127.0.0.1:11434", timeout=10, trust_env=False) as client:
        model = os.environ.get("OLLAMA_MODEL")
        gateway = Gateway(MockPlanner(), OllamaPlanner(model, client) if model else None)
        while True:
            config = read_config()
            evren_model = approved_model(config, datetime.now(UTC))
            active = (EvrenClient(config["EVREN_API_KEY"], thinking=thinking_setting(config)), evren_model) if evren_model else None
            agents = select_agents(read_ai_config(), datetime.now(UTC))
            if not run_once(engine, gateway, active, agents):
                time.sleep(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.INFO)
    try:
        main()
    except Exception as error:
        log_event("worker_stopped", error_type=type(error).__name__)
        raise SystemExit(1) from None
