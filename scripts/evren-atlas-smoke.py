"""Prepare, or explicitly approve, one isolated Atlas inference attempt.

Run inside the pinned production worker image. The operator must stop every
daemon worker before execution and restart them in a shell ``finally``/trap.
For example, send this file to:
  server-compose.sh run --rm --no-deps -T --entrypoint python worker - --prepare
Execution additionally requires --execute-once --approval ONE_ZERO_CR_ATLAS_POST
--daemon-stopped-checked. No persistent setting or token budget is changed.
"""

import argparse
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
import json
import os
import time as clock


MODEL = "deepseek-v4.1-flash"
PROMPT = (
    "[EVREN TEST] Dış işlem yapmadan, yalnız Pazarlama ve Finans için birer kısa "
    "iç plan adımı öner. Gerçek müşteri verisi kullanma."
)
APPROVAL = "ONE_ZERO_CR_ATLAS_POST"
RESERVATION = 8000
OUTPUT_LIMIT = 800


class SafetyError(Exception):
    """Fail closed without printing credentials or request details."""


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise SafetyError(reason)


def require_unused_smoke(existing_goal_id: int | None) -> None:
    """An existing exact-prompt goal consumes this test across processes."""
    require(existing_goal_id is None, "This smoke test already has a durable goal; retry forbidden")


def require_expected_claim(claimed: tuple[int, int] | None, expected_id: int) -> tuple[int, int]:
    require(claimed is not None and claimed[0] == expected_id,
            "Unexpected task claim; transaction rolled back")
    return claimed


def decimal_value(value: object) -> Decimal:
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise SafetyError("Invalid credit or price value") from None
    require(result.is_finite(), "Non-finite credit or price value")
    return result


def integer_value(value: object) -> int:
    require(isinstance(value, int) and not isinstance(value, bool), "Missing integer quota")
    return value


def validate_live_metadata(model: dict, quota: dict, terms: dict, now: datetime) -> datetime:
    """Return a short in-memory grant only after fresh zero-price GETs."""
    require(model.get("id") == MODEL and model.get("task") == "chat", "Wrong chat model")
    require(model.get("capabilities", {}).get("response_format") is True, "JSON mode unavailable")
    pricing = model.get("pricing") or {}
    require(pricing.get("currency") == "CR", "Unverified price currency")
    for name in ("prompt_token_price", "completion_token_price"):
        require(decimal_value(pricing.get(name)) == 0, "Non-zero or missing model price")
    try:
        # A date has no published timezone/cutoff precision. Use UTC start of
        # that day, rather than assuming the whole final day is free.
        cutoff = datetime.combine(date.fromisoformat(pricing.get("free_until", "")), time(), UTC)
    except (TypeError, ValueError):
        raise SafetyError("Unverified free-access cutoff") from None
    require(cutoff > now + timedelta(minutes=15), "Free-access window too short")
    require(terms.get("accepted") is True, "Current terms not accepted")
    require(integer_value(terms.get("current_version")) > 0, "Unverified terms version")
    require(decimal_value(quota.get("held_cr")) == 0, "In-flight credit holds exist")
    require(decimal_value(quota.get("remaining_cr")) >= 0, "Invalid remaining credit")
    require(integer_value(quota.get("concurrent_requests")) == 0, "Other provider requests active")
    require(quota.get("model") == MODEL, "Wrong model quota")
    require(integer_value(quota.get("model_concurrent_requests")) == 0, "Other model requests active")
    require(integer_value(quota.get("daily_remaining_tokens")) >= RESERVATION, "Daily quota insufficient")
    available = integer_value(quota.get("cap")) - integer_value(quota.get("used_tokens"))
    require(available >= RESERVATION, "Sliding-window quota insufficient")
    require(integer_value(quota.get("concurrency_limit")) >= 1, "No concurrency slot")
    share = quota.get("model_concurrency_limit")
    require(share is None or integer_value(share) >= 1, "No model concurrency share")
    return now + timedelta(minutes=15)


class PostGuard:
    """The process can attempt one POST; timeout never refunds this permit."""

    def __init__(self) -> None:
        self.attempts = 0
        self.expires: datetime | None = None

    def check(self, endpoint: str, payload: dict | None, now: datetime) -> None:
        require(self.expires is not None and now < self.expires, "No current execution grant")
        require(self.attempts == 0, "A POST was already attempted; retry forbidden")
        require(endpoint == "/chat/completions", "Unexpected POST endpoint")
        require(isinstance(payload, dict), "Missing inference payload")
        require(payload.get("model") == MODEL, "Unexpected inference model")
        require(payload.get("max_tokens") == OUTPUT_LIMIT, "Unexpected output limit")
        require(payload.get("stream") is False, "Streaming forbidden")
        require(not any(key in payload for key in ("tools", "functions", "evren_tools")), "Tools forbidden")
        messages = payload.get("messages", [])
        require(len(messages) == 2 and messages[1] == {"role": "user", "content": PROMPT}, "Unexpected test prompt")
        self.attempts += 1


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--execute-once", action="store_true")
    parser.add_argument("--approval")
    parser.add_argument("--daemon-stopped-checked", action="store_true")
    parser.add_argument("--company-id", type=int, default=1)
    args = parser.parse_args(argv)
    if args.execute_once:
        require(args.approval == APPROVAL, "Explicit single-POST approval required")
        require(args.daemon_stopped_checked, "Operator must verify all daemon workers stopped")
    require(args.company_id > 0, "Invalid company")
    return args


def run(args: argparse.Namespace) -> int:
    # Deferred imports keep the pure approval/metadata guards testable without
    # SQLAlchemy and keep argument rejection ahead of any network/DB access.
    from sqlalchemy import create_engine, select, text
    from sqlalchemy.orm import Session
    from backend import worker
    from backend.evren import (
        INFERENCE_TIMEOUT_SECONDS, MAX_INPUT_BYTES, MAX_OUTPUT_TOKENS,
        MAX_REPORTED_TOKENS, EvrenClient, approved_model, read_config,
    )
    from backend.gateway import AtlasPlan, MockPlanner
    from backend.models import Company, Goal, Operations, ProviderUsage, Task
    from backend.token_budget import daily_usage, permits_call
    from backend.workflow import TASK_LEASE_SECONDS, create_goal, lock_operations

    require((INFERENCE_TIMEOUT_SECONDS, TASK_LEASE_SECONDS, MAX_OUTPUT_TOKENS, MAX_REPORTED_TOKENS)
            == (120, 180, OUTPUT_LIMIT, RESERVATION), "Unexpected runtime limits")
    require(len(PROMPT.encode("utf-8")) <= MAX_INPUT_BYTES == 4000, "Unexpected input limit")
    config = read_config()
    require(config.get("EVREN_ENABLED") == "false", "Persistent EVREN must remain disabled")
    require(config.get("PAID_API_ENABLED") == "false", "Paid access must remain disabled")
    require(bool(config.get("EVREN_API_KEY")), "Missing API credential")
    require(config.get("EVREN_MODEL") == MODEL, "Unexpected persistent model")
    require(not os.environ.get("OLLAMA_MODEL"), "Unexpected Ollama provider")
    guard = PostGuard()
    timings: list[dict] = []

    class GuardedClient(EvrenClient):
        def request(self, method: str, endpoint: str, payload: dict | None = None) -> object:
            if method != "GET":
                require(method == "POST", "Unexpected HTTP method")
                guard.check(endpoint, payload, datetime.now(UTC))
            started = clock.perf_counter()
            try:
                return super().request(method, endpoint, payload)
            finally:
                timings.append({"method": method, "endpoint": endpoint,
                                "elapsed_ms": round((clock.perf_counter() - started) * 1000, 2)})

    client = GuardedClient(config["EVREN_API_KEY"], trust_env=False)
    model = client.request("GET", "/models/" + MODEL)
    quota_before = client.request("GET", "/quota?model=" + MODEL)
    terms = client.request("GET", "/terms/status")
    require(all(isinstance(item, dict) for item in (model, quota_before, terms)), "Invalid metadata response")
    expires = validate_live_metadata(model, quota_before, terms, datetime.now(UTC))
    engine = create_engine(os.environ["DATABASE_URL"], hide_parameters=True, pool_pre_ping=True,
                           connect_args={"options": "-c statement_timeout=5000 -c lock_timeout=5000"})

    def queue_guard(db: Session, allowed: set[int]) -> None:
        unexpected = db.scalar(select(Task.id).where(
            Task.status.in_(("queued", "running")), Task.id.not_in(allowed)
        ).limit(1))
        require(unexpected is None, "Unrelated unfinished tasks exist")
        scheduled = db.scalar(select(Operations.company_id).where(
            Operations.interval_seconds.is_not(None)
        ).limit(1))
        require(scheduled is None, "A schedule is configured")
        operation = db.get(Operations, args.company_id)
        require(operation is None or not operation.stopped, "Company operations are stopped")

    with Session(engine) as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        require(db.get(Company, args.company_id) is not None, "Company absent")
        existing_goal_id = db.scalar(select(Goal.id).where(
            Goal.company_id == args.company_id, Goal.instruction == PROMPT
        ).order_by(Goal.id).limit(1))
        queue_guard(db, set())
        budget_before = daily_usage(db, args.company_id)
        require(permits_call(db, args.company_id), "Company token budget insufficient")
    mock = AtlasPlan.model_validate(MockPlanner().plan(PROMPT)).model_dump()
    report = {
        "mode": "execute" if args.execute_once else "prepare", "model": MODEL,
        "prompt": PROMPT, "max_output_tokens": OUTPUT_LIMIT,
        "application_reservation_tokens": RESERVATION,
        "inference_timeout_seconds": INFERENCE_TIMEOUT_SECONDS, "task_lease_seconds": TASK_LEASE_SECONDS,
        "reservation_is_provider_billing_cap": False,
        "pricing": model["pricing"], "quota_before": quota_before,
        "terms_accepted": True, "budget_before": budget_before,
        "existing_exact_prompt_goal_id": existing_goal_id,
        "execution_grant_unused": existing_goal_id is None,
        "mock_preview": {"source": "MOCK", "real_inference": False, "plan": mock},
    }
    if not args.execute_once:
        report.update({"approval_pending": True, "post_attempts": 0, "timings": timings})
        print(json.dumps(report, ensure_ascii=False).replace(config["EVREN_API_KEY"], "[GIZLI]"))
        return 0

    # The persistent file is never edited. The short grant exists only in this
    # already-approved one-shot process and expires even if execution is delayed.
    temporary = {**config, "EVREN_ENABLED": "true", "EVREN_ZERO_CR_APPROVED": "true",
                 "EVREN_FREE_VERIFIED_UNTIL": expires.isoformat()}
    require(approved_model(temporary, datetime.now(UTC)) == MODEL, "Execution grant invalid")
    guard.expires = expires
    started = clock.perf_counter()
    with Session(engine) as db, db.begin():
        lock_operations(db)
        # This marker is checked under the same global lock used by other
        # one-shot runners. It blocks a new process even after a timeout or a
        # crash before ProviderUsage was written. Never delete it to retry.
        require_unused_smoke(db.scalar(select(Goal.id).where(
            Goal.company_id == args.company_id, Goal.instruction == PROMPT
        ).order_by(Goal.id).limit(1)))
        queue_guard(db, set())
        require(permits_call(db, args.company_id), "Token budget changed")
        goal = create_goal(db, args.company_id, PROMPT)
        db.flush()
        goal_id = goal.id
        tasks = list(db.scalars(select(Task).where(Task.goal_id == goal_id).order_by(Task.id)))
        require(len(tasks) == 2, "Unexpected goal shape")
        plan_id = next(task.id for task in tasks if task.kind == "mock_plan")
        review_id = next(task.id for task in tasks if task.kind == "mock_review")
    report.update({"goal_id": goal_id, "plan_task_id": plan_id, "review_task_id": review_id})
    original_claim = worker.claim
    expected_id = plan_id
    expected_kind = "mock_plan"

    def claim_only_expected(db: Session) -> tuple[int, int] | None:
        lock_operations(db)
        queue_guard(db, {plan_id, review_id})
        target = db.get_one(Task, expected_id)
        require(target.goal_id == goal_id and target.kind == expected_kind
                and target.status == "queued" and target.attempts == 0 and target.lease_until is None,
                "Target task changed")
        require(db.get_one(Goal, target.goal_id).company_id == args.company_id, "Target company changed")
        require(db.get(ProviderUsage, expected_id) is None, "Target provider attempt already exists")
        claimed = original_claim(db)
        return require_expected_claim(claimed, expected_id)

    worker.claim = claim_only_expected
    failure = None
    try:
        require(worker.run_once(engine, evren=(client, MODEL)), "Plan was not claimed")
        with Session(engine) as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            plan_done = db.get_one(Task, plan_id).status == "done"
        if plan_done:
            expected_id = review_id
            expected_kind = "mock_review"
            require(worker.run_once(engine, evren=None), "Local review was not claimed")
    except Exception as error:
        # Never emit exception text: drivers and transports may include secrets.
        failure = type(error).__name__
    finally:
        worker.claim = original_claim
    report["task_elapsed_ms"] = round((clock.perf_counter() - started) * 1000, 2)
    with Session(engine) as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        task = db.get_one(Task, plan_id)
        usage = db.get(ProviderUsage, plan_id)
        report["result"] = {
            "task_status": task.status, "source": "EVREN" if (task.result or "").startswith("[EVREN] ") else "MOCK" if (task.result or "").startswith("[MOCK] ") else "NONE",
            "body": task.result, "provider_status": usage.status if usage else "not_called",
            "prompt_tokens": usage.prompt_tokens if usage else None,
            "completion_tokens": usage.completion_tokens if usage else None,
            "total_tokens": usage.total_tokens if usage else None,
            "http_status": getattr(usage, "http_status", None),
            "request_id": getattr(usage, "request_id", None),
            "error_code": getattr(usage, "error_code", None),
            "error_message": getattr(usage, "error_message", None),
            "review_status": db.get_one(Task, review_id).status,
        }
        report["budget_after"] = daily_usage(db, args.company_id)
    try:
        report["quota_after"] = client.request("GET", "/quota?model=" + MODEL)
        report["credit_delta"] = str(decimal_value(report["quota_after"]["remaining_cr"]) - decimal_value(quota_before["remaining_cr"]))
        report["credit_unchanged"] = (decimal_value(report["credit_delta"]) == 0
                                      and decimal_value(report["quota_after"]["held_cr"]) == 0)
        before_tokens = integer_value(quota_before.get("daily_used_tokens"))
        after_tokens = integer_value(report["quota_after"].get("daily_used_tokens"))
        same_day = quota_before.get("daily_reset_at") == report["quota_after"].get("daily_reset_at")
        report["quota_daily_token_delta"] = after_tokens - before_tokens if same_day and after_tokens >= before_tokens else None
        report["quota_daily_delta_is_exclusive_task_usage"] = False
    except Exception as error:
        report["quota_after_error"] = type(error).__name__
    report.update({"post_attempts": guard.attempts, "timings": timings, "failure_type": failure})
    print(json.dumps(report, ensure_ascii=False).replace(config["EVREN_API_KEY"], "[GIZLI]"))
    success = (failure is None and guard.attempts == 1 and report["result"]["source"] == "EVREN"
               and report["result"]["provider_status"] == "ok" and report["result"]["task_status"] == "done"
               and report["result"]["review_status"] == "done"
               and report.get("credit_unchanged") is True)
    return 0 if success else 1


def main(argv: list[str] | None = None) -> int:
    try:
        return run(parse_args(argv))
    except Exception as error:
        print(json.dumps({"status": "stopped", "error_type": type(error).__name__, "retry": False}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
