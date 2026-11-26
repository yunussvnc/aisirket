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

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        assert len(EvrenClient(http, "test-credential").metadata()) == 4
    assert paths == ["/v1/models", "/v1/quota", "/v1/terms/text", "/v1/terms/status"]


def test_evren_errors_and_usage():
    plan = MockPlanner().plan("Kapsamı incele")
    for status, expected in ((429, "quota"), (402, "quota"), (503, "http_error"), (302, "http_error")):
        with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status))) as http:
            assert EvrenClient(http, "test-credential").plan("example", "Kapsamı incele").status == expected

    def timeout(request):
        raise httpx.ReadTimeout("timeout", request=request)

    with httpx.Client(transport=httpx.MockTransport(timeout)) as http:
        assert EvrenClient(http, "test-credential").plan("example", "Kapsamı incele").status == "timeout"

    def response(request):
        assert str(request.url) == BASE_URL + "/chat/completions"
        payload = json.loads(request.content)
        assert payload["max_tokens"] == 800
        assert "tools" not in payload
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps(plan if payload["model"] == "valid" else "wrong")}}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 50, "total_tokens": 250},
        })

    with httpx.Client(transport=httpx.MockTransport(response)) as http:
        client = EvrenClient(http, "test-credential")
        assert client.plan("valid", "Kapsamı incele").status == "ok"
        invalid = client.plan("invalid", "Kapsamı incele")
        assert invalid.status == "invalid_response" and invalid.usage.total_tokens == 250


def test_openapi_is_read_only_and_sends_no_key():
    def handler(request):
        assert str(request.url) == "https://evren-llmapi.ssyz.org.tr/openapi.json"
        assert request.method == "GET"
        assert "Authorization" not in request.headers
        return httpx.Response(200, json={"paths": {}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        assert EvrenClient(http, "test-credential").request("GET", "/openapi.json") == {"paths": {}}
