"""Offline guards: no database, credentials, or provider connection required."""
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("evren_atlas_smoke", Path(__file__).parents[1] / "scripts/evren-atlas-smoke.py")
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class SmokeSafetyTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 28, 20, 40, tzinfo=UTC)
        self.model = {"id": smoke.MODEL, "task": "chat", "capabilities": {"response_format": True},
                      "pricing": {"currency": "CR", "prompt_token_price": 0,
                                  "completion_token_price": "0.0", "free_until": "2026-12-01"}}
        self.quota = {"held_cr": "0", "remaining_cr": "0", "concurrent_requests": 0,
                      "daily_remaining_tokens": 15000000, "cap": 2500000, "used_tokens": 0,
                      "concurrency_limit": 8, "model_concurrency_limit": None,
                      "model": smoke.MODEL, "model_concurrent_requests": 0}
        self.terms = {"accepted": True, "current_version": 1}

    def test_live_zero_price_grant_expires_in_fifteen_minutes(self):
        expires = smoke.validate_live_metadata(self.model, self.quota, self.terms, self.now)
        self.assertEqual(expires, self.now + timedelta(minutes=15))

    def test_incomplete_nonzero_expired_or_unaccepted_metadata_blocks(self):
        variations = []
        for field, value in (("prompt_token_price", .01), ("completion_token_price", None),
                             ("prompt_token_price", "NaN"), ("free_until", "2026-11-28"),
                             ("currency", "USD")):
            model = deepcopy(self.model)
            model["pricing"][field] = value
            variations.append((model, self.quota, self.terms))
        variations.append((self.model, self.quota, {"accepted": False}))
        variations.append((self.model, self.quota, {"accepted": True, "current_version": None}))
        for model, quota, terms in variations:
            with self.subTest(model=model, terms=terms), self.assertRaises(smoke.SafetyError):
                smoke.validate_live_metadata(model, quota, terms, self.now)

    def test_quota_holds_concurrency_and_missing_caps_block(self):
        for field, value in (("held_cr", "1"), ("concurrent_requests", 1),
                             ("daily_remaining_tokens", 7999), ("used_tokens", 2492001),
                             ("cap", None), ("concurrency_limit", 0),
                             ("model_concurrency_limit", 0), ("model", "auto"),
                             ("model_concurrent_requests", 1)):
            quota = {**self.quota, field: value}
            with self.subTest(field=field), self.assertRaises(smoke.SafetyError):
                smoke.validate_live_metadata(self.model, quota, self.terms, self.now)

    def payload(self):
        return {"model": smoke.MODEL, "max_tokens": 800, "stream": False,
                "messages": [{"role": "system", "content": "schema"},
                             {"role": "user", "content": smoke.PROMPT}]}

    def test_no_grant_no_post_and_timeout_does_not_allow_second_post(self):
        guard = smoke.PostGuard()
        with self.assertRaises(smoke.SafetyError):
            guard.check("/chat/completions", self.payload(), self.now)
        guard.expires = self.now + timedelta(minutes=15)
        guard.check("/chat/completions", self.payload(), self.now)
        self.assertEqual(guard.attempts, 1)
        # The transport can time out after this permit. It stays consumed.
        with self.assertRaises(smoke.SafetyError):
            guard.check("/chat/completions", self.payload(), self.now)

    def test_wrong_endpoint_model_prompt_tools_and_expiry_block(self):
        for change in ({"model": "auto"}, {"tools": []}, {"max_tokens": 801}, {"stream": True}):
            guard = smoke.PostGuard()
            guard.expires = self.now + timedelta(minutes=15)
            with self.subTest(change=change), self.assertRaises(smoke.SafetyError):
                guard.check("/chat/completions", {**self.payload(), **change}, self.now)
            self.assertEqual(guard.attempts, 0)
        guard = smoke.PostGuard()
        guard.expires = self.now
        with self.assertRaises(smoke.SafetyError):
            guard.check("/chat/completions", self.payload(), self.now)

    def test_execute_requires_both_explicit_approval_and_daemon_check(self):
        self.assertFalse(smoke.parse_args([]).execute_once)
        for argv in (["--execute-once"], ["--execute-once", "--approval", smoke.APPROVAL]):
            with self.subTest(argv=argv), self.assertRaises(smoke.SafetyError):
                smoke.parse_args(argv)
        args = smoke.parse_args(["--execute-once", "--approval", smoke.APPROVAL, "--daemon-stopped-checked"])
        self.assertTrue(args.execute_once)

    def test_existing_goal_consumes_grant_even_without_provider_usage(self):
        smoke.require_unused_smoke(None)
        # Any durable exact-prompt goal blocks a later process, irrespective
        # of task status or whether a transport request was reached.
        for existing_goal_id in (1, 300):
            with self.subTest(goal_id=existing_goal_id), self.assertRaises(smoke.SafetyError):
                smoke.require_unused_smoke(existing_goal_id)

    def test_wrong_claim_raises_before_returning_work_to_provider_path(self):
        self.assertEqual(smoke.require_expected_claim((10, 1), 10), (10, 1))
        for claimed in (None, (11, 1)):
            with self.subTest(claimed=claimed), self.assertRaises(smoke.SafetyError):
                smoke.require_expected_claim(claimed, 10)


if __name__ == "__main__":
    unittest.main()
