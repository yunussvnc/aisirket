import pytest
from pydantic import ValidationError

from backend.gateway import Gateway, MockPlanner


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
