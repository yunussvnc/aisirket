"""Gemini görsel üretimi testleri: anahtar yokken/yedeğe düşüş ve istek şeması."""

from __future__ import annotations

import base64
import io
import json

import httpx
import pytest
from PIL import Image

from backend import image_gen


@pytest.fixture(autouse=True)
def _reset_quota_cooldown():
    image_gen.reset_cooldown()
    yield
    image_gen.reset_cooldown()


def _png(size: tuple[int, int] = (512, 640), color: str = "#b06a3c") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG")
    return buffer.getvalue()


def _response(payload: dict, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=payload)


def _gemini_payload(data: bytes) -> dict:
    return {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": "Here is your image."},
                        {
                            "inlineData": {
                                "mimeType": "image/png",
                                "data": base64.b64encode(data).decode("ascii"),
                            }
                        },
                    ]
                }
            }
        ]
    }


def test_load_config_requires_enabled_flag_and_key():
    disabled = image_gen.load_config({"GEMINI_API_KEY": "test-key", "GEMINI_ENABLED": "false"})
    assert disabled.enabled is False
    empty = image_gen.load_config({"GEMINI_API_KEY": "", "GEMINI_ENABLED": "true"})
    assert empty.enabled is False
    placeholder = image_gen.load_config(
        {"GEMINI_API_KEY": "buraya_api_anahtarin", "GEMINI_ENABLED": "true"}
    )
    assert placeholder.enabled is False
    ready = image_gen.load_config(
        {"GEMINI_API_KEY": "test-key", "GEMINI_ENABLED": "true", "GEMINI_IMAGE_MODEL": "gemini-3.1-flash-lite-image"}
    )
    assert ready.enabled is True
    assert ready.model == "gemini-3.1-flash-lite-image"
    assert "test-key" not in repr(ready)
    fallback = image_gen.load_config({"GEMINI_API_KEY": "test-key", "GEMINI_ENABLED": "true", "GEMINI_IMAGE_MODEL": "bad model!"})
    assert fallback.model == image_gen.DEFAULT_MODEL


def test_generate_image_without_key_never_calls_http():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _response(_gemini_payload(_png()))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    cfg = image_gen.ImageConfig(api_key="", model=image_gen.DEFAULT_MODEL, enabled=False)
    assert image_gen.generate_image("a warm cafe", aspect="portrait", config=cfg, client=client) is None
    assert calls == []


def test_generate_image_returns_normalized_portrait_jpeg_and_sends_schema():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _response(_gemini_payload(_png((512, 512))))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    cfg = image_gen.ImageConfig(api_key="test-key", model="gemini-3.1-flash-lite-image", enabled=True)
    result = image_gen.generate_image("a warm cafe", aspect="portrait", config=cfg, client=client)
    assert result is not None
    with Image.open(io.BytesIO(result)) as im:
        assert im.format == "JPEG"
        assert im.size == (1080, 1350)
    assert len(seen) == 1
    request = seen[0]
    assert request.url.path == "/v1beta/models/gemini-3.1-flash-lite-image:generateContent"
    assert request.headers["x-goog-api-key"] == "test-key"
    assert "key=" not in str(request.url)
    body = json.loads(request.content)
    assert body["generationConfig"]["responseModalities"] == ["IMAGE"]
    assert body["generationConfig"]["imageConfig"]["aspectRatio"] == "4:5"
    assert body["contents"][0]["parts"][0]["text"] == "a warm cafe"


def test_generate_image_story_aspect_is_1080x1920():
    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["generationConfig"]["imageConfig"]["aspectRatio"] == "9:16"
        return _response(_gemini_payload(_png((512, 900))))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    cfg = image_gen.ImageConfig(api_key="k", model="m", enabled=True)
    result = image_gen.generate_image("story scene", aspect="story", config=cfg, client=client)
    assert result is not None
    with Image.open(io.BytesIO(result)) as im:
        assert im.size == (1080, 1920)


def test_generate_image_returns_none_on_provider_failures():
    cfg = image_gen.ImageConfig(api_key="k", model="m", enabled=True)
    for response in (
        _response({"error": "quota"}, status=429),
        _response({"error": "denied"}, status=403),
        httpx.Response(200, text="not json"),
        _response({"candidates": []}),
        _response({"candidates": [{"content": {"parts": [{"inlineData": {"data": "!!!"}}]}}]}),
    ):
        client = httpx.Client(transport=httpx.MockTransport(lambda request, r=response: r))
        assert image_gen.generate_image("scene", config=cfg, client=client) is None

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    client = httpx.Client(transport=httpx.MockTransport(broken))
    assert image_gen.generate_image("scene", config=cfg, client=client) is None


def test_empty_prompt_is_rejected_without_http():
    calls: list[httpx.Request] = []
    client = httpx.Client(transport=httpx.MockTransport(lambda r: calls.append(r) or _response({})))
    cfg = image_gen.ImageConfig(api_key="k", model="m", enabled=True)
    assert image_gen.generate_image("   ", config=cfg, client=client) is None
    assert calls == []


def test_quota_429_starts_cooldown_and_skips_further_calls():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _response({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}, status=429)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    cfg = image_gen.ImageConfig(api_key="k", model="m", enabled=True)
    assert image_gen.generate_image("scene", config=cfg, client=client) is None
    assert len(calls) == 1
    assert image_gen.generate_image("scene", config=cfg, client=client) is None
    assert len(calls) == 1
    image_gen.reset_cooldown()
    assert image_gen.generate_image("scene", config=cfg, client=client) is None
    assert len(calls) == 2
