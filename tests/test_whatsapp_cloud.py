import hashlib
import hmac
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from backend.whatsapp_cloud import CloudError, Incoming, Settings, challenge, parse_webhook, send_reply

NOW = datetime(2026, 12, 2, 12, tzinfo=UTC)
CONFIG = Settings(True, False, '123456789', 'test-token-secret', 'test-app-secret-1234', 'test-verify-token-1234', 'v26.0')


def signed(payload):
    body = json.dumps(payload).encode()
    return body, 'sha256=' + hmac.new(CONFIG.app_secret.encode(), body, hashlib.sha256).hexdigest()


def test_default_closed_and_no_network_send_without_explicit_switch():
    assert not Settings().ready
    with pytest.raises(CloudError, match='not_configured'):
        challenge(Settings(), 'subscribe', 'x', '123')
    calls = []
    with httpx.Client(transport=httpx.MockTransport(lambda req: calls.append(req))) as client:
        with pytest.raises(CloudError, match='sending_disabled'):
            send_reply(CONFIG, Incoming('m1', '905551112233', 'Merhaba', NOW), 'Yanıt', client, NOW)
    assert calls == []


def test_challenge_and_signature_fail_closed():
    assert challenge(CONFIG, 'subscribe', CONFIG.verify_token, '1234') == '1234'
    with pytest.raises(CloudError, match='verification_failed'):
        challenge(CONFIG, 'subscribe', 'wrong', '1234')
    with pytest.raises(CloudError, match='invalid_signature'):
        parse_webhook(CONFIG, b'{}', 'sha256=wrong')


def test_verified_text_is_scoped_and_delivery_status_events_are_ignored():
    message = {'id':'wamid.example','from':'905551112233','type':'text','text':{'body':' Randevu istiyorum '},'timestamp':str(int(NOW.timestamp()))}
    payload = {'object':'whatsapp_business_account','entry':[{'changes':[{'field':'messages','value':{'metadata':{'phone_number_id':CONFIG.phone_id},'messages':[message,message]}}, {'field':'messages','value':{'metadata':{'phone_number_id':'other'},'messages':[message]}}]}]}
    assert parse_webhook(CONFIG, *signed(payload)) == (Incoming('wamid.example','905551112233','Randevu istiyorum',NOW),)
    assert parse_webhook(CONFIG, *signed({'object':'whatsapp_business_account','entry':[]})) == ()


def test_reply_window_and_safe_transport_contract():
    incoming = Incoming('m1', '905551112233', 'Randevu', NOW)
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200,json={'messages':[{'id':'wamid.reply'}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(CloudError, match='reply_window_closed'):
            send_reply(replace(CONFIG,send_enabled=True), incoming,'Yanıt',client,NOW+timedelta(hours=24))
        assert not calls
        assert send_reply(replace(CONFIG,send_enabled=True),incoming,'Yanıt',client,NOW) == 'wamid.reply'
    assert len(calls) == 1 and calls[0].url.host == 'graph.facebook.com'
    assert json.loads(calls[0].content)['text']['preview_url'] is False
