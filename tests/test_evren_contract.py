"""Compare the emitted JSON with a dated public EVREN contract snapshot."""
import json
from pathlib import Path

from backend.evren import EvrenClient
from backend.gateway import MockPlanner


def test_emitted_plan_matches_official_contract_snapshot():
    contract = json.loads((Path(__file__).parent / "fixtures/evren_chat_contract.json").read_text(encoding="utf-8"))
    schema = contract["request_schema"]
    instruction = "Contract test only; no external execution."
    captured = []
    client = EvrenClient("mock-contract-credential")

    def mock_request(method, endpoint, payload=None):
        assert method == contract["method"]
        assert "/v1" + endpoint == contract["path"]
        captured.append(payload)
        return {
            "choices": [{"message": {"content": json.dumps(MockPlanner().plan(instruction))}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }

    client.request = mock_request
    assert client.plan(contract["model"]["id"], instruction).status == "ok"
    assert len(captured) == 1
    payload = captured[0]
    assert set(schema["required"]) <= payload.keys()
    assert schema["properties"]["model"]["type"] == "string"
    assert payload["model"] == contract["model"]["id"]
    assert schema["properties"]["messages"]["type"] == "array"
    assert schema["properties"]["messages"]["items"]["type"] == "object"
    assert [message["role"] for message in payload["messages"]] == ["system", "user"]
    assert all(isinstance(message["content"], str) for message in payload["messages"])
    assert {"type": "integer"} in schema["properties"]["max_tokens"]["anyOf"]
    assert type(payload["max_tokens"]) is int and payload["max_tokens"] == 800
    assert payload["max_tokens"] < contract["model"]["context_length"]
    assert payload["stream"] is False
    assert "response_format" not in schema["properties"]
    assert schema["additionalProperties"] is True
    assert contract["model"]["capabilities"]["response_format"] is True
    assert payload["response_format"] == {"type": "json_object"}
    assert "tools" not in payload and "evren_tools" not in payload
