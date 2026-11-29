"""Bağımsız inceleme regresyonları. Yalnız MockTransport; gerçek sağlayıcı çağrısı yok."""

import json
import unittest

import httpx

from backend.evren import EvrenClient, safe_error_code, thinking_setting


KEY = "sk-sentinel-private-credential/with+symbols"
PRIVATE = "sentinel private customer and prompt data"
REQUEST_ID = "4d335bb6-f05f-4036-933b-949dbecd484e"

# Canlı gateway'in anahtarsız GET'lerde döndürdüğü gövdeler (28 Kasım 2026).
LIVE_404 = {"error": {"message": "Not Found", "param": None, "type": "invalid_request_error",
                      "code": "http_404", "request_id": REQUEST_ID}}
LIVE_401 = {"error": {"message": "API anahtarı eksik", "type": "authentication_error", "param": None,
                      "code": "unauthorized", "request_id": REQUEST_ID}}


class ReviewTests(unittest.TestCase):
    def run_plan(self, status, body, headers=None, client_kwargs=None):
        captured = []

        def handler(request):
            captured.append(json.loads(request.content))
            return httpx.Response(status, json=body, headers={"X-Request-ID": REQUEST_ID, **(headers or {})})

        client = EvrenClient(KEY, httpx.MockTransport(handler), trust_env=False, **(client_kwargs or {}))
        return client.plan("deepseek-v4.1-flash", PRIVATE), captured

    def test_live_gateway_codes_are_kept(self):
        for status, body, code, outcome in ((404, LIVE_404, "http_404", "http_error"),
                                            (401, LIVE_401, "unauthorized", "access_denied")):
            with self.subTest(code=code):
                result, _ = self.run_plan(status, body)
                self.assertEqual(result.status, outcome)
                self.assertEqual(result.diagnostic.error_code, code)
                self.assertEqual(result.diagnostic.request_id, REQUEST_ID)
                self.assertIn(f"Kod: {code}.", result.diagnostic.error_message)
                self.assertNotIn("API anahtarı eksik", repr(result))

    def test_specific_code_wins_over_generic_type(self):
        result, _ = self.run_plan(503, {"error": {"type": "server_error", "code": "model_overloaded"}})
        self.assertEqual(result.diagnostic.error_code, "model_overloaded")

    def test_unsafe_codes_are_rejected(self):
        for value in (KEY, "sk_live_abc123", "Bearer token", "a" * 80, "unsupported " + PRIVATE,
                      "http_999", "sentinel", "private_credential", None, 5):
            with self.subTest(value=value):
                self.assertIsNone(safe_error_code(value, KEY, (PRIVATE,)))
        self.assertEqual(safe_error_code("rate_limit_exceeded", KEY), "rate_limit_exceeded")
        self.assertEqual(safe_error_code("http_502", KEY), "http_502")

    def test_gateway_headers_are_summarised_safely(self):
        headers = {"Retry-After": "7", "X-Evren-Routed-Model": "deepseek-v4.1-flash",
                   "X-Evren-Routing-Reason": "fair_share", "X-Evren-Credits-Remaining": "0",
                   "X-Evren-Credits-Held": "0.00"}
        result, _ = self.run_plan(503, {"error": {"code": "http_503"}}, headers)
        message = result.diagnostic.error_message
        for part in ("Retry-After 7 sn", "model deepseek-v4.1-flash", "yönlendirme fair_share",
                     "kalan CR 0", "bekleyen CR 0.00"):
            self.assertIn(part, message)
        self.assertLessEqual(len(message), 256)

    def test_malformed_or_private_headers_are_dropped(self):
        headers = {"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT", "X-Evren-Routed-Model": KEY,
                   "X-Evren-Routing-Reason": PRIVATE, "X-Evren-Credits-Remaining": "1e9; " + KEY}
        result, _ = self.run_plan(502, {}, headers)
        self.assertNotIn("Gateway:", result.diagnostic.error_message)
        self.assertNotIn(KEY, repr(result))
        self.assertNotIn(PRIVATE, repr(result))

    def test_thinking_switch_is_opt_in(self):
        _, default = self.run_plan(500, {})
        self.assertNotIn("thinking", default[0])
        _, disabled = self.run_plan(500, {}, client_kwargs={"thinking": False})
        self.assertIs(disabled[0]["thinking"], False)
        self.assertEqual(disabled[0]["max_tokens"], 800)
        self.assertEqual(disabled[0]["response_format"], {"type": "json_object"})

    def test_shape_only_private_codes_and_headers_are_not_retained(self):
        self.assertIsNone(safe_error_code("patient_john", KEY))
        result, _ = self.run_plan(503, {"error": {"code": "patient_john"}}, {
            "X-Evren-Routed-Model": "patient-john", "X-Evren-Routing-Reason": "patient_john",
            "Retry-After": "9" * 5000,
        })
        self.assertNotIn("patient", repr(result))
        self.assertNotIn("Gateway:", result.diagnostic.error_message)

    def test_thinking_setting_parsing(self):
        self.assertIs(thinking_setting({"EVREN_THINKING": "false"}), False)
        self.assertIs(thinking_setting({"EVREN_THINKING": " TRUE "}), True)
        for value in ({}, {"EVREN_THINKING": ""}, {"EVREN_THINKING": "off"}):
            self.assertIsNone(thinking_setting(value))


if __name__ == "__main__":
    unittest.main()
