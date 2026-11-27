"""EVREN transport. No call accepts tool definitions or follows redirects."""

import argparse
import asyncio
import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from backend.gateway import AtlasPlan

BASE_URL = "https://evren-llmapi.ssyz.org.tr/v1"
MAX_OUTPUT_TOKENS = 800
MAX_INPUT_BYTES = 4000
MAX_REPORTED_TOKENS = 8000
METADATA_TIMEOUT_SECONDS = 8
INFERENCE_TIMEOUT_SECONDS = 120
Status = Literal["ok", "quota", "timeout", "invalid_response", "http_error", "transport_error", "access_denied"]


class DepartmentOutput(BaseModel):
    result: str = Field(min_length=1, max_length=1800, pattern=r"\S")
    external_execution: Literal[False]


class Usage(BaseModel):
    prompt_tokens: int = Field(ge=0, le=2_147_483_647, strict=True)
    completion_tokens: int = Field(ge=0, le=2_147_483_647, strict=True)
    total_tokens: int = Field(ge=0, le=2_147_483_647, strict=True)


@dataclass(frozen=True)
class Outcome:
    status: Status
    plan: AtlasPlan | None = None
    usage: Usage | None = None
    output: DepartmentOutput | None = None


class EvrenError(Exception):
    def __init__(self, status: Status):
        self.status = status
        super().__init__(status)


def read_config(path: Path = Path(".env")) -> dict[str, str]:
    if not path.is_file():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator and (key.strip().startswith("EVREN_") or key.strip() == "PAID_API_ENABLED"):
            values[key.strip()] = value.strip().strip("\"'")
    return values


def approved_model(config: dict[str, str], now: datetime) -> str | None:
    if (config.get("EVREN_ENABLED") != "true" or config.get("PAID_API_ENABLED") != "false"
            or config.get("EVREN_API_KEY") in {None, "", "buraya_api_anahtarin"} or config.get("EVREN_ZERO_CR_APPROVED") != "true"):
        return None
    try:
        expires = datetime.fromisoformat(config.get("EVREN_FREE_VERIFIED_UNTIL", ""))
    except ValueError:
        return None
    if expires.tzinfo is None or expires <= now or (expires - now).total_seconds() > 86400:
        return None
    return config.get("EVREN_MODEL") or None


class EvrenClient:
    def __init__(
        self, key: str, transport: httpx.AsyncBaseTransport | None = None, *, trust_env: bool = True,
    ) -> None:
        self.key = key
        self.transport = transport
        self.trust_env = trust_env

    def request(self, method: str, endpoint: str, payload: dict[str, object] | None = None) -> object:
        return asyncio.run(self._request(method, endpoint, payload))

    async def _request(self, method: str, endpoint: str, payload: dict[str, object] | None) -> object:
        deadline = INFERENCE_TIMEOUT_SECONDS if method == "POST" else METADATA_TIMEOUT_SECONDS
        try:
            openapi = endpoint == "/openapi.json"
            url = (BASE_URL.removesuffix("/v1") if openapi else BASE_URL) + endpoint
            headers = {} if openapi else {"Authorization": f"Bearer {self.key}"}
            # HTTPX inactivity limits are per phase. The outer deadline also
            # bounds the combined connection, response headers and streamed body.
            async with asyncio.timeout(deadline), httpx.AsyncClient(
                transport=self.transport, trust_env=self.trust_env,
                timeout=httpx.Timeout(deadline, connect=min(8, deadline)),
            ) as client, client.stream(method, url, json=payload, headers=headers, follow_redirects=False) as response:
                if response.status_code in {402, 429}:
                    raise EvrenError("quota")
                if response.status_code in {401, 403, 451}:
                    raise EvrenError("access_denied")
                response.raise_for_status()
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > 256_000:
                        raise EvrenError("invalid_response")
                    body.extend(chunk)
                if endpoint == "/terms/text" and response.headers.get("content-type", "").startswith("text/plain"):
                    return body.decode("utf-8")
                return json.loads(body)
        except (TimeoutError, httpx.TimeoutException):
            raise EvrenError("timeout") from None
        except httpx.HTTPStatusError:
            raise EvrenError("http_error") from None
        except httpx.HTTPError:
            raise EvrenError("transport_error") from None
        except (ValueError, TypeError):
            raise EvrenError("invalid_response") from None

    def metadata(self) -> dict[str, dict[str, object]]:
        results: dict[str, dict[str, object]] = {}
        for name, path in (
            ("models", "/models"), ("quota", "/quota"),
            ("terms_text", "/terms/text"), ("terms_status", "/terms/status"),
        ):
            try:
                results[name] = {"status": "ok", "data": self.request("GET", path)}
            except EvrenError as error:
                results[name] = {"status": error.status}
        return results

    def plan(self, model: str, instruction: str) -> Outcome:
        if len(instruction.encode("utf-8")) > MAX_INPUT_BYTES:
            return Outcome("invalid_response")
        rules = (
            "Türkçe ve yalnızca JSON ile yanıtla. Hedef metnini aynen objective alanına yaz. "
            "Yalnızca mevcut departmanlara plan adımları öner. Bilinmeyen veriyi uydurma. "
            "external_execution false olmalı. Araç veya harici işlem isteme. Şema: "
            + json.dumps(AtlasPlan.model_json_schema(), ensure_ascii=False)
        )
        return self.complete(model, rules, instruction)

    def execute(self, model: str, job: str, evidence: dict[str, object]) -> Outcome:
        rules = (
            "Türkçe bir inceleme üret. Yalnızca verilen şirket özetini kanıt olarak kullan. "
            "Veri yoksa belirt. Eylem gerçekleştirdiğini iddia etme. Harici işlem yapma. "
            "JSON şeması: " + json.dumps(DepartmentOutput.model_json_schema(), ensure_ascii=False)
        )
        instruction = json.dumps({"job": job, "evidence": evidence}, ensure_ascii=False)
        return self.complete(model, rules, instruction, department=True)

    def complete(self, model: str, rules: str, instruction: str, department: bool = False) -> Outcome:
        try:
            result = self.request("POST", "/chat/completions", {
                "model": model, "stream": False, "max_tokens": MAX_OUTPUT_TOKENS,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": rules}, {"role": "user", "content": instruction}],
            })
        except EvrenError as error:
            return Outcome(error.status)
        if not isinstance(result, dict):
            return Outcome("invalid_response")
        try:
            usage = Usage.model_validate(result.get("usage"))
        except ValidationError:
            return Outcome("invalid_response")
        try:
            message = result["choices"][0]["message"]
            if (message.get("tool_calls") or message.get("function_call")
                    or usage.completion_tokens > MAX_OUTPUT_TOKENS
                    or usage.total_tokens > MAX_REPORTED_TOKENS
                    or usage.total_tokens != usage.prompt_tokens + usage.completion_tokens):
                return Outcome("invalid_response", usage=usage)
            if department:
                output = DepartmentOutput.model_validate_json(message["content"])
                return Outcome("ok", usage=usage, output=output)
            plan = AtlasPlan.model_validate_json(message["content"])
            if plan.objective != instruction:
                return Outcome("invalid_response", usage=usage)
        except (KeyError, IndexError, TypeError, AttributeError, ValidationError):
            return Outcome("invalid_response", usage=usage)
        return Outcome("ok", plan, usage)


def main() -> int:
    """Read-only discovery. It never accepts terms or starts inference."""
    parser = argparse.ArgumentParser(description="EVREN salt okunur bağlantı ve metadata kontrolü")
    parser.add_argument("--direct", action="store_true", help="Oracle sunucusunun doğrudan HTTPS bağlantısını kullan")
    parser.add_argument("--openapi-only", action="store_true", help="Anahtarsız API sözleşmesini kontrol et")
    args = parser.parse_args()
    key = read_config().get("EVREN_API_KEY", "")
    provider = EvrenClient(key, trust_env=not args.direct)
    if args.direct or args.openapi_only:
        try:
            spec = provider.request("GET", "/openapi.json")
            if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
                raise EvrenError("invalid_response")
            print("EVREN OpenAPI doğrulandı.")
        except EvrenError as error:
            print(f"EVREN OpenAPI başarısız: {error.status}")
            return 1
    if args.openapi_only:
        return 0
    if not key or key == "buraya_api_anahtarin":
        print("EVREN_API_KEY yerel .env dosyasında bulunamadı.")
        return 1
    metadata = provider.metadata()
    print(json.dumps(metadata, ensure_ascii=False, indent=2).replace(key, "[GİZLİ]"))
    return 0 if all(item["status"] == "ok" for item in metadata.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
