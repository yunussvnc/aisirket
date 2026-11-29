"""EVREN transport. No call accepts tool definitions or follows redirects."""

import argparse
import asyncio
import json
import os
import re
from collections.abc import Mapping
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
MAX_RESPONSE_BYTES = 256_000
MAX_ERROR_BYTES = 16_384
Status = Literal["ok", "quota", "timeout", "invalid_response", "http_error", "transport_error", "access_denied"]

# Provider text can echo credentials, prompts or customer data. Diagnostics use
# fixed vocabulary instead of trying to redact arbitrary free-form messages.
SAFE_ERROR_CODES = frozenset({
    "invalid_request", "invalid_request_error", "validation_error", "unsupported_parameter",
    "unsupported_value", "unsupported_response_format", "model_not_found", "model_unavailable",
    "model_not_available", "invalid_api_key", "authentication_error", "permission_denied",
    "insufficient_quota", "rate_limit_exceeded", "server_error", "upstream_error",
    "internal_error", "context_length_exceeded", "billing_pending", "request_too_large",
})
SAFE_PARAMETERS = frozenset({
    "model", "messages", "max_tokens", "response_format", "stream", "temperature",
    "top_p", "tools", "tool_choice", "reasoning_effort", "thinking",
})
REQUEST_ID_HEADERS = ("x-request-id", "request-id", "x-correlation-id")
# The live gateway answers errors as {"error": {"message", "type", "param",
# "code", "request_id"}} with codes such as "unauthorized" or "http_404"
# (observed with unauthenticated GETs on 2026-11-28). Such identifiers are
# vocabulary, not free text: lowercase letters with underscores, or http_NNN.
# Digits are not allowed elsewhere so that a reflected key cannot pass.
SAFE_CODE_PATTERN = re.compile(r"(?:[a-z]{2,24}(?:_[a-z]{2,24}){0,4}|http_[1-5][0-9]{2})")
# Correlation headers the gateway exposes (Access-Control-Expose-Headers).
# Each value is checked against a narrow shape before it enters a diagnostic.
ROUTING_REASON_PATTERN = re.compile(r"[a-z]{2,24}(?:[_-][a-z]{2,24}){0,4}")
MODEL_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9.\-]{0,62}")
CREDIT_PATTERN = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,8})?")


@dataclass(frozen=True)
class Diagnostic:
    http_status: int | None = None
    request_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None

    def as_dict(self) -> dict[str, int | str | None]:
        return {
            "http_status": self.http_status, "request_id": self.request_id,
            "error_code": self.error_code, "error_message": self.error_message,
        }


def http_failure_status(code: int) -> Status:
    if code in {402, 429}:
        return "quota"
    if code in {401, 403, 451}:
        return "access_denied"
    return "http_error"


def safe_request_id(value: object, key: str, private_values: tuple[str, ...] = ()) -> str | None:
    # EVREN request IDs are UUIDs. Arbitrary prefixed text could contain a
    # reflected credential or customer value, so fail closed on other forms.
    if not isinstance(value, str):
        return None
    structured = (
        re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", value)
        or re.fullmatch(r"[0-9a-fA-F]{32}", value)
    )
    if not structured:
        return None
    folded = value.casefold()
    compact = folded.replace("-", "")
    private = (key, *private_values)
    for item in private:
        if not item:
            continue
        folded_private = item.casefold()
        compact_private = folded_private.replace("-", "")
        if (folded_private in folded or folded in folded_private
                or (compact_private and (compact_private in compact or compact in compact_private))):
            return None
    return value


def response_request_id(
    headers: httpx.Headers, key: str, body: object = None, private_values: tuple[str, ...] = (),
) -> str | None:
    for name in REQUEST_ID_HEADERS:
        candidate = safe_request_id(headers.get(name), key, private_values)
        if candidate is not None:
            return candidate
    if isinstance(body, dict):
        candidates = [body.get("request_id")]
        error = body.get("error")
        if isinstance(error, dict):
            candidates.append(error.get("request_id"))
        for value in candidates:
            candidate = safe_request_id(value, key, private_values)
            if candidate is not None:
                return candidate
    return None


def _compact(value: str) -> str:
    return re.sub(r"[\W_]+", "", value.casefold())


def reflects_private(value: str, key: str, private_values: tuple[str, ...] = ()) -> bool:
    # Separator-insensitive, so "private-credential" also blocks "private_credential".
    compact = _compact(value)
    if not compact:
        return True
    for item in (key, *private_values):
        private = _compact(item) if item else ""
        if private and (compact in private or private in compact):
            return True
    return False


def safe_error_code(value: object, key: str, private_values: tuple[str, ...] = ()) -> str | None:
    if not isinstance(value, str):
        return None
    if value in SAFE_ERROR_CODES or value in {"unauthorized", "model_overloaded"}:
        return value
    if not re.fullmatch(r"http_[1-5][0-9]{2}", value) or reflects_private(value, key, private_values):
        return None
    return value


def gateway_context(headers: httpx.Headers, key: str, private_values: tuple[str, ...] = ()) -> str:
    """Short, shape-checked summary of EVREN routing, retry and credit headers."""
    parts = []
    retry = headers.get("retry-after", "")
    if re.fullmatch(r"[0-9]{1,5}", retry) and int(retry) <= 86400 and not reflects_private(retry, key, private_values):
        parts.append(f"Retry-After {int(retry)} sn")
    model = headers.get("x-evren-routed-model", "")
    if model in {"deepseek-v4.1-flash", "glm-5.3", "qwen3.8-flash-next", "gemma-4-31b", "qwen3-vl-30b", "auto"} and not reflects_private(model, key, private_values):
        parts.append(f"model {model}")
    reason = headers.get("x-evren-routing-reason", "")
    if reason in {"fair_share", "load_balance", "fallback", "explicit", "auto", "capacity"} and not reflects_private(reason, key, private_values):
        parts.append(f"yönlendirme {reason}")
    for name, title in (("x-evren-credits-remaining", "kalan CR"), ("x-evren-credits-held", "bekleyen CR")):
        value = headers.get(name, "")
        if CREDIT_PATTERN.fullmatch(value) and (not value.strip("0.") or not reflects_private(value, key, private_values)):
            parts.append(f"{title} {value}")
    return "; ".join(parts)


def http_diagnostic(
    code: int, headers: httpx.Headers, body: bytes, key: str, private_values: tuple[str, ...] = (),
    label: str = "EVREN",
) -> Diagnostic:
    """Keep bounded, allowlisted correlation and classification, never raw text."""
    parsed: object = None
    try:
        parsed = json.loads(body)
    except (ValueError, TypeError, RecursionError):
        pass
    error: object = parsed.get("error", parsed) if isinstance(parsed, dict) else None
    safe_code = None
    parameter = None
    if isinstance(error, dict):
        # Prefer the specific gateway code (e.g. "http_404") over the generic type.
        for name in ("code", "type"):
            candidate = safe_error_code(error.get(name), key, private_values)
            if candidate is not None:
                safe_code = candidate
                break
        candidate = error.get("param")
        if isinstance(candidate, str) and candidate in SAFE_PARAMETERS:
            parameter = candidate
        # Semantic extraction is deliberately lossy: the original message is
        # neither returned nor logged, even after apparent credential masking.
        message = error.get("message")
        if isinstance(message, str) and any(word in message.lower() for word in ("unsupported", "not supported")):
            if parameter is None:
                parameter = next((name for name in sorted(SAFE_PARAMETERS) if name in message), None)
            if safe_code is None and parameter is not None:
                safe_code = "unsupported_parameter"
    if parameter is None and isinstance(parsed, dict) and isinstance(parsed.get("detail"), list):
        for item in parsed["detail"]:
            if not isinstance(item, dict) or not isinstance(item.get("loc"), list):
                continue
            parameter = next((part for part in item["loc"] if isinstance(part, str) and part in SAFE_PARAMETERS), None)
            if parameter is not None:
                safe_code = safe_code or "validation_error"
                break
    message = f"{label} HTTP {code}: {http_failure_status(code)}."
    if safe_code:
        message += f" Kod: {safe_code}."
    if parameter:
        message += f" Alan: {parameter}."
    context = gateway_context(headers, key, private_values)
    if context:
        message += f" Gateway: {context}."
    message = message[:256]
    return Diagnostic(code, response_request_id(headers, key, parsed, private_values), safe_code, message)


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
    diagnostic: Diagnostic | None = None


class EvrenError(Exception):
    def __init__(self, status: Status, diagnostic: Diagnostic | None = None):
        self.status = status
        self.diagnostic = diagnostic
        super().__init__(status)


def read_config(path: Path = Path(".env"), environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """EVREN_* ve PAID_API_ENABLED: süreç ortamı + isteğe bağlı `.env`; dosya değeri ortamı geçersiz kılar."""
    def wanted(key: str) -> bool:
        return key.startswith("EVREN_") or key == "PAID_API_ENABLED"
    values = {key: value.strip().strip("\"'") for key, value in (os.environ if environ is None else environ).items() if wanted(key)}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and wanted(key.strip()):
                values[key.strip()] = value.strip().strip("\"'")
    return values


def thinking_setting(config: dict[str, str]) -> bool | None:
    """EVREN_THINKING=true/false sends the switch; anything else omits it."""
    return {"true": True, "false": False}.get(config.get("EVREN_THINKING", "").strip().lower())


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
        thinking: bool | None = None, base_url: str = BASE_URL, label: str = "EVREN", send_auth: bool = True,
    ) -> None:
        self.key = key
        # Ortak LLM geçidi aynı güvenli taşımayı diğer sağlayıcılar için yeniden kullanır;
        # varsayılanlar EVREN davranışını değiştirmez.
        self.base_url = base_url
        self.label = label
        self.send_auth = send_auth
        self.last_retry_after: int | None = None
        # None keeps the historical payload. The model registry advertises a
        # `thinking` switch; reasoning traces share the max_tokens budget.
        self.thinking = thinking
        self.transport = transport
        self.trust_env = trust_env
        self._last_diagnostic: Diagnostic | None = None

    def request(self, method: str, endpoint: str, payload: dict[str, object] | None = None) -> object:
        self._last_diagnostic = None
        self.last_retry_after = None
        return asyncio.run(self._request(method, endpoint, payload))

    async def _request(self, method: str, endpoint: str, payload: dict[str, object] | None) -> object:
        deadline = INFERENCE_TIMEOUT_SECONDS if method == "POST" else METADATA_TIMEOUT_SECONDS
        http_status = None
        request_id = None
        failure: Status | None = None
        private_content = []
        messages = payload.get("messages") if payload else None
        if isinstance(messages, list):
            for message in messages:
                value = message.get("content") if isinstance(message, dict) else None
                if isinstance(value, str):
                    private_content.append(value)
        private_values = tuple(private_content)
        try:
            openapi = endpoint == "/openapi.json"
            url = (self.base_url.removesuffix("/v1") if openapi else self.base_url) + endpoint
            headers = {} if openapi or not self.send_auth else {"Authorization": f"Bearer {self.key}"}
            # HTTPX inactivity limits are per phase. The outer deadline also
            # bounds the combined connection, response headers and streamed body.
            async with asyncio.timeout(deadline), httpx.AsyncClient(
                transport=self.transport, trust_env=self.trust_env,
                timeout=httpx.Timeout(deadline, connect=min(8, deadline)),
            ) as client, client.stream(method, url, json=payload, headers=headers, follow_redirects=False) as response:
                http_status = response.status_code
                retry_value = response.headers.get("retry-after", "")
                self.last_retry_after = min(int(retry_value), 3600) if re.fullmatch(r"[0-9]{1,9}", retry_value) else None
                request_id = response_request_id(response.headers, self.key, private_values=private_values)
                self._last_diagnostic = Diagnostic(http_status, request_id)
                failure = http_failure_status(http_status) if not 200 <= http_status < 300 else None
                limit = MAX_ERROR_BYTES if failure else MAX_RESPONSE_BYTES
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > limit:
                        diagnostic = Diagnostic(
                            http_status, request_id, "error_body_too_large" if failure else "response_too_large",
                            f"{self.label} hata gövdesi güvenli sınırı aştı." if failure else f"{self.label} yanıtı güvenli sınırı aştı.",
                        )
                        raise EvrenError(failure or "invalid_response", diagnostic)
                    body.extend(chunk)
                if failure:
                    raise EvrenError(failure, http_diagnostic(
                        http_status, response.headers, bytes(body), self.key, private_values, self.label,
                    ))
                if endpoint == "/terms/text" and response.headers.get("content-type", "").startswith("text/plain"):
                    return body.decode("utf-8")
                return json.loads(body)
        except (TimeoutError, httpx.TimeoutException):
            diagnostic = Diagnostic(
                http_status, request_id, "error_body_timeout" if failure else "timeout",
                f"{self.label} HTTP hata gövdesi zaman sınırında tamamlanmadı." if failure else f"{self.label} isteği zaman sınırını aştı.",
            )
            raise EvrenError(failure or "timeout", diagnostic) from None
        except httpx.HTTPStatusError as error:
            code = error.response.status_code
            raise EvrenError(http_failure_status(code), http_diagnostic(
                code, error.response.headers, b"", self.key, private_values, self.label,
            )) from None
        except httpx.HTTPError:
            raise EvrenError(failure or "transport_error", Diagnostic(
                http_status, request_id, "error_body_transport" if failure else "transport_error",
                f"{self.label} HTTP hata gövdesi tamamlanamadı." if failure else f"{self.label} bağlantısı tamamlanamadı.",
            )) from None
        except (ValueError, TypeError, RecursionError):
            raise EvrenError("invalid_response", Diagnostic(
                http_status, request_id, "invalid_json", f"{self.label} yanıtı geçerli JSON değil.",
            )) from None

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
                if error.diagnostic is not None:
                    results[name]["diagnostic"] = error.diagnostic.as_dict()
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
            payload: dict[str, object] = {
                "model": model, "stream": False, "max_tokens": MAX_OUTPUT_TOKENS,
                "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": rules}, {"role": "user", "content": instruction}],
            }
            if self.thinking is not None:
                payload["thinking"] = self.thinking
            result = self.request("POST", "/chat/completions", payload)
        except EvrenError as error:
            return Outcome(error.status, diagnostic=error.diagnostic)
        if not isinstance(result, dict):
            return self._invalid_outcome()
        try:
            usage = Usage.model_validate(result.get("usage"))
        except ValidationError:
            return self._invalid_outcome()
        try:
            message = result["choices"][0]["message"]
            if (message.get("tool_calls") or message.get("function_call")
                    or usage.completion_tokens > MAX_OUTPUT_TOKENS
                    or usage.total_tokens > MAX_REPORTED_TOKENS
                    or usage.total_tokens != usage.prompt_tokens + usage.completion_tokens):
                return self._invalid_outcome(usage)
            if department:
                output = DepartmentOutput.model_validate_json(message["content"])
                return Outcome("ok", usage=usage, output=output, diagnostic=self._last_diagnostic)
            plan = AtlasPlan.model_validate_json(message["content"])
            if plan.objective != instruction:
                return self._invalid_outcome(usage)
        except (KeyError, IndexError, TypeError, AttributeError, ValidationError):
            return self._invalid_outcome(usage)
        return Outcome("ok", plan, usage, diagnostic=self._last_diagnostic)

    def _invalid_outcome(self, usage: Usage | None = None) -> Outcome:
        context = self._last_diagnostic or Diagnostic()
        return Outcome("invalid_response", usage=usage, diagnostic=Diagnostic(
            context.http_status, context.request_id, "invalid_response",
            "EVREN yanıtı beklenen plan veya kullanım şemasını karşılamadı.",
        ))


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
