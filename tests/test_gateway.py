import httpx
import pytest
from pydantic import ValidationError

from backend.gateway import Gateway, MockPlanner, OllamaPlanner


def test_mock_atlas_plan():
    plan = Gateway(MockPlanner()).atlas_plan("Hizmet fiyatını değerlendir")
    assert plan.objective == "Hizmet fiyatını değerlendir"
    assert plan.steps[-1].department == "Finans"
    assert plan.external_execution is False


def test_gateway_rejects_external_execution():
    class InvalidPlanner:
        def plan(self, instruction: str) -> dict[str, object]:
            return {**MockPlanner().plan(instruction), "external_execution": True}

    with pytest.raises(ValidationError):
        Gateway(InvalidPlanner()).atlas_plan("Hizmet fiyatını değerlendir")


@pytest.mark.parametrize("available", [True, False])
def test_ollama_routing(available):
    instruction = "Hizmet fiyatını değerlendir"
    expected = Gateway(MockPlanner()).atlas_plan(instruction)

    def server(request):
        assert request.url.path == "/api/chat"
        if not available:
            return httpx.Response(503)
        return httpx.Response(200, json={"message": {"content": expected.model_dump_json()}})

    with httpx.Client(base_url="http://127.0.0.1:11434", transport=httpx.MockTransport(server)) as client:
        plan, source = Gateway(MockPlanner(), OllamaPlanner("test-local-model", client)).plan_with_source(instruction)
        assert plan == expected
        assert source == ("OLLAMA" if available else "MOCK")
