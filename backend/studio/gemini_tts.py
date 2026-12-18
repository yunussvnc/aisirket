"""Gemini TTS ile çok sesli seslendirme.

Senaryoda satır başındaki `Konuşmacı:` etiketi o satırın sesini seçer (`Kid: Wow.`).
Etiketsiz satırlar anlatıcıya gider. Her cümle ayrı sentezlenir; böylece cümle
sınırları kesin kalır ve motorun timing.json beklentisi değişmez.
"""
import array
import base64
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-3.1-flash-tts-preview"
SAMPLE_RATE = 24000  # Gemini TTS çıktısı: 24 kHz, 16 bit, mono PCM
NARRATOR = "Narrator"
MAX_TRIES = 5
SILENCE_LEVEL = 500  # 16 bit örnek genliği; altı sessiz sayılır
KEEP_SECONDS = 0.06
TIMEOUT = 120.0


@dataclass(frozen=True)
class Role:
    voice: str
    style: str


# Orijinal oyuncu kadrosu: hazır Gemini sesleri, ünlü bir kişiyi taklit etmez.
CAST: dict[str, Role] = {
    NARRATOR: Role("Charon", "Read in a deep, warm, close-mic documentary narrator voice "
                             "at a natural, engaging pace"),
    "Kid": Role("Puck", "Say in a bright, cheeky, fast cartoon-sidekick voice"),
    "Skeptic": Role("Fenrir", "Say in a doubtful, slightly worried, dry voice"),
}

_LABEL = re.compile(r"^\s*([A-Z][A-Za-z]{1,20})\s*:\s+(.*)$")


class GeminiTTSError(RuntimeError):
    pass


@dataclass(frozen=True)
class Line:
    speaker: str
    text: str


def split_speakers(script: str, sentences: Callable[[str], list[str]]) -> list[Line]:
    """Senaryoyu (konuşmacı, cümle) listesine çevirir; cümle bölücü motorunkiyle aynıdır."""
    lines: list[Line] = []
    for paragraph in script.replace("\r", "").split("\n"):
        match = _LABEL.match(paragraph)
        speaker, body = (match.group(1), match.group(2)) if match and match.group(1) in CAST else (NARRATOR, paragraph)
        lines += [Line(speaker, sentence) for sentence in sentences(body)]
    return lines


def _request_body(line: Line) -> dict[str, object]:
    role = CAST[line.speaker]
    return {
        "contents": [{"parts": [{"text": f"{role.style}: {line.text}"}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": role.voice}}},
        },
    }


def synthesize(client: httpx.Client, line: Line, api_key: str, model: str = DEFAULT_MODEL,
               sleep: Callable[[float], None] = time.sleep) -> bytes:
    """Tek cümleyi PCM olarak döndürür; kota (429) ve sunucu hatalarında bekleyip yeniden dener."""
    url = API.format(model=model)
    for attempt in range(MAX_TRIES):
        response = client.post(url, json=_request_body(line), headers={"x-goog-api-key": api_key})
        if response.status_code == 429 or response.status_code >= 500:
            sleep(min(60.0, 4.0 * 2 ** attempt))
            continue
        if response.status_code != 200:
            raise GeminiTTSError(f"Gemini TTS {response.status_code}: {response.text[:200]}")
        try:
            data = response.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
        except (KeyError, IndexError, ValueError) as error:
            raise GeminiTTSError(f"Gemini TTS ses döndürmedi: {line.text[:60]}") from error
        pcm = base64.b64decode(data)
        if not pcm:
            raise GeminiTTSError(f"Gemini TTS boş ses döndürdü: {line.text[:60]}")
        return pcm
    raise GeminiTTSError(f"Gemini TTS {MAX_TRIES} denemede yanıt vermedi (kota?)")


def trim_silence(pcm: bytes, threshold: int = SILENCE_LEVEL, keep: float = KEEP_SECONDS) -> bytes:
    """Klibin başındaki ve sonundaki sessizliği kırpar; cümle arası boşluğu tts_cli kendisi ekler."""
    samples = array.array("h")
    samples.frombytes(pcm[: len(pcm) // 2 * 2])
    loud = [index for index, value in enumerate(samples) if abs(value) > threshold]
    if not loud:
        return pcm
    pad = int(keep * SAMPLE_RATE)
    return samples[max(0, loud[0] - pad): loud[-1] + pad].tobytes()


def settings(env: dict[str, str] | None = None) -> tuple[str, str]:
    env = dict(os.environ) if env is None else env
    key = env.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise GeminiTTSError("GEMINI_API_KEY tanımlı değil")
    return key, env.get("STUDIO_GEMINI_TTS_MODEL", "").strip() or DEFAULT_MODEL


def client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT)
