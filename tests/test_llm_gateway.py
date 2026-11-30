"""Ortak LLM sağlayıcı geçidi testleri. Yalnız httpx.MockTransport; gerçek ağ/anahtar yoktur."""

import json
import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from backend.agent_provider import AgentRequest, MockAgentProvider
from backend.api import create_app
from backend.evren import Diagnostic
from backend.llm_gateway import (
    INVALID_OUTPUT_MESSAGE, OVER_LIMIT_MESSAGE, REGISTRY, CallOutcome, GatewayAgentProvider, LlmGateway, parse_ai_config, read_ai_config,
)
from backend.models import (
    AgentRun, Base, Company, DailyTokenBudget, ProviderHealth, ProviderUsage, Task, WorkItem,
)
from backend.security import hash_password  # noqa: F401  (seed için yüklenir)
from backend.seed import seed
from backend.worker import run_once, select_agents

SENTINEL = "sk-SENTINEL-do-not-leak-0123456789abcdef"
KEY = "integration-test-key-" * 3
NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
GOOD = {"result": "Kadıköy için ön araştırma taslağı.", "data_gaps": ["Canlı işletme verisi yok"], "help_requests": []}


def iso(hours: float = 2, now: datetime | None = None) -> str:
    return ((now or datetime.now(UTC)) + timedelta(hours=hours)).isoformat()


def values(**extra: str) -> dict[str, str]:
    base = {
        "PAID_API_ENABLED": "false",
        "GROQ_ENABLED": "true", "GROQ_API_KEY": SENTINEL, "GROQ_MODELS": "llama-3.1-8b-instant",
        "GROQ_FREE_VERIFIED_UNTIL": iso(), "GROQ_DAILY_TOKEN_LIMIT": "100000",
    }
    base.update(extra)
    return base


def provider_values(name: str) -> dict[str, str]:
    prefix = name.upper() + "_"
    model = {"openrouter": "meta/model:free", "evren": "evren-model"}.get(name, f"{name}-model")
    data = {"PAID_API_ENABLED": "false", prefix + "ENABLED": "true", prefix + "MODELS": model,
            prefix + "FREE_VERIFIED_UNTIL": iso(), prefix + "DAILY_TOKEN_LIMIT": "50000"}
    if name != "ollama":
        data[prefix + "API_KEY"] = SENTINEL
    if name == "evren":
        data.update({"EVREN_MODEL": model, "EVREN_ZERO_CR_APPROVED": "true"})
    return data


def completion(content: object = GOOD, prompt: int = 100, completion_tokens: int = 50, total: int | None = None,
               **message: object) -> dict[str, object]:
    return {"choices": [{"message": {"role": "assistant",
                                     "content": content if isinstance(content, str) else json.dumps(content),
                                     **message}}],
            "usage": {"prompt_tokens": prompt, "completion_tokens": completion_tokens,
                      "total_tokens": prompt + completion_tokens if total is None else total}}


class Recorder:
    def __init__(self, response: object = None, status: int = 200, headers: dict[str, str] | None = None):
        self.requests: list[httpx.Request] = []
        self.response = response if response is not None else completion()
        self.status = status
        self.headers = headers or {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        body = self.response
        return httpx.Response(self.status, json=body, headers=self.headers)

    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self)


def gateway(recorder: Recorder, extra: dict[str, str] | None = None, clock=None, name: str = "groq") -> LlmGateway:
    data = values() if name == "groq" else provider_values(name)
    data.update(extra or {})
    return LlmGateway(parse_ai_config(data), recorder.transport(), clock)


# --- yapılandırma ----------------------------------------------------------------------

def test_read_ai_config_reads_only_gateway_keys(tmp_path):
    path = tmp_path / ".env"
    path.write_text("AI_PROVIDER_ORDER=groq,nim\nGROQ_API_KEY='abc'\nPAID_API_ENABLED=false\nDATABASE_URL=secret\n"
                    "SECRET_TOKEN=x\n# NIM_ENABLED=true\nOLLAMA_MODELS=a\nOPENROUTER_ENABLED=true\n", encoding="utf-8")
    config = read_ai_config(path)
    assert config == {"AI_PROVIDER_ORDER": "groq,nim", "GROQ_API_KEY": "abc", "PAID_API_ENABLED": "false",
                      "OLLAMA_MODELS": "a", "OPENROUTER_ENABLED": "true"}
    assert read_ai_config(tmp_path / "missing") == {}


def test_provider_config_is_read_only_from_the_dedicated_file(tmp_path, monkeypatch):
    from backend.agent_provider import MockAgentProvider
    from backend.evren import approved_model, read_config
    from backend.worker import select_agents
    now = datetime.now(UTC)
    env = {**values(), **provider_values("evren"), "AI_PROVIDER_ORDER": "groq", "EVREN_API_KEY": KEY}
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    missing = tmp_path / "yok.env"
    # (a) yalnız os.environ: yok sayılır
    assert read_ai_config(missing) == {} and read_config(missing) == {}
    assert approved_model(read_config(missing), now) is None
    assert isinstance(select_agents(read_ai_config(missing), now), MockAgentProvider)
    # (b) dosya EVREN_ENABLED=false, ortam true: kapalı
    path = tmp_path / ".env"
    path.write_text("EVREN_ENABLED=false\nPAID_API_ENABLED=false\n", encoding="utf-8")
    assert read_config(path) == {"EVREN_ENABLED": "false", "PAID_API_ENABLED": "false"}
    assert approved_model(read_config(path), now) is None
    assert isinstance(select_agents(read_ai_config(path), now), MockAgentProvider)
    # (c) dosya yok + ortam etkin: kapalı (yukarıda); (d) Groq ayarlı dosya: kullanılabilir
    path.write_text("\n".join(f"{k}={v}" for k, v in values().items()) + "\n", encoding="utf-8")
    assert isinstance(select_agents(read_ai_config(path), now), GatewayAgentProvider)
    assert read_ai_config(path)["GROQ_API_KEY"] == SENTINEL


def test_compose_files_pass_no_provider_variables_to_services():
    import re
    from pathlib import Path as P
    root = P(__file__).resolve().parent.parent
    forbidden = re.compile(r"^\s*(EVREN_|AI_|NIM_|GEMINI_|GROQ_|OPENROUTER_|OLLAMA_|PAID_API_ENABLED)\w*\s*[:=]", re.M)
    for name in ("compose.yaml", *(f"infra/{n}" for n in ("compose.cloud.yaml", "compose.oracle.yaml",
                                                         "compose.production.yaml", "compose.evren.yaml"))):
        text = (root / name).read_text(encoding="utf-8")
        assert not forbidden.search(text), name
        assert "${EVREN_" not in text and "${GROQ_" not in text and "${AI_" not in text, name


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_each_provider_usable_and_each_rule_fails_closed(name, subtests):
    now = datetime.now(UTC)
    good = provider_values(name)
    prefix = name.upper() + "_"
    assert parse_ai_config(good).usable(name, now)
    mutations = {
        "kapali": {prefix + "ENABLED": "false"},
        "model_yok": {prefix + "MODELS": ""} if name != "evren" else {"EVREN_MODEL": "", "EVREN_MODELS": ""},
        "ucretli_api_acik": {"PAID_API_ENABLED": "true"},
        "ucretli_api_acik2": {"PAID_API_ENABLED": "False"},
        "dogrulama_gecmis": {prefix + "FREE_VERIFIED_UNTIL": iso(-1)},
        "dogrulama_cok_ileri": {prefix + "FREE_VERIFIED_UNTIL": iso(25)},
        "dogrulama_saat_dilimsiz": {prefix + "FREE_VERIFIED_UNTIL": "2099-01-01T00:00:00"},
        "limit_yok": {prefix + "DAILY_TOKEN_LIMIT": ""},
        "limit_sifir": {prefix + "DAILY_TOKEN_LIMIT": "0"},
    }
    if name != "ollama":
        mutations["anahtar_yok"] = {prefix + "API_KEY": ""}
        mutations["anahtar_sablon"] = {prefix + "API_KEY": "buraya_api_anahtarin"}
    if name == "evren":
        mutations["sifir_cr_onayi_yok"] = {"EVREN_ZERO_CR_APPROVED": "false"}
    for label, change in mutations.items():
        with subtests.test(provider=name, rule=label):
            config = parse_ai_config({**good, **change})
            assert not config.usable(name, now)
            assert config.unusable_reason(name, now)
    config = parse_ai_config({key: value for key, value in good.items() if key != "PAID_API_ENABLED"})
    assert not config.usable(name, now)  # PAID_API_ENABLED yok = ücretsiz kabul edilmez


def test_openrouter_requires_free_suffix():
    now = datetime.now(UTC)
    good = provider_values("openrouter")
    assert parse_ai_config(good).usable("openrouter", now)
    for models in ("meta/model", "meta/model:free,other/paid", "meta/model:free:extra"):
        assert not parse_ai_config({**good, "OPENROUTER_MODELS": models}).usable("openrouter", now)
    assert parse_ai_config({**good, "OPENROUTER_MODELS": "a:free, b:free"}).providers["openrouter"].models == ("a:free", "b:free")


def test_openrouter_paid_approval_allows_paid_models_without_daily_free_verification():
    now = datetime.now(UTC)
    paid = {"PAID_API_ENABLED": "false", "OPENROUTER_ENABLED": "true", "OPENROUTER_API_KEY": SENTINEL,
            "OPENROUTER_MODELS": "google/gemini-flash,deepseek/chat", "OPENROUTER_PAID_APPROVED": "true",
            "OPENROUTER_DAILY_TOKEN_LIMIT": "300000"}
    config = parse_ai_config(paid)
    assert config.usable("openrouter", now)
    # Onay yoksa eski ücretsiz kurallar aynen geçerli.
    assert parse_ai_config({**paid, "OPENROUTER_PAID_APPROVED": "false"}).unusable_reason("openrouter", now) \
        == "ucretsiz_olmayan_model"
    assert parse_ai_config({**paid, "OPENROUTER_PAID_APPROVED": "TRUE"}).unusable_reason("openrouter", now) \
        == "ucretsiz_olmayan_model"
    # Kapalı başarısız kurallar korunur; tavan aşılırsa kullanılmaz.
    for change, reason in ((({"PAID_API_ENABLED": "true"}), "ucretli_api_acik"),
                           ({"OPENROUTER_DAILY_TOKEN_LIMIT": "0"}, "gunluk_limit_yok"),
                           ({"OPENROUTER_DAILY_TOKEN_LIMIT": "1000001"}, "ucretli_limit_asimi"),
                           ({"OPENROUTER_API_KEY": ""}, "anahtar_yok"),
                           ({"OPENROUTER_ENABLED": "false"}, "kapali"),
                           ({"OPENROUTER_MODELS": ""}, "model_yok")):
        assert parse_ai_config({**paid, **change}).unusable_reason("openrouter", now) == reason
    # Groq, NIM ve Gemini onayla günlük doğrulamasız çalışır; diğer sağlayıcılarda bayrak yok sayılır.
    for name in ("groq", "nim", "gemini"):
        prefix = name.upper() + "_"
        approved = {**provider_values(name), prefix + "PAID_APPROVED": "true", prefix + "FREE_VERIFIED_UNTIL": ""}
        assert parse_ai_config(approved).usable(name, now)
        assert parse_ai_config({**approved, prefix + "PAID_APPROVED": "false"}).unusable_reason(name, now) \
            == "ucretsiz_dogrulama_yok"
    for name in ("ollama",):
        prefix = name.upper() + "_"
        ignored = {**provider_values(name), prefix + "PAID_APPROVED": "true", prefix + "FREE_VERIFIED_UNTIL": ""}
        assert parse_ai_config(ignored).unusable_reason(name, now) == "ucretsiz_dogrulama_yok"
    evren = {**provider_values("evren"), "EVREN_PAID_APPROVED": "true", "EVREN_ZERO_CR_APPROVED": "false"}
    assert not parse_ai_config(evren).usable("evren", now)


def test_openrouter_requests_require_parameter_support_and_others_do_not():
    recorder = Recorder()
    outcome = gateway(recorder, name="openrouter").call("openrouter", "meta/model:free", "sys", "{}")
    assert outcome.status == "ok"
    body = json.loads(recorder.requests[0].content)
    assert body["provider"] == {"require_parameters": True}
    assert body["response_format"] == {"type": "json_object"}
    other = Recorder()
    gateway(other).call("groq", "llama-3.1-8b-instant", "sys", "{}")
    assert "provider" not in json.loads(other.requests[0].content)


def test_ollama_must_be_loopback_http_and_other_urls_are_not_configurable():
    now = datetime.now(UTC)
    good = provider_values("ollama")
    assert parse_ai_config(good).providers["ollama"].base_url == "http://127.0.0.1:11434"
    for url in ("http://127.0.0.1:9", "http://[::1]:11434"):
        config = parse_ai_config({**good, "OLLAMA_BASE_URL": url})
        assert config.usable("ollama", now) and config.providers["ollama"].base_url
    for url in ("http://localhost:11500", "http://192.168.1.5:11434", "https://127.0.0.1:11434", "http://example.com", "http://127.0.0.1.evil.com",
                "http://user:pw@127.0.0.1:11434", "http://127.0.0.1:11434/v1", "ftp://localhost", "http://[::2]:1"):
        config = parse_ai_config({**good, "OLLAMA_BASE_URL": url})
        assert not config.usable("ollama", now), url
    # Diğer sağlayıcıların taban adresleri yapılandırmadan değiştirilemez.
    config = parse_ai_config({**provider_values("groq"), "GROQ_BASE_URL": "http://evil.example"})
    assert config.providers["groq"].base_url == "https://api.groq.com/openai/v1"


def test_defaults_order_fallback_and_trust_env():
    config = parse_ai_config({})
    assert config.order == () and config.fallback is False and config.trust_env is False
    assert not any(config.usable(name, NOW) for name in REGISTRY)
    config = parse_ai_config({"AI_PROVIDER_ORDER": "nim, groq,bogus", "AI_PROVIDER_FALLBACK": "true"})
    assert config.provider_order() == ["nim", "groq"] and config.fallback is True
    assert parse_ai_config({"GROQ_MAX_CONCURRENCY": "3"}).providers["groq"].max_concurrency == 3
    assert parse_ai_config({"GROQ_MAX_CONCURRENCY": "x"}).providers["groq"].max_concurrency == 1
    assert LlmGateway(parse_ai_config(values()))._client("groq").trust_env is False


def test_evren_keeps_approved_model_semantics():
    now = datetime.now(UTC)
    good = provider_values("evren")
    assert parse_ai_config(good).usable("evren", now)
    assert not parse_ai_config({**good, "EVREN_ZERO_CR_APPROVED": "false"}).usable("evren", now)
    assert not parse_ai_config({**good, "EVREN_FREE_VERIFIED_UNTIL": iso(30)}).usable("evren", now)


# --- istek biçimi ------------------------------------------------------------------------

@pytest.mark.parametrize("name,url", [
    ("evren", "https://evren-llmapi.ssyz.org.tr/v1/chat/completions"),
    ("nim", "https://integrate.api.nvidia.com/v1/chat/completions"),
    ("gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"),
    ("groq", "https://api.groq.com/openai/v1/chat/completions"),
    ("openrouter", "https://openrouter.ai/api/v1/chat/completions"),
])
def test_openai_compatible_payload_shape(name, url):
    recorder = Recorder()
    outcome = gateway(recorder, name=name).call(name, "model-x", "sistem", "kullanıcı", 321)
    assert outcome.status == "ok" and outcome.usage and outcome.usage.total_tokens == 150
    request = recorder.requests[0]
    body = json.loads(request.content)
    assert str(request.url) == url and request.method == "POST"
    assert request.headers["authorization"] == f"Bearer {SENTINEL}"
    expected = {"model": "model-x", "max_tokens": 321, "stream": False,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": "sistem"}, {"role": "user", "content": "kullanıcı"}]}
    if name == "openrouter":
        expected["provider"] = {"require_parameters": True}
    assert body == expected
    assert not {"tools", "functions", "tool_choice", "function_call"} & set(body)


def test_ollama_payload_shape_and_usage():
    recorder = Recorder({"message": {"role": "assistant", "content": json.dumps(GOOD)}, "done": True,
                         "prompt_eval_count": 30, "eval_count": 12})
    outcome = gateway(recorder, name="ollama").call("ollama", "llama3", "sistem", "kullanıcı", 99)
    request = recorder.requests[0]
    body = json.loads(request.content)
    assert str(request.url) == "http://127.0.0.1:11434/api/chat" and "authorization" not in request.headers
    assert body == {"model": "llama3", "stream": False, "format": "json", "options": {"num_predict": 99},
                    "messages": [{"role": "system", "content": "sistem"}, {"role": "user", "content": "kullanıcı"}]}
    assert outcome.status == "ok" and outcome.usage and outcome.usage.total_tokens == 42
    bad = Recorder({"message": {"content": "{}"}, "prompt_eval_count": -1, "eval_count": 3})
    assert gateway(bad, name="ollama").call("ollama", "m", "s", "u").status == "invalid_response"
    bad = Recorder({"message": {"content": "{}", "tool_calls": [{}]}, "prompt_eval_count": 1, "eval_count": 3})
    assert gateway(bad, name="ollama").call("ollama", "m", "s", "u").status == "invalid_response"


def test_redirects_are_not_followed():
    recorder = Recorder(status=302, headers={"location": "https://evil.example/"}, response={})
    outcome = gateway(recorder).call("groq", "m", "s", "u")
    assert outcome.status == "http_error" and len(recorder.requests) == 1


def test_usage_is_parsed_strictly(subtests):
    cases = {
        "eksik": {"choices": completion()["choices"]},
        "negatif": completion(prompt=-1, completion_tokens=5, total=4),
        "metin": {**completion(), "usage": {"prompt_tokens": "1", "completion_tokens": 1, "total_tokens": 2}},
        "bool": {**completion(), "usage": {"prompt_tokens": True, "completion_tokens": 1, "total_tokens": 2}},
        "toplam_uyumsuz": completion(prompt=10, completion_tokens=10, total=500),
        "arac_cagrisi": completion(tool_calls=[{"id": "1"}]),
        "fonksiyon_cagrisi": completion(function_call={"name": "x"}),
        "icerik_yok": {**completion(), "choices": [{"message": {"role": "assistant"}}]},
        "secenek_yok": {**completion(), "choices": []},
    }
    for label, body in cases.items():
        with subtests.test(case=label):
            outcome = gateway(Recorder(body)).call("groq", "m", "s", "u")
            assert outcome.status == "invalid_response" and outcome.text is None
    # Tutarsız toplam: büyük olan hesaba katılır.
    outcome = gateway(Recorder(cases["toplam_uyumsuz"])).call("groq", "m", "s", "u")
    assert outcome.usage and outcome.usage.total_tokens == 500


@pytest.mark.parametrize("code,status", [
    (402, "quota"), (429, "quota"), (401, "access_denied"), (403, "access_denied"), (451, "access_denied"),
    (400, "http_error"), (404, "http_error"), (500, "http_error"), (503, "http_error"),
])
def test_http_status_classification(code, status):
    body = {"error": {"message": f"reflected {SENTINEL}", "code": "rate_limit_exceeded", "type": SENTINEL}}
    outcome = gateway(Recorder(body, code)).call("groq", "m", "s", "u")
    assert outcome.status == status and outcome.diagnostic and outcome.diagnostic.http_status == code
    assert outcome.diagnostic.error_message and outcome.diagnostic.error_message.startswith(f"GROQ HTTP {code}")
    assert SENTINEL not in repr(outcome) and "reflected" not in repr(outcome)


def test_timeout_transport_oversize_and_invalid_json():
    def timeout(request):
        raise httpx.ReadTimeout("zaman", request=request)

    def refused(request):
        raise httpx.ConnectError("ret", request=request)

    for handler, status in ((timeout, "timeout"), (refused, "transport_error")):
        outcome = LlmGateway(parse_ai_config(values()), httpx.MockTransport(handler)).call("groq", "m", "s", "u")
        assert outcome.status == status
    huge = httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * 300_000))
    outcome = LlmGateway(parse_ai_config(values()), huge).call("groq", "m", "s", "u")
    assert outcome.status == "invalid_response" and outcome.diagnostic.error_code == "response_too_large"
    junk = httpx.MockTransport(lambda request: httpx.Response(200, content=b"<html>"))
    assert LlmGateway(parse_ai_config(values()), junk).call("groq", "m", "s", "u").status == "invalid_response"
    big_error = httpx.MockTransport(lambda request: httpx.Response(500, content=b"x" * 20_000))
    outcome = LlmGateway(parse_ai_config(values()), big_error).call("groq", "m", "s", "u")
    assert outcome.status == "http_error" and outcome.diagnostic.error_code == "error_body_too_large"


def test_retry_after_is_parsed_and_capped():
    outcome = gateway(Recorder({}, 429, {"retry-after": "120"})).call("groq", "m", "s", "u")
    assert outcome.status == "quota" and outcome.retry_after == 120
    outcome = gateway(Recorder({}, 429, {"retry-after": "999999"})).call("groq", "m", "s", "u")
    assert outcome.retry_after == 3600
    outcome = gateway(Recorder({}, 429, {"retry-after": "Wed, 21 Oct 2026"})).call("groq", "m", "s", "u")
    assert outcome.retry_after is None


def test_health_check_is_explicit_metadata_get_only():
    recorder = Recorder({"data": [{"id": "a"}, {"id": "b"}]})
    result = gateway(recorder).health("groq")
    assert result.status == "ok" and result.models == 2
    request = recorder.requests[0]
    assert request.method == "GET" and str(request.url) == "https://api.groq.com/openai/v1/models" and not request.content
    tags = Recorder({"models": [{"name": "llama3"}]})
    assert gateway(tags, name="ollama").health("ollama").models == 1
    assert str(tags.requests[0].url) == "http://127.0.0.1:11434/api/tags"
    denied = gateway(Recorder({"error": {"code": "invalid_api_key", "message": SENTINEL}}, 401)).health("groq")
    assert denied.status == "access_denied" and denied.diagnostic and SENTINEL not in repr(denied)
    assert gateway(Recorder({"nope": 1})).health("groq").status == "invalid_response"
    calls = Recorder()
    assert LlmGateway(parse_ai_config({}), calls.transport()).health("groq").status == "not_configured" and not calls.requests


# --- veritabanı: devre kesici, kota, bütçe ---------------------------------------------------

@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


def set_budget(engine, limit=500_000):
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        db.merge(DailyTokenBudget(company_id=company, scope=0, limit_tokens=limit))


def drain(engine, provider, limit=60):
    for _ in range(limit):
        if not run_once(engine, agents=provider):
            return
    raise AssertionError("Kuyruk sınırlı adımda boşalmadı")


def new_goal(client, instruction="Müşteri araştırması yap", **extra):
    return client.post("/api/workforce/goals", json={"instruction": instruction, **extra}).json()["id"]


def planned_item(engine, client):
    """Planlanmış (henüz yürütülmemiş) bir iş öğesi; AgentRun satırları için FK sağlar."""
    new_goal(client)
    assert run_once(engine)
    with Session(engine) as db:
        item = db.scalar(select(WorkItem).order_by(WorkItem.id))
        return item.id, item.employee_id


def add_run(engine, item_id, employee_id, attempt, provider="groq", status="ok", total=None, reserved=0):
    with Session(engine) as db, db.begin():
        db.add(AgentRun(work_item_id=item_id, employee_id=employee_id, attempt=attempt, provider=provider,
                        model="m", status=status, total_tokens=total, reserved_tokens=reserved))


def test_circuit_breaker_opens_backs_off_half_opens_and_resets(env):
    engine, _ = env
    clock = {"now": NOW}
    gate = gateway(Recorder(), clock=lambda: clock["now"])

    def record(outcome):
        with Session(engine) as db, db.begin():
            gate.record_outcome(db, "groq", outcome, clock["now"])

    def state():
        with Session(engine) as db:
            return gate.breaker_state(db, "groq", clock["now"])

    for _ in range(2):
        record(CallOutcome("timeout"))
    assert state() == "closed"
    record(CallOutcome("transport_error"))  # 3. ardışık hata: açılır, 300 sn
    assert state() == "open"
    clock["now"] = NOW + timedelta(seconds=299)
    assert state() == "open"
    clock["now"] = NOW + timedelta(seconds=301)
    assert state() == "half_open"
    with Session(engine) as db, db.begin():  # deneme çağrısı başarısız: 600 sn
        gate.record_outcome(db, "groq", CallOutcome("quota", diagnostic=Diagnostic(429)), clock["now"])
        row = db.get_one(ProviderHealth, "groq")
        assert row.consecutive_failures == 4 and row.last_status == "quota" and row.last_http_status == 429
        assert row.opened_until == clock["now"] + timedelta(seconds=600)
    clock["now"] += timedelta(seconds=601)
    record(CallOutcome("http_error", diagnostic=Diagnostic(503)))  # 5. hata: 1200 sn
    with Session(engine) as db:
        assert db.get_one(ProviderHealth, "groq").opened_until == clock["now"] + timedelta(seconds=1200)
    clock["now"] += timedelta(seconds=1201)
    assert state() == "half_open"
    record(CallOutcome("ok", diagnostic=Diagnostic(200)))  # başarı sıfırlar
    assert state() == "closed"
    with Session(engine) as db:
        row = db.get_one(ProviderHealth, "groq")
        assert row.consecutive_failures == 0 and row.opened_until is None


def test_breaker_counts_only_transient_failures_and_honours_retry_after(env):
    engine, _ = env
    gate = gateway(Recorder(), clock=lambda: NOW)
    with Session(engine) as db, db.begin():
        for outcome in (CallOutcome("access_denied", diagnostic=Diagnostic(401)),
                        CallOutcome("http_error", diagnostic=Diagnostic(400)),
                        CallOutcome("invalid_response", diagnostic=Diagnostic(200))):
            for _ in range(4):
                gate.record_outcome(db, "groq", outcome, NOW)
        assert gate.breaker_state(db, "groq", NOW) == "closed"
        for _ in range(3):
            gate.record_outcome(db, "nim", CallOutcome("quota", diagnostic=Diagnostic(429), retry_after=1500), NOW)
        assert db.get_one(ProviderHealth, "nim").opened_until == NOW + timedelta(seconds=1500)  # Retry-After > 300
        for _ in range(3):
            gate.record_outcome(db, "gemini", CallOutcome("quota", retry_after=100), NOW)
        assert db.get_one(ProviderHealth, "gemini").opened_until == NOW + timedelta(seconds=300)
        for _ in range(3):
            gate.record_outcome(db, "openrouter", CallOutcome("quota", retry_after=50_000), NOW)
        assert db.get_one(ProviderHealth, "openrouter").opened_until == NOW + timedelta(seconds=3600)
        for _ in range(12):
            gate.record_outcome(db, "ollama", CallOutcome("timeout"), NOW)
        assert db.get_one(ProviderHealth, "ollama").opened_until == NOW + timedelta(seconds=3600)  # üst sınır


def test_half_open_allows_a_single_trial(env):
    engine, client = env
    set_budget(engine)
    clock = {"now": datetime.now(UTC)}
    gate = gateway(Recorder(), clock=lambda: clock["now"])
    with Session(engine) as db, db.begin():
        for _ in range(3):
            gate.record_outcome(db, "groq", CallOutcome("timeout"), clock["now"])
    with Session(engine) as db:
        assert gate.choose(db, db.scalar(select(Company.id)), 10_001, 3000).refusal  # açık: çağrı yok
    clock["now"] += timedelta(seconds=301)
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        first = gate.choose(db, company, 10_001, 3000)
        assert first.refusal is None and first.trial and first.provider == "groq"
        # Bütün sınırlar geçildikten sonra commit deneme kilidini ve ProviderUsage satırını yazar.
        task = Task(goal_id=new_goal(client), kind="agent_work")
        db.add(task)
        db.flush()
        gate.commit(db, first, task.id)
    with Session(engine) as db:
        second = gate.choose(db, db.scalar(select(Company.id)), 10_002, 3000)
        assert second.refusal and "devre kesici açık" in second.refusal


def test_daily_quota_concurrency_and_company_budget_refusals(env):
    engine, client = env
    item, employee = planned_item(engine, client)
    gate = gateway(Recorder(), {"GROQ_DAILY_TOKEN_LIMIT": "10000", "GROQ_MAX_CONCURRENCY": "1"})

    def choose(tokens=3000):
        with Session(engine) as db:
            return gate.choose(db, db.scalar(select(Company.id)), 777_001, tokens)

    assert "şirket günlük bütçesi" in (choose().refusal or "")  # bütçe tanımsız = 0
    set_budget(engine)
    assert choose().refusal is None
    add_run(engine, item, employee, 1, total=7000)
    assert choose(3000).refusal is None  # 7000 + 3000 <= 10000
    assert "günlük token limiti" in (choose(3001).refusal or "")
    add_run(engine, item, employee, 2, status="unknown", total=None, reserved=500)  # sonucu bilinmeyen: rezerve sayılır
    assert "günlük token limiti" in (choose(2600).refusal or "")
    add_run(engine, item, employee, 3, provider="nim", total=99_999)  # başka sağlayıcı sayılmaz
    assert choose(2500).refusal is None
    add_run(engine, item, employee, 4, status="attempted", reserved=0)  # uçuştaki çağrı
    assert "eşzamanlılık" in (choose(100).refusal or "")
    gate2 = gateway(Recorder(), {"GROQ_DAILY_TOKEN_LIMIT": "10000", "GROQ_MAX_CONCURRENCY": "2"})
    with Session(engine) as db:
        assert gate2.choose(db, db.scalar(select(Company.id)), 777_001, 100).refusal is None
    with Session(engine) as db, db.begin():  # eski (çökmüş) denemeler eşzamanlılığı sonsuza dek tutmaz
        db.execute(text("UPDATE agent_runs SET created_at = now() - interval '2 hours' WHERE attempt = 4"))
    assert choose(100).refusal is None
    set_budget(engine, 0)
    assert "şirket günlük bütçesi" in (choose(100).refusal or "")


def test_fallback_only_before_a_call_and_only_to_usable_providers(env):
    engine, client = env
    set_budget(engine)
    now = datetime.now(UTC)
    data = {**values(), **provider_values("nim"), "AI_PROVIDER_ORDER": "groq,nim"}
    expired = {**data, "NIM_FREE_VERIFIED_UNTIL": iso(-1)}

    def open_groq(gate):
        with Session(engine) as db, db.begin():
            for _ in range(3):
                gate.record_outcome(db, "groq", CallOutcome("timeout"), now)

    def choose(gate):
        with Session(engine) as db:
            return gate.choose(db, db.scalar(select(Company.id)), 888_001, 3000)

    off = LlmGateway(parse_ai_config(data), Recorder().transport())
    assert choose(off).provider == "groq"
    open_groq(off)
    assert choose(off).refusal  # fallback kapalı: sıradaki sağlayıcıya geçilmez
    on = LlmGateway(parse_ai_config({**data, "AI_PROVIDER_FALLBACK": "true"}), Recorder().transport())
    chosen = choose(on)
    assert chosen.refusal is None and chosen.provider == "nim" and chosen.model == "nim-model"
    # Doğrulaması geçmiş (ücretsiz kanıtsız) sağlayıcıya asla düşülmez.
    bad = LlmGateway(parse_ai_config({**expired, "AI_PROVIDER_FALLBACK": "true"}), Recorder().transport())
    assert choose(bad).refusal
    paid = LlmGateway(parse_ai_config({**data, "AI_PROVIDER_FALLBACK": "true", "PAID_API_ENABLED": "true"}),
                      Recorder().transport())
    assert choose(paid).provider == "none"
    # Günlük limit dolu sağlayıcı da çağrıdan önce atlanır.
    full = LlmGateway(parse_ai_config({**data, "AI_PROVIDER_FALLBACK": "true", "GROQ_DAILY_TOKEN_LIMIT": "10"}),
                      Recorder().transport())
    assert choose(full).provider == "nim"


# --- uçtan uca -------------------------------------------------------------------------------

def table_dump(engine) -> str:
    parts = []
    with engine.connect() as connection:
        for table in Base.metadata.sorted_tables:
            parts += [str(tuple(row)) for row in connection.execute(select(table))]
    return "\n".join(parts)


def test_goal_with_mock_groq_end_to_end(env, caplog):
    engine, client = env
    set_budget(engine)
    recorder = Recorder(completion(GOOD, prompt=900, completion_tokens=300))
    provider = GatewayAgentProvider(gateway(recorder))
    caplog.set_level(logging.DEBUG)
    goal = new_goal(client)
    drain(engine, provider)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    # Atlas planı ve özeti de LLM çağırır (bu yanıt plan/özet şemasını karşılamadığından MOCK plana düşer).
    assert len(recorder.requests) == 3 and detail["status"] == "awaiting_approval"
    item = detail["items"][0]
    assert item["status"] == "done" and item["output_source"] == "GROQ" and item["output"].startswith("[GROQ] ")
    assert "Veri boşlukları: Canlı işletme verisi yok" in item["output"] and not item["verified"]
    assert detail["usage"]["tokens_used"] == 3600 and detail["usage"]["tokens_reserved"] == 0
    assert "MOCK UYARISI" not in detail["final_report"]
    with Session(engine) as db:
        run = db.scalar(select(AgentRun))
        assert (run.provider, run.model, run.status, run.total_tokens) == ("groq", "llama-3.1-8b-instant", "ok", 1200)
        assert run.reserved_tokens > 1200  # MAX_OUTPUT_TOKENS (3500) + istem baytları + 512
        task_id = db.scalar(select(WorkItem.task_id))
        usage = db.get_one(ProviderUsage, task_id)
        assert (usage.status, usage.total_tokens, usage.prompt_tokens, usage.completion_tokens) == ("ok", 1200, 900, 300)
        assert usage.http_status == 200 and db.get_one(ProviderHealth, "groq").consecutive_failures == 0
        assert usage.provider == "groq" and usage.reserved_tokens == run.reserved_tokens
    body = json.loads(recorder.requests[1].content)  # 0: Atlas planı, 1: ajan, 2: özet
    user = json.loads(body["messages"][1]["content"])
    assert set(user) == {"goal", "instruction", "department", "role", "inputs", "available_tools", "company_data"} and user["department"] == "Satış"
    # Patron onayından önce doğrulanmış sayılmaz; onaydan sonra MOCK olmayan çıktı doğrulanır.
    client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "approved"}).raise_for_status()
    assert client.get(f"/api/workforce/goals/{goal}").json()["items"][0]["verified"] is True
    assert SENTINEL not in caplog.text and SENTINEL not in table_dump(engine)


def test_secret_never_leaks_in_logs_rows_diagnostics_or_exceptions(env, caplog):
    engine, client = env
    set_budget(engine)
    reflected = {"error": {"message": f"bad key {SENTINEL}", "code": SENTINEL, "type": "invalid_api_key",
                           "request_id": SENTINEL, "param": SENTINEL}}
    recorder = Recorder(reflected, 401, {"x-request-id": SENTINEL, "retry-after": "5"})
    gate = gateway(recorder)
    caplog.set_level(logging.DEBUG)
    new_goal(client)
    drain(engine, GatewayAgentProvider(gate))
    outcome = gate.call("groq", "m", "s", "u")
    health = gate.health("groq")
    assert outcome.status == "access_denied"
    for blob in (caplog.text, table_dump(engine), repr(outcome), repr(health), repr(gate.config), repr(gate),
                 repr(gate.config.providers["groq"]), json.dumps(outcome.diagnostic.as_dict())):
        assert SENTINEL not in blob
    boom = httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectError(SENTINEL, request=request)))
    result = LlmGateway(parse_ai_config(values()), boom).call("groq", "m", "s", "u")
    assert result.status == "transport_error" and SENTINEL not in repr(result)
    with Session(engine) as db:
        row = db.scalar(select(ProviderUsage))
        assert row.status == "access_denied" and row.error_message.startswith("GROQ HTTP 401")


def test_l4_provider_reporting_more_tokens_than_reserved_is_accounted_but_rejected(env):
    engine, client = env
    set_budget(engine)
    recorder = Recorder(completion(GOOD, prompt=40_000, completion_tokens=100))
    goal = new_goal(client, token_budget=60000)  # gateway günlük sınırı bu testte üç çağrıya göre ayarlı
    drain(engine, GatewayAgentProvider(gateway(recorder)))
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    item = detail["items"][0]
    assert item["status"] == "failed" and item["output"] is None
    # Atlas planı, ajan ve özet çağrılarının her biri 40_100 bildirdi; hepsi hesaba yazılır, hiçbiri kabul edilmez.
    assert detail["usage"]["tokens_used"] == 40_100 * len(recorder.requests) and detail["usage"]["tokens_reserved"] == 0
    with Session(engine) as db:
        run = db.scalar(select(AgentRun))
        assert run.status == "error" and run.total_tokens == 40_100 and run.reserved_tokens < 40_100
        assert set(db.scalars(select(ProviderUsage.total_tokens))) == {40_100}
        assert set(db.scalars(select(ProviderUsage.status))) == {"invalid_response"}
    request = AgentRequest("A", "r", "Satış", "lead_research", "sistem", "hedef", "görev")
    provider = GatewayAgentProvider(gateway(recorder))
    with Session(engine) as db:
        reservation = provider.select(db, request, db.scalar(select(Company.id)), 999_001)
    result = provider.run_reserved(request, reservation)
    assert result.status == "error" and result.text == OVER_LIMIT_MESSAGE and result.total_tokens == 40_100
    # Rezervasyon: çıktı sınırı + istemin UTF-8 bayt sayısı + 512.
    from backend.llm_gateway import MAX_OUTPUT_TOKENS, build_prompt
    system, user = build_prompt(request)
    assert reservation.tokens == MAX_OUTPUT_TOKENS + len(system.encode()) + len(user.encode()) + 512


def test_invalid_model_output_is_a_fixed_error_and_does_not_trip_breaker(env):
    engine, client = env
    set_budget(engine)
    for content in ("düz metin", json.dumps({"result": "x", "extra": 1}), json.dumps({**GOOD, "result": ""}),
                    json.dumps({**GOOD, "result": "a" * 20_001}),
                    json.dumps({**GOOD, "help_requests": [{"department": "Satış", "question": "q"}] * 3})):
        recorder = Recorder(completion(content))
        goal = new_goal(client)
        drain(engine, GatewayAgentProvider(gateway(recorder)))
        item = client.get(f"/api/workforce/goals/{goal}").json()["items"][0]
        assert item["status"] == "failed" and item["output"] is None
    with Session(engine) as db:
        assert set(db.scalars(select(ProviderUsage.status))) == {"invalid_response"}
        assert db.get(ProviderHealth, "groq") is None or db.get_one(ProviderHealth, "groq").consecutive_failures == 0


def test_schema_invalid_output_records_safe_field_and_type_only(env):
    # Canlı kabul hedefi 9: şema hatası nedeni görünmüyordu. Teşhis yalnız bilinen alan adı ve pydantic
    # hata türünü taşır; model metni, bilinmeyen anahtar adı veya değer kaydedilmez.
    engine, _ = env
    set_budget(engine)
    request = AgentRequest("A", "r", "Satış", "lead_research", "sistem", "hedef", "görev")
    cases = (
        ("düz metin GİZLİ", "şema: json:json_invalid"),
        (json.dumps({"result": "x", "GİZLİ_ANAHTAR": 1}), "şema: ek_alan:extra_forbidden"),
        (json.dumps({**GOOD, "result": "a" * 20_001}), "şema: result:string_too_long"),
        (json.dumps({**GOOD, "help_requests": [{"department": "Satış", "question": "q"}] * 3}),
         "şema: help_requests:too_long"),
        (json.dumps({**GOOD, "tool_requests": [{"tool": "x", "arguments": {"GİZLİ": ["liste"]}}]}),
         "şema: tool_requests:"),
    )
    with Session(engine) as db:
        company = db.scalar(select(Company.id))
        for index, (content, expected) in enumerate(cases):
            provider = GatewayAgentProvider(gateway(Recorder(completion(content))))
            reservation = provider.select(db, request, company, 999_100 + index)
            result = provider.run_reserved(request, reservation)
            assert result.status == "error" and result.text == INVALID_OUTPUT_MESSAGE
            diagnostic = reservation.record.outcome.diagnostic
            assert diagnostic.error_code == "schema_invalid", content
            assert diagnostic.error_message.startswith(expected), (content, diagnostic.error_message)
            assert "GİZLİ" not in diagnostic.error_message and "liste" not in diagnostic.error_message
            assert len(diagnostic.error_message) <= 256


def test_long_result_is_accepted_and_shortened_with_visible_mark(env):
    # Canlı hedef 13: model 3000 karakter hedefini aştı; kullanılabilir çıktı reddedilmek yerine kısaltılır.
    from backend.llm_gateway import CUT_MARK, MAX_RESULT_CHARS
    engine, _ = env
    set_budget(engine)
    request = AgentRequest("A", "r", "Satış", "lead_research", "sistem", "hedef", "görev")
    with Session(engine) as db:
        company = db.scalar(select(Company.id))
        for index, length in enumerate((3000, 5000, 20_000)):
            content = json.dumps({**GOOD, "result": "kelime " * (length // 7)})
            provider = GatewayAgentProvider(gateway(Recorder(completion(content))))
            reservation = provider.select(db, request, company, 999_200 + index)
            result = provider.run_reserved(request, reservation)
            assert result.status == "ok", length
            body = result.text.split("\n")[0]
            if length == 3000:
                assert CUT_MARK not in body
            else:
                assert body.endswith(CUT_MARK) and len(body) <= len("[GROQ] ") + MAX_RESULT_CHARS
                assert "kelime" + CUT_MARK in body  # kelime sınırında kesildi
            assert not reservation.record.schema_invalid
        # 20000 üstü ve kesik çıktı yine reddedilir
        content = json.dumps({**GOOD, "result": "a" * 20_001})
        provider = GatewayAgentProvider(gateway(Recorder(completion(content))))
        reservation = provider.select(db, request, company, 999_210)
        assert provider.run_reserved(request, reservation).status == "error"


def test_server_failures_open_breaker_and_skip_provider_without_a_call(env):
    engine, client = env
    set_budget(engine)
    recorder = Recorder({"error": {"code": "server_error"}}, 503)
    provider = GatewayAgentProvider(gateway(recorder))
    for _ in range(3):
        new_goal(client)
    drain(engine, provider)
    assert len(recorder.requests) == 3
    with Session(engine) as db:
        assert db.get_one(ProviderHealth, "groq").consecutive_failures == 3
    goal = new_goal(client)
    drain(engine, provider)
    assert len(recorder.requests) == 3  # devre açık: dördüncü hedef için çağrı yapılmadı
    # Çağrı öncesi geçici ret öğeyi hemen başarısız saymaz; üçüncü denemede kesin başarısızlık olur.
    assert client.get(f"/api/workforce/goals/{goal}").json()["items"][0]["status"] != "failed"
    for _ in range(2):
        with Session(engine) as db, db.begin():
            db.execute(text("UPDATE tasks SET available_at = now() WHERE kind = 'agent_work' AND status = 'queued'"))
        drain(engine, provider)
    assert len(recorder.requests) == 3
    note = client.get(f"/api/workforce/goals/{goal}").json()["items"][0]["review_note"]
    assert "devre kesici açık" in note


def test_no_fallback_after_a_call_was_sent(env):
    engine, client = env
    set_budget(engine)
    groq, nim = Recorder({"error": {"code": "server_error"}}, 500), Recorder()

    def route(request: httpx.Request) -> httpx.Response:
        return (nim if "nvidia" in request.url.host else groq)(request)

    data = {**values(), **provider_values("nim"), "AI_PROVIDER_ORDER": "groq,nim", "AI_PROVIDER_FALLBACK": "true"}
    gate = LlmGateway(parse_ai_config(data), httpx.MockTransport(route))
    new_goal(client)
    drain(engine, GatewayAgentProvider(gate))
    # Gönderilmiş çağrıdan sonra çifte harcama yok: her çağrı türü için tam bir groq isteği, hiç NIM isteği.
    kinds = [json.loads(request.content)["messages"][0]["content"] for request in groq.requests]
    assert len(groq.requests) == 3 and not nim.requests
    assert sum("bir şirketin genel müdürüsün" in kind for kind in kinds) == 1
    assert sum("yönetici özeti" in kind for kind in kinds) == 1
    assert sum("bir şirketin genel müdürüsün" not in kind and "yönetici özeti" not in kind for kind in kinds) == 1
    with Session(engine) as db:
        assert db.scalars(select(AgentRun.provider)).all() == ["groq"]


def test_missing_company_budget_uses_mock_for_agents_with_fixed_note(env):
    engine, client = env
    recorder = Recorder()
    goal = new_goal(client)
    drain(engine, GatewayAgentProvider(gateway(recorder)))  # şirket bütçesi tanımsız
    assert not recorder.requests  # gerçek sağlayıcı çağrılmadı
    items = client.get(f"/api/workforce/goals/{goal}").json()["items"]
    assert items and all(item["status"] == "done" and item["output_source"] == "MOCK" for item in items)
    assert all("Şirket günlük token bütçesi tanımlı değil; MOCK kullanıldı" in item["output"] for item in items)
    assert all(item["output"].startswith("[MOCK]") for item in items)
    with Session(engine) as db:
        assert db.scalar(select(ProviderUsage)) is None
        assert {row.provider for row in db.scalars(select(AgentRun))} == {"mock"}
    assert client.get("/api/workforce/office").json()["company_token_budget_missing"] is True
    set_budget(engine)
    assert client.get("/api/workforce/office").json()["company_token_budget_missing"] is False


def test_exhausted_company_budget_still_refuses_agents(env):
    engine, client = env
    set_budget(engine, 100)  # tanımlı ama bir çağrıya yetmeyecek kadar küçük: kapalı başarısız
    recorder = Recorder()
    goal = new_goal(client)
    drain(engine, GatewayAgentProvider(gateway(recorder)))
    assert not recorder.requests
    item = client.get(f"/api/workforce/goals/{goal}").json()["items"][0]
    assert item["status"] == "failed" and "şirket günlük bütçesi" in item["review_note"]
    assert client.get("/api/workforce/office").json()["company_token_budget_missing"] is False
    with Session(engine) as db:
        assert db.scalar(select(AgentRun)) is None and db.scalar(select(ProviderUsage)) is None


def test_office_statement_count_is_bounded(env):
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    engine, client = env
    set_budget(engine)
    new_goal(client)
    drain(engine, MockAgentProvider())
    client.get("/api/workforce/office").raise_for_status()  # ilk çağrı eksik profilleri oluşturur
    count = {"n": 0}

    def counter(conn, *args):
        if conn.engine.url.database == engine.url.database:  # uygulamanın kendi motoru da sayılır
            count["n"] += 1

    event.listen(Engine, "before_cursor_execute", counter)
    try:
        response = client.get("/api/workforce/office")
    finally:
        event.remove(Engine, "before_cursor_execute", counter)
    assert response.status_code == 200 and len(response.json()["employees"]) >= 10
    assert 0 < count["n"] <= 40, count["n"]


def test_unresolved_real_call_is_not_repeated(env):
    engine, client = env
    set_budget(engine)

    class Crash(GatewayAgentProvider):
        def run_reserved(self, request, reservation):
            raise SystemExit("worker çöktü")

    goal = new_goal(client)
    assert run_once(engine)
    with pytest.raises(SystemExit):
        run_once(engine, agents=Crash(gateway(Recorder())))
    with Session(engine) as db, db.begin():
        db.execute(text("UPDATE tasks SET lease_until = now() - interval '1 second' "
                        "WHERE kind = 'agent_work' AND status = 'running'"))
    recorder = Recorder()
    drain(engine, GatewayAgentProvider(gateway(recorder)))
    prompts = [json.loads(json.loads(request.content)["messages"][1]["content"]) for request in recorder.requests]
    assert not any("instruction" in prompt for prompt in prompts)  # ajan çağrısı tekrarlanmadı (yalnız Atlas özeti)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["usage"]["tokens_reserved"] == 0 and detail["usage"]["tokens_used"] > 0
    with Session(engine) as db:
        assert db.scalar(select(AgentRun.status)) == "unknown"
        assert db.scalar(select(ProviderUsage.status)) == "attempted"  # sonucu bilinmeyen çağrı kayıtta kalır


def test_worker_selects_gateway_only_when_a_provider_is_usable(env):
    now = datetime.now(UTC)
    assert isinstance(select_agents({}, now), MockAgentProvider)
    assert isinstance(select_agents({**values(), "PAID_API_ENABLED": "true"}, now), MockAgentProvider)
    assert isinstance(select_agents(values(GROQ_FREE_VERIFIED_UNTIL=iso(-1)), now), MockAgentProvider)
    assert isinstance(select_agents(values(), now), GatewayAgentProvider)
    engine, client = env
    goal = new_goal(client)
    drain(engine, select_agents({}, now))
    item = client.get(f"/api/workforce/goals/{goal}").json()["items"][0]
    assert item["output_source"] == "MOCK" and item["output"].startswith("[MOCK]")
    with Session(engine) as db:
        assert db.scalar(select(ProviderUsage)) is None


# --- inceleme düzeltmeleri -------------------------------------------------------------------

def test_h1_evren_only_calls_the_approved_model():
    now = datetime.now(UTC)
    good = provider_values("evren")
    config = parse_ai_config({**good, "EVREN_MODELS": "unverified-paid"})
    assert not config.usable("evren", now)  # izin listesi onaylı modeli içermiyor
    config = parse_ai_config({**good, "EVREN_MODELS": "unverified-paid, evren-model"})
    assert config.usable("evren", now) and config.providers["evren"].models == ("evren-model",)
    assert parse_ai_config({**good, "EVREN_MODELS": ""}).providers["evren"].models == ("evren-model",)
    assert not parse_ai_config({**good, "EVREN_MODEL": ""}).usable("evren", now)


def test_h1_gateway_never_sends_another_evren_model(env):
    engine, client = env
    set_budget(engine)
    recorder = Recorder()
    gate = gateway(recorder, {"EVREN_MODELS": "evren-model,unverified-paid"}, name="evren")
    new_goal(client)
    drain(engine, GatewayAgentProvider(gate))
    assert {json.loads(request.content)["model"] for request in recorder.requests} == {"evren-model"}


def test_m1_company_budget_uses_real_reservation_size(env):
    engine, client = env
    item, employee = planned_item(engine, client)
    gate = gateway(Recorder(), {"GROQ_DAILY_TOKEN_LIMIT": "1000000"})
    set_budget(engine, 20_000)

    def choose(tokens):
        with Session(engine) as db:
            return gate.choose(db, db.scalar(select(Company.id)), 777_002, tokens)

    assert choose(9_000).refusal is None  # 8000 tabanı yerine gerçek boyut
    assert "şirket günlük bütçesi" in (choose(25_000).refusal or "")
    assert choose(100).refusal is None  # küçük rezervasyon en az MAX_REPORTED_TOKENS sayılır


def test_m1_prompt_size_is_capped_and_marks_truncation():
    from backend.llm_gateway import MAX_USER_BYTES, build_prompt
    request = AgentRequest("A", "r", "Satış", "lead_research", "sistem", "hedef " * 1000, "görev " * 1000,
                           tuple("ğüşiöç" * 2000 for _ in range(20)))
    system, user = build_prompt(request)
    assert len(user.encode()) <= MAX_USER_BYTES
    assert json.loads(user)["inputs_truncated"] is True
    small = build_prompt(AgentRequest("A", "r", "Satış", "s", "sistem", "hedef", "görev", ("kısa",)))[1]
    assert "inputs_truncated" not in json.loads(small)


@pytest.mark.parametrize("status,code", [(429, "quota"), (401, "access_denied"), (400, "http_error")])
def test_m2_refused_calls_record_zero_tokens(env, status, code):
    engine, client = env
    set_budget(engine)
    new_goal(client)
    drain(engine, GatewayAgentProvider(gateway(Recorder({"error": {"code": "rate_limit_exceeded"}}, status))))
    with Session(engine) as db:
        row = db.scalar(select(ProviderUsage))
        assert row.status == code and row.total_tokens == 0 and row.prompt_tokens == 0 and row.completion_tokens == 0
        assert db.scalar(select(AgentRun.total_tokens)) == 0


def test_l1_non_ascii_digit_retry_after_is_not_a_crash():
    raw = [(b"retry-after", "²".encode("latin-1"))]
    transport = httpx.MockTransport(lambda request: httpx.Response(429, json={}, headers=raw))
    outcome = LlmGateway(parse_ai_config(values()), transport).call("groq", "m", "s", "u")
    assert outcome.status == "quota" and outcome.retry_after is None
    from backend.evren import gateway_context
    assert gateway_context(httpx.Headers(raw), "k") == ""
    assert "Retry-After 7" in gateway_context(httpx.Headers({"retry-after": "7"}), "k")


def test_l2_legacy_evren_in_flight_counts_toward_concurrency(env):
    engine, client = env
    set_budget(engine)
    goal = new_goal(client)
    with Session(engine) as db, db.begin():
        task = db.scalar(select(Task).where(Task.goal_id == goal))
        db.add(ProviderUsage(task_id=task.id, model="evren-model", status="attempted"))
        task.kind = "mock_plan"
    gate = gateway(Recorder(), name="evren")
    with Session(engine) as db:
        assert "eşzamanlılık" in (gate.choose(db, db.scalar(select(Company.id)), 777_003, 3000).refusal or "")
    with Session(engine) as db, db.begin():
        db.execute(text("UPDATE provider_usage SET created_at = now() - interval '1 hour'"))
    with Session(engine) as db:
        assert gate.choose(db, db.scalar(select(Company.id)), 777_003, 3000).refusal is None


def test_l3_ollama_missing_usage_is_accepted_with_unknown_tokens():
    content = json.dumps(GOOD)
    for body in ({"message": {"content": content}, "eval_count": 5}, {"message": {"content": content}}):
        outcome = gateway(Recorder(body), name="ollama").call("ollama", "m", "s", "u")
        assert outcome.status == "ok" and outcome.usage is None and outcome.text == content
    # Geçersiz sayaç ve araç çağrısı yine reddedilir; OpenAI uyumlu sağlayıcılarda eksik kullanım reddedilir.
    assert gateway(Recorder({"message": {"content": content}, "eval_count": "5"}), name="ollama").call(
        "ollama", "m", "s", "u").status == "invalid_response"
    assert gateway(Recorder({"message": {"content": content, "tool_calls": [{}]}}), name="ollama").call(
        "ollama", "m", "s", "u").status == "invalid_response"
    assert gateway(Recorder({"choices": completion()["choices"]})).call("groq", "m", "s", "u").status == "invalid_response"


def test_l3_ollama_goal_accounts_full_reservation_when_usage_unknown(env):
    engine, client = env
    set_budget(engine)
    recorder = Recorder({"message": {"content": json.dumps(GOOD)}, "done": True})
    goal = new_goal(client)
    drain(engine, GatewayAgentProvider(gateway(recorder, name="ollama")))
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["items"][0]["status"] == "done" and detail["items"][0]["output_source"] == "OLLAMA"
    with Session(engine) as db:
        run = db.scalar(select(AgentRun))
        assert run.total_tokens is None
        # Kullanımı bilinmeyen (Atlas planı, ajan, özet) her çağrı rezervasyonu kadar hesaba yazılır.
        assert detail["usage"]["tokens_used"] == sum(db.scalars(select(ProviderUsage.reserved_tokens))) > run.reserved_tokens


def test_l4_ollama_ignores_trust_env_and_rejects_localhost_name():
    config = parse_ai_config({**provider_values("ollama"), "AI_TRUST_ENV": "true", **provider_values("groq")})
    gate = LlmGateway(config)
    assert gate._client("ollama").trust_env is False and gate._client("groq").trust_env is True
    assert not parse_ai_config({**provider_values("ollama"), "OLLAMA_BASE_URL": "http://localhost:11434"}).usable(
        "ollama", datetime.now(UTC))


def deactivate_atlas(engine):
    with Session(engine) as db, db.begin():
        db.execute(text("UPDATE employees SET active = false WHERE department_id IS NULL AND manager_id IS NULL"))


def test_inactive_atlas_refuses_planning_without_calling_a_provider(env):
    engine, client = env
    set_budget(engine)
    client.get("/api/workforce/agents").raise_for_status()
    deactivate_atlas(engine)
    recorder = Recorder()
    goal = new_goal(client)
    drain(engine, GatewayAgentProvider(gateway(recorder)))
    assert not recorder.requests
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "failed" and "Atlas pasif; patron etkinleştirmeli" in detail["plan_note"]
    assert not detail["items"]
    messages = client.get(f"/api/workforce/goals/{goal}/messages").json()
    assert any(row["kind"] == "escalation" and "Atlas pasif" in row["body"] for row in messages)
    with Session(engine) as db:
        assert db.scalar(select(ProviderUsage)) is None


def test_inactive_atlas_synthesis_is_deterministic_only(env):
    engine, client = env
    set_budget(engine)
    recorder = Recorder()
    provider = GatewayAgentProvider(gateway(recorder))
    goal = new_goal(client)
    for _ in range(60):
        run_once(engine, agents=provider)
        if client.get(f"/api/workforce/goals/{goal}").json()["status"] == "synthesizing":
            break
    else:
        raise AssertionError("Hedef sentez aşamasına gelmedi")
    calls_before = len(recorder.requests)
    deactivate_atlas(engine)
    drain(engine, provider)
    assert len(recorder.requests) == calls_before  # sentez için sağlayıcı çağrılmadı
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "awaiting_approval"


# --- EVREN düşünme anahtarı ve boş/kesik yanıt teşhisi (canlı kabul testinden) -----------------

def test_evren_gateway_sends_thinking_only_when_configured():
    for setting, expected in (("false", False), ("true", True)):
        recorder = Recorder()
        outcome = gateway(recorder, {"EVREN_THINKING": setting}, name="evren").call("evren", "evren-model", "sistem", "{}")
        assert outcome.status == "ok"
        assert json.loads(recorder.requests[0].content)["thinking"] is expected
    for extra in ({}, {"EVREN_THINKING": "kapat"}, {"EVREN_THINKING": ""}):
        recorder = Recorder()
        gateway(recorder, extra, name="evren").call("evren", "evren-model", "sistem", "{}")
        assert "thinking" not in json.loads(recorder.requests[0].content)


def test_thinking_is_never_sent_to_other_providers():
    for name in ("groq", "nim", "gemini", "openrouter"):
        recorder = Recorder()
        gateway(recorder, {"EVREN_THINKING": "false"}, name=name).call(name, f"{name}-model", "sistem", "{}")
        assert "thinking" not in json.loads(recorder.requests[0].content), name


def test_nim_nemotron_disables_reasoning_and_other_models_do_not():
    # Canlı kabul hedefi 8: Nemotron düşünme metni 2000 çıktı tokenını tüketip output_truncated verdi.
    recorder = Recorder()
    outcome = gateway(recorder, name="nim").call("nim", "nvidia/nemotron-3.5-super-vl-120b-a12b", "sistem", "{}")
    assert outcome.status == "ok"
    assert json.loads(recorder.requests[0].content)["chat_template_kwargs"] == {"enable_thinking": False}
    for name, model in (("nim", "meta/llama-4-maverick"), ("groq", "nvidia/nemotron-x"),
                        ("openrouter", "nvidia/nemotron-x"), ("gemini", "gemini-x")):
        other = Recorder()
        gateway(other, name=name).call(name, model, "sistem", "{}")
        assert "chat_template_kwargs" not in json.loads(other.requests[0].content), (name, model)


def _bad_body(content, finish="stop", completion_tokens=2000):
    body = completion(prompt=10, completion_tokens=completion_tokens)
    body["choices"][0]["message"]["content"] = content
    body["choices"][0]["finish_reason"] = finish
    return body


def test_truncated_and_empty_outputs_get_readable_codes_and_keep_usage():
    cases = (
        (_bad_body('{"steps": [', "length"), "output_truncated"),
        (_bad_body(None, "length"), "output_truncated"),
        (_bad_body(None), "empty_content"),
        (_bad_body("   "), "empty_content"),
    )
    for body, code in cases:
        outcome = gateway(Recorder(body), name="evren").call("evren", "evren-model", "sistem", "{}")
        assert outcome.status == "invalid_response"
        assert outcome.diagnostic.error_code == code
        assert outcome.usage is not None and outcome.usage.total_tokens == 2010  # tüketim yine hesaba girer
        assert SENTINEL not in repr(outcome)
        assert len(outcome.diagnostic.error_message) <= 256


def test_output_token_limit_is_3500_and_truncated_agent_output_is_rejected(env):
    from backend.llm_gateway import MAX_OUTPUT_TOKENS
    assert MAX_OUTPUT_TOKENS == 3500
    engine, _ = env
    set_budget(engine)
    request = AgentRequest("A", "r", "Satış", "lead_research", "sistem", "hedef", "görev")
    recorder = Recorder(_bad_body('{"result": "kesik', "length", completion_tokens=3500))
    with Session(engine) as db:
        provider = GatewayAgentProvider(gateway(recorder))
        reservation = provider.select(db, request, db.scalar(select(Company.id)), 999_300)
        result = provider.run_reserved(request, reservation)
    assert result.status == "error" and json.loads(recorder.requests[0].content)["max_tokens"] == 3500
    assert reservation.record.outcome.diagnostic.error_code == "output_truncated"


def test_normal_output_and_schema_errors_are_unchanged():
    ok = gateway(Recorder(), name="evren").call("evren", "evren-model", "sistem", "{}")
    assert ok.status == "ok"
    bad = gateway(Recorder({"choices": [{"message": {"content": 5}}], "usage": completion()["usage"]}),
                  name="evren").call("evren", "evren-model", "sistem", "{}")
    assert bad.status == "invalid_response" and bad.diagnostic.error_code == "invalid_response"
