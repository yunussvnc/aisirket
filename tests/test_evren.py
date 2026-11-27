import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx

from backend.evren import BASE_URL, EvrenClient, approved_model
from backend.gateway import MockPlanner


def test_evren_approval_and_expiry():
    now = datetime.now(UTC)
    config = {
        "EVREN_API_KEY": "test-credential", "EVREN_ENABLED": "true", "PAID_API_ENABLED": "false",
        "EVREN_ZERO_CR_APPROVED": "true", "EVREN_MODEL": "mock-contract-model",
        "EVREN_FREE_VERIFIED_UNTIL": (now + timedelta(hours=1)).isoformat(),
    }
    assert approved_model(config, now) == "mock-contract-model"
    assert approved_model(config, now + timedelta(hours=2)) is None
    assert approved_model({**config, "PAID_API_ENABLED": "true"}, now) is None
    assert approved_model({**config, "EVREN_ZERO_CR_APPROVED": "false"}, now) is None


def test_read_only_metadata_paths():
    paths = []

    def handler(request):
        assert request.method == "GET"
        assert request.url.host == "evren-llmapi.ssyz.org.tr"
        paths.append(request.url.path)
        return httpx.Response(200, json={"example": True})

    assert len(EvrenClient("test-credential", httpx.MockTransport(handler)).metadata()) == 4
    assert paths == ["/v1/models", "/v1/quota", "/v1/terms/text", "/v1/terms/status"]


def test_evren_errors_and_usage():
    plan = MockPlanner().plan("Kapsamı incele")
    for status, expected in ((429, "quota"), (402, "quota"), (503, "http_error"), (302, "http_error")):
        assert EvrenClient("test-credential", httpx.MockTransport(lambda request: httpx.Response(status))).plan("example", "Kapsamı incele").status == expected

    def timeout(request):
        raise httpx.ReadTimeout("timeout", request=request)

    assert EvrenClient("test-credential", httpx.MockTransport(timeout)).plan("example", "Kapsamı incele").status == "timeout"

    def response(request):
        assert str(request.url) == BASE_URL + "/chat/completions"
        payload = json.loads(request.content)
        assert payload["max_tokens"] == 800
        assert "tools" not in payload
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps(plan if payload["model"] == "valid" else "wrong")}}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 50, "total_tokens": 250},
        })

    client = EvrenClient("test-credential", httpx.MockTransport(response))
    assert client.plan("valid", "Kapsamı incele").status == "ok"
    invalid = client.plan("invalid", "Kapsamı incele")
    assert invalid.status == "invalid_response" and invalid.usage.total_tokens == 250


def test_openapi_is_read_only_and_sends_no_key():
    def handler(request):
        assert str(request.url) == "https://evren-llmapi.ssyz.org.tr/openapi.json"
        assert request.method == "GET"
        assert "Authorization" not in request.headers
        return httpx.Response(200, json={"paths": {}})

    assert EvrenClient("test-credential", httpx.MockTransport(handler)).request("GET", "/openapi.json") == {"paths": {}}


def test_inference_and_metadata_inactivity_limits():
    timeouts = []

    def handler(request):
        timeouts.append(request.extensions["timeout"])
        return httpx.Response(200, json={})

    provider = EvrenClient("test-credential", httpx.MockTransport(handler))
    provider.request("GET", "/models")
    provider.request("POST", "/chat/completions")
    assert [item["read"] for item in timeouts] == [8, 120]
    assert [item["connect"] for item in timeouts] == [8, 8]


def test_total_deadline_bounds_headers_and_trickling_body(monkeypatch):
    from backend.evren import EvrenError

    class SlowBody(httpx.AsyncByteStream):
        async def __aiter__(self):
            for _ in range(10):
                await asyncio.sleep(.01)
                yield b" "

    async def handler(request):
        await asyncio.sleep(.01)
        return httpx.Response(200, stream=SlowBody())

    monkeypatch.setattr("backend.evren.INFERENCE_TIMEOUT_SECONDS", .035)
    provider = EvrenClient("test-credential", httpx.MockTransport(handler))
    try:
        provider.request("POST", "/chat/completions")
    except EvrenError as error:
        assert error.status == "timeout"
    else:
        raise AssertionError("Streaming HTTP request exceeded the total deadline")
