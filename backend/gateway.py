from typing import TYPE_CHECKING, Literal, Protocol

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError


if TYPE_CHECKING:
    from backend.evren import EvrenClient, Outcome


class PlanStep(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    department: Literal[
        "Pazarlama", "Satış", "Finans", "Yazılım ve Ürün",
        "Müşteri Hizmetleri", "İş ve Freelance Fırsatları",
    ]
    action: str = Field(min_length=1, max_length=250)


class AtlasPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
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


class OllamaPlanner:
    def __init__(self, model: str, client: httpx.Client) -> None:
        self.model = model
        self.client = client

    def plan(self, instruction: str) -> dict[str, object]:
        response = self.client.post("/api/chat", json={
            "model": self.model,
            "stream": False,
            "format": AtlasPlan.model_json_schema(),
            "options": {"num_predict": 800, "temperature": 0},
            "messages": [
                {"role": "system", "content": "Türkçe bir görev planı üret. Dış işlemler devre dışıdır."},
                {"role": "user", "content": instruction},
            ],
        })
        response.raise_for_status()
        envelope = response.json()
        if not isinstance(envelope, dict) or not isinstance(envelope.get("message"), dict):
            raise ValueError("Ollama yanıt zarfı geçersiz")
        content = envelope["message"].get("content")
        if not isinstance(content, str):
            raise ValueError("Ollama yanıt metni geçersiz")
        return AtlasPlan.model_validate_json(content).model_dump()


class Gateway:
    def __init__(
        self, local_provider: PlanningProvider, preferred: OllamaPlanner | None = None
    ) -> None:
        self._local_provider = local_provider
        self._preferred = preferred

    def plan_evren(self, provider: "EvrenClient", model: str, instruction: str) -> "Outcome":
        return provider.plan(model, instruction)

    def run_department(self, provider: "EvrenClient", model: str, job: str, evidence: dict[str, object]) -> "Outcome":
        return provider.execute(model, job, evidence)

    def atlas_plan(self, instruction: str) -> AtlasPlan:
        return self.plan_with_source(instruction)[0]

    def plan_with_source(self, instruction: str) -> tuple[AtlasPlan, Literal["MOCK", "OLLAMA"]]:
        if self._preferred is not None:
            try:
                plan = AtlasPlan.model_validate(self._preferred.plan(instruction))
                if plan.objective == instruction:
                    return plan, "OLLAMA"
            except (httpx.HTTPError, ValidationError, ValueError):
                pass
        return AtlasPlan.model_validate(self._local_provider.plan(instruction)), "MOCK"
