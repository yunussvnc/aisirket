import base64
import json

import httpx
import pytest

from backend.studio import gemini_tts
from backend.studio.gemini_tts import GeminiTTSError, Line, split_speakers, synthesize


def simple_sentences(text: str) -> list[str]:
    return [part.strip() + "." for part in text.split(".") if part.strip()]


def audio_response(pcm: bytes = b"\x01\x00" * 10) -> httpx.Response:
    data = base64.b64encode(pcm).decode()
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"inlineData": {"data": data}}]}}]})


def test_split_speakers_assigns_labels_and_defaults_to_narrator() -> None:
    script = "It starts here. Then more.\nKid: Wow. So cool.\nNobody: stays narrator.\n"
    lines = split_speakers(script, simple_sentences)
    assert [line.speaker for line in lines] == ["Narrator", "Narrator", "Kid", "Kid", "Narrator"]
    assert lines[2].text == "Wow."
    assert lines[4].text == "Nobody: stays narrator."  # bilinmeyen etiket metinde kalır


def test_synthesize_sends_voice_and_style() -> None:
    seen: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        assert request.headers["x-goog-api-key"] == "k"
        return audio_response()

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        pcm = synthesize(client, Line("Kid", "Hello."), "k")
    assert pcm == b"\x01\x00" * 10
    body = seen[0]
    assert "Hello." in json.dumps(body["contents"])
    assert "Puck" in json.dumps(body["generationConfig"])


def test_synthesize_retries_on_quota_then_succeeds() -> None:
    calls = iter([httpx.Response(429), httpx.Response(503), audio_response()])
    waits: list[float] = []
    with httpx.Client(transport=httpx.MockTransport(lambda request: next(calls))) as client:
        assert synthesize(client, Line("Narrator", "Hi."), "k", sleep=waits.append)
    assert len(waits) == 2


def test_synthesize_raises_on_client_error_and_missing_audio() -> None:
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(400, text="bad"))) as client:
        with pytest.raises(GeminiTTSError, match="400"):
            synthesize(client, Line("Narrator", "Hi."), "k")
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))) as client:
        with pytest.raises(GeminiTTSError, match="ses döndürmedi"):
            synthesize(client, Line("Narrator", "Hi."), "k")


def test_synthesize_gives_up_after_max_tries() -> None:
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(429))) as client:
        with pytest.raises(GeminiTTSError, match="denemede"):
            synthesize(client, Line("Narrator", "Hi."), "k", sleep=lambda s: None)


def test_settings_requires_key_and_reads_model() -> None:
    with pytest.raises(GeminiTTSError):
        gemini_tts.settings({})
    assert gemini_tts.settings({"GEMINI_API_KEY": "x"}) == ("x", gemini_tts.DEFAULT_MODEL)
    assert gemini_tts.settings({"GEMINI_API_KEY": "x", "STUDIO_GEMINI_TTS_MODEL": "m"}) == ("x", "m")


def test_trim_silence_keeps_speech_and_small_pad() -> None:
    import array

    pad = int(gemini_tts.KEEP_SECONDS * gemini_tts.SAMPLE_RATE)
    samples = array.array("h", [0] * 5000 + [3000] * 100 + [0] * 7000)
    trimmed = array.array("h")
    trimmed.frombytes(gemini_tts.trim_silence(samples.tobytes()))
    assert len(trimmed) == 100 + 2 * pad - 1 or len(trimmed) == 100 + 2 * pad
    assert gemini_tts.trim_silence(b"\x00\x00" * 10) == b"\x00\x00" * 10
