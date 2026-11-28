"""HTTP simulations only; these tests never use a real provider transport."""

import asyncio
from dataclasses import FrozenInstanceError
import json
import unittest
from unittest.mock import patch
from urllib.parse import quote

import httpx

from backend.evren import Diagnostic, EvrenClient, EvrenError, MAX_ERROR_BYTES, MAX_RESPONSE_BYTES, safe_request_id
from backend.gateway import MockPlanner


KEY = "sk-sentinel-private-credential/with+symbols"
PRIVATE = "sentinel private customer and prompt data"


def correlation_id(number):
    return f"00000000-0000-4000-8000-{number:012x}"


class DiagnosticTests(unittest.TestCase):
    def client(self, handler):
        return EvrenClient(KEY, httpx.MockTransport(handler), trust_env=False)

    def assert_private_absent(self, value):
        rendered = repr(value)
        for private in (KEY, PRIVATE, quote(KEY, safe=""), quote(PRIVATE, safe="")):
            self.assertNotIn(private, rendered)

    def test_http_matrix_retains_status_and_bounded_request_id(self):
        cases = (
            (301, "http_error"), (307, "http_error"), (400, "http_error"),
            (401, "access_denied"), (402, "quota"), (403, "access_denied"),
            (404, "http_error"), (405, "http_error"), (409, "http_error"),
            (415, "http_error"), (422, "http_error"), (429, "quota"),
            (451, "access_denied"), (500, "http_error"), (502, "http_error"),
            (503, "http_error"), (504, "http_error"),
        )
        for code, expected in cases:
            with self.subTest(code=code):
                calls = []

                def handler(request):
                    calls.append(request.url)
                    self.assertEqual(request.headers["authorization"], "Bearer " + KEY)
                    return httpx.Response(code, headers={"X-Request-ID": correlation_id(code)}, json={
                        "error": {"code": "upstream_error", "message": PRIVATE + KEY},
                    })

                result = self.client(handler).plan("example", PRIVATE)
                self.assertEqual(result.status, expected)
                self.assertEqual(result.diagnostic.http_status, code)
                self.assertEqual(result.diagnostic.request_id, correlation_id(code))
                self.assertEqual(len(calls), 1)
                self.assertLessEqual(len(result.diagnostic.error_message), 256)
                self.assert_private_absent(result)

    def test_redirect_is_not_followed(self):
        calls = []

        def handler(request):
            calls.append(str(request.url))
            return httpx.Response(302, headers={"Location": "https://other.invalid/" + quote(KEY, safe="")})

        result = self.client(handler).plan("example", PRIVATE)
        self.assertEqual(result.status, "http_error")
        self.assertEqual(result.diagnostic.http_status, 302)
        self.assertEqual(calls, ["https://evren-llmapi.ssyz.org.tr/v1/chat/completions"])
        self.assert_private_absent(result)

    def test_structured_error_uses_only_fixed_vocabulary(self):
        body = {"error": {
            "code": "unsupported_parameter", "param": "response_format",
            "message": "Unsupported response_format; Authorization: Bearer " + KEY + " " + PRIVATE,
            "debug": {"headers": {"Authorization": KEY}, "input": PRIVATE},
        }}
        result = self.client(lambda request: httpx.Response(
            422, json=body, headers={"x-request-id": correlation_id(123)},
        )).plan("example", PRIVATE)
        self.assertEqual(result.diagnostic.error_code, "unsupported_parameter")
        self.assertIn("Alan: response_format.", result.diagnostic.error_message)
        self.assert_private_absent(result)

    def test_unknown_or_encoded_error_text_is_discarded(self):
        body = {"error": {"code": quote(KEY, safe=""), "type": PRIVATE,
                          "param": PRIVATE, "message": quote(PRIVATE, safe=""),
                          "request_id": quote(KEY, safe="")}}
        result = self.client(lambda request: httpx.Response(400, json=body)).plan("example", PRIVATE)
        self.assertIsNone(result.diagnostic.error_code)
        self.assertIsNone(result.diagnostic.request_id)
        self.assertEqual(result.diagnostic.error_message, "EVREN HTTP 400: http_error.")
        self.assert_private_absent(result)

    def test_semantic_unsupported_parameter_message_is_not_copied(self):
        result = self.client(lambda request: httpx.Response(400, json={"error": {
            "message": "response_format is not supported; " + PRIVATE + KEY,
        }})).plan("example", PRIVATE)
        self.assertEqual(result.diagnostic.error_code, "unsupported_parameter")
        self.assertIn("response_format", result.diagnostic.error_message)
        self.assert_private_absent(result)

    def test_validation_detail_does_not_retain_input_or_free_text(self):
        result = self.client(lambda request: httpx.Response(422, json={"detail": [{
            "loc": ["body", "messages", 0, "content"], "input": PRIVATE,
            "msg": KEY + PRIVATE, "ctx": {"secret": KEY},
        }]})).plan("example", PRIVATE)
        self.assertEqual(result.diagnostic.error_code, "validation_error")
        self.assertIn("Alan: messages.", result.diagnostic.error_message)
        self.assert_private_absent(result)

    def test_request_id_fallback_and_secret_header_rejection(self):
        for headers, body, expected in (
            ({"x-request-id": KEY}, {"request_id": correlation_id(123)}, correlation_id(123)),
            ({"x-request-id": "req-" + KEY}, {}, None),
            ({"request-id": "01234567-89ab-cdef-0123-456789abcdef"}, {}, "01234567-89ab-cdef-0123-456789abcdef"),
            ({"x-correlation-id": correlation_id(42).replace("-", "")}, {}, correlation_id(42).replace("-", "")),
            ({}, {"error": {"request_id": correlation_id(43)}}, correlation_id(43)),
            ({"x-request-id": "req-private-echo"}, {}, None),
        ):
            with self.subTest(expected=expected):
                result = self.client(lambda request: httpx.Response(503, headers=headers, json=body)).plan(
                    "example", "req-private-echo",
                )
                self.assertEqual(result.diagnostic.request_id, expected)
                self.assert_private_absent(result)
        for candidate in ("customer-private-value", "req-newline\nsecret", "req-" + "a" * 128,
                          "req-Bearer-credential", "req-eyJabcdef", "req-sk-secret", "req-" + quote(KEY, safe=""),
                          "req-00000000-0000-4000-8000-000000000001", "req-customer-secret"):
            self.assertIsNone(safe_request_id(candidate, KEY))

    def test_request_id_rejects_private_or_credential_substrings_in_both_directions(self):
        candidate = correlation_id(1234)
        for key, private_values in (
            (candidate, ()),
            ("sk-" + candidate + "-credential", ()),
            (KEY, ("Customer UUID: " + candidate + "; confidential",)),
            (KEY, (candidate[:8],)),
            (KEY, (candidate.upper(),)),
        ):
            with self.subTest(key_length=len(key), private_count=len(private_values)):
                self.assertIsNone(safe_request_id(candidate, key, private_values))
        compact = candidate.replace("-", "")
        self.assertIsNone(safe_request_id(compact, compact))
        prompt = "Private customer identifier: " + candidate
        result = self.client(lambda request: httpx.Response(
            400, headers={"x-request-id": candidate}, json={"error": {"message": prompt}},
        )).plan("example", prompt)
        self.assertIsNone(result.diagnostic.request_id)
        self.assertNotIn(candidate, repr(result))
        self.assertNotIn(prompt, repr(result))

    def test_uuid_hyphen_variants_cannot_echo_private_values(self):
        hyphenated = "12345678-1234-4234-8234-123456789abc"
        compact = hyphenated.replace("-", "")
        for candidate, key, private_values in (
            (compact, hyphenated, ()),
            (hyphenated, compact, ()),
            (compact, "sk-" + hyphenated + "-suffix", ()),
            (hyphenated, "sk-" + compact + "-suffix", ()),
            (compact, KEY, ("Private customer UUID: " + hyphenated + "; confidential",)),
            (hyphenated, KEY, ("System confidential UUID: " + compact.upper(),)),
        ):
            with self.subTest(candidate=candidate, private_count=len(private_values)):
                self.assertIsNone(safe_request_id(candidate, key, private_values))
        unrelated = correlation_id(9988)
        self.assertEqual(safe_request_id(unrelated, "sk-" + hyphenated, ("System " + compact,)), unrelated)
        for candidate, private_id in ((compact, hyphenated), (hyphenated, compact)):
            prompt = "Private customer identifier: " + private_id
            result = self.client(lambda request: httpx.Response(
                400, headers={"x-request-id": candidate}, json={"error": {"message": prompt}},
            )).plan("example", prompt)
            self.assertIsNone(result.diagnostic.request_id)
            self.assertNotIn(candidate, repr(result))
            self.assertNotIn(private_id, repr(result))

    def test_html_malformed_and_oversize_errors_preserve_http_classification(self):
        for body, oversized in (
            (("<html>" + KEY + PRIVATE + "</html>").encode(), False),
            (b'{"error":', False),
            (b"[" * 1100 + b"]" * 1100, False),
            ((KEY + PRIVATE).encode() * MAX_ERROR_BYTES, True),
        ):
            with self.subTest(oversized=oversized):
                result = self.client(lambda request: httpx.Response(
                    503, content=body, headers={"x-request-id": correlation_id(503)},
                )).plan("example", PRIVATE)
                self.assertEqual(result.status, "http_error")
                self.assertEqual(result.diagnostic.http_status, 503)
                self.assertEqual(result.diagnostic.request_id, correlation_id(503))
                if oversized:
                    self.assertEqual(result.diagnostic.error_code, "error_body_too_large")
                self.assert_private_absent(result)

    def test_timeout_and_transport_exception_messages_are_discarded(self):
        for kind, expected in ((httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "transport_error")):
            with self.subTest(kind=kind):
                def handler(request):
                    raise kind(KEY + PRIVATE, request=request)

                result = self.client(handler).plan("example", PRIVATE)
                self.assertEqual(result.status, expected)
                self.assertIsNone(result.diagnostic.http_status)
                self.assertEqual(result.diagnostic.error_code, expected)
                self.assert_private_absent(result)

    def test_error_body_timeout_keeps_already_received_http_status(self):
        class SlowBody(httpx.AsyncByteStream):
            async def __aiter__(self):
                await asyncio.sleep(.04)
                yield b"{}"

        with patch("backend.evren.INFERENCE_TIMEOUT_SECONDS", .01):
            result = self.client(lambda request: httpx.Response(
                503, stream=SlowBody(), headers={"x-request-id": correlation_id(504)},
            )).plan("example", PRIVATE)
        self.assertEqual(result.status, "http_error")
        self.assertEqual(result.diagnostic.http_status, 503)
        self.assertEqual(result.diagnostic.request_id, correlation_id(504))
        self.assertEqual(result.diagnostic.error_code, "error_body_timeout")

    def test_invalid_json_schema_and_large_success_keep_correlation(self):
        cases = (
            (b'{"bad":', "invalid_json"),
            (b'{"usage":null}', "invalid_response"),
            (b"x" * (MAX_RESPONSE_BYTES + 1), "response_too_large"),
        )
        for body, code in cases:
            with self.subTest(code=code):
                result = self.client(lambda request: httpx.Response(
                    200, content=body, headers={"x-request-id": correlation_id(200)},
                )).plan("example", PRIVATE)
                self.assertEqual(result.status, "invalid_response")
                self.assertEqual(result.diagnostic.http_status, 200)
                self.assertEqual(result.diagnostic.request_id, correlation_id(200))
                self.assertEqual(result.diagnostic.error_code, code)

    def test_successful_plan_and_usage_remain_unchanged(self):
        plan = MockPlanner().plan(PRIVATE)
        result = self.client(lambda request: httpx.Response(200, headers={"x-request-id": correlation_id(201)}, json={
            "choices": [{"message": {"content": json.dumps(plan)}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
        })).plan("example", PRIVATE)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.plan.model_dump(), plan)
        self.assertEqual(result.usage.total_tokens, 30)
        self.assertEqual(result.diagnostic.http_status, 200)
        self.assertEqual(result.diagnostic.request_id, correlation_id(201))
        self.assertIsNone(result.diagnostic.error_message)

    def test_metadata_errors_expose_safe_diagnostics(self):
        methods = []

        def handler(request):
            methods.append(request.method)
            return httpx.Response(401, headers={"x-request-id": correlation_id(401)}, json={
                "error": {"code": "invalid_api_key", "message": KEY + PRIVATE},
            })

        metadata = self.client(handler).metadata()
        self.assertEqual(methods, ["GET"] * 4)
        for entry in metadata.values():
            self.assertEqual(entry["status"], "access_denied")
            self.assertEqual(entry["diagnostic"]["http_status"], 401)
            self.assertEqual(entry["diagnostic"]["request_id"], correlation_id(401))
        self.assert_private_absent(metadata)

    def test_error_exception_repr_and_diagnostic_are_safe_and_immutable(self):
        with self.assertRaises(EvrenError) as caught:
            self.client(lambda request: httpx.Response(400, json={"error": {
                "message": KEY + PRIVATE,
            }})).request("POST", "/chat/completions")
        self.assertEqual(str(caught.exception), "http_error")
        self.assert_private_absent(caught.exception)
        self.assert_private_absent(caught.exception.diagnostic.as_dict())
        with self.assertRaises(FrozenInstanceError):
            Diagnostic().request_id = "req-replaced"


if __name__ == "__main__":
    unittest.main()
