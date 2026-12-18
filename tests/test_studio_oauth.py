import json
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from backend.studio import oauth_setup
from backend.studio.oauth_setup import SCOPES, SetupError


def test_upsert_env_updates_and_appends_without_touching_other_lines():
    text = "# yorum\nDATABASE_URL=x\nYOUTUBE_LOCAL_REFRESH_TOKEN=eski\n"
    out = oauth_setup.upsert_env(text, {"YOUTUBE_LOCAL_REFRESH_TOKEN": "yeni", "YOUTUBE_LOCAL_CLIENT_ID": "id"})
    assert out == "# yorum\nDATABASE_URL=x\nYOUTUBE_LOCAL_REFRESH_TOKEN=yeni\nYOUTUBE_LOCAL_CLIENT_ID=id\n"


def test_auth_url_uses_pkce_offline_access_and_both_scopes():
    verifier, challenge = oauth_setup.pkce_pair()
    query = parse_qs(urlparse(oauth_setup.auth_url("cid", "http://127.0.0.1:9", challenge, "st")).query)
    assert query["code_challenge_method"] == ["S256"] and query["code_challenge"] == [challenge]
    assert query["access_type"] == ["offline"] and set(query["scope"][0].split()) == set(SCOPES)
    assert verifier != challenge and "=" not in challenge


def test_load_client_reads_installed_block(tmp_path):
    path = tmp_path / "client_secret.json"
    path.write_text(json.dumps({"installed": {"client_id": "cid", "client_secret": "sec"}}))
    assert oauth_setup.load_client(path) == ("cid", "sec")
    path.write_text("{}")
    with pytest.raises(SetupError):
        oauth_setup.load_client(path)


def token_client(payload, status=200):
    return httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(status, json=payload)))


def test_exchange_requires_refresh_token_and_upload_scope():
    full = {"access_token": "a", "refresh_token": "r", "scope": " ".join(SCOPES)}
    assert oauth_setup.exchange(token_client(full), "c", "s", "code", "v", "u")["refresh_token"] == "r"
    with pytest.raises(SetupError, match="refresh token"):
        oauth_setup.exchange(token_client({**full, "refresh_token": ""}), "c", "s", "code", "v", "u")
    with pytest.raises(SetupError, match="İzinlerin bir kısmı"):
        oauth_setup.exchange(token_client({**full, "scope": SCOPES[1]}), "c", "s", "code", "v", "u")
    with pytest.raises(SetupError, match="HTTP 400"):
        oauth_setup.exchange(token_client({}, 400), "c", "s", "code", "v", "u")


def test_channel_title_rejects_account_without_channel():
    assert oauth_setup.channel_title(token_client({"items": [{"snippet": {"title": "Kanal"}}]}), "a") == "Kanal"
    with pytest.raises(SetupError):
        oauth_setup.channel_title(token_client({"items": []}), "a")
