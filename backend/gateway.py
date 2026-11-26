from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class PlanStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    department: Literal["Pazarlama", "Satış", "Finans", "Yazılım ve Ürün", "İş ve Freelance Fırsatları"]
    action: str = Field(min_length=1, max_length=250)


class AtlasPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    objective: str = Field(min_length=1, max_length=2000, pattern=r"\S")
    steps: list[PlanStep] = Field(min_length=1, max_length=5)
    external_execution: Literal[False]


class PlanningProvider(Protocol):
    def plan(self, instruction: str) -> dict[str, object]: ...


class MockPlanner:
    def plan(self, instruction: str) -> dict[str, object]:
        return {
            "objective": instruction,
            "steps": [
                {"department": "Pazarlama", "action": "İhtiyacı ve başarı ölçütlerini belirle."},
                {"department": "Finans", "action": "Maliyet tahminini patron incelemesine hazırla."},
            ],
            "external_execution": False,
        }


class Gateway:
    def __init__(self, local_provider: PlanningProvider) -> None:
        self._local_provider = local_provider

    def atlas_plan(self, instruction: str) -> AtlasPlan:
        return AtlasPlan.model_validate(self._local_provider.plan(instruction))
