"""Sunucu taraflı Gemini görsel üretimi (sosyal içerik arka planları).

Anahtar yalnız ayrılmış yapılandırma dosyasından (kapsülde `/app/.env`, yerelde
proje `.env`) `read_ai_config()` ile okunur; süreç ortamından, compose
değişkenlerinden veya istemciden asla okunmaz. Anahtar yoksa, sağlayıcı kapalıysa
veya istek başarısız olursa `None` döner; çağıran taraf Pillow yedeğine düşer.

İstenen metin, anahtar ve sağlayıcı yanıt gövdesi loglanmaz. Dönen görsel
JPEG'ye çevrilip hedef boyuta kırpılır (4:5 gönderi, 9:16 hikâye).
"""

from __future__ import annotations

import base64
import binascii
import io
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError

from backend.llm_gateway import MODEL_PATTERN, PLACEHOLDER_KEYS, read_ai_config

HOST = "https://generativelanguage.googleapis.com"
DEFAULT_MODEL = "gemini-3.1-flash-lite-image"
DEFAULT_TIMEOUT = 45.0
# Kota (429) yanıtından sonra sağlayıcıyı gereksiz yormamak için bekleme süresi.
QUOTA_COOLDOWN_SECONDS = 6 * 3600
_quota_until = 0.0
# aspect anahtarı -> (Gemini aspectRatio, hedef piksel boyutu)
ASPECTS: dict[str, tuple[str, tuple[int, int]]] = {
    "portrait": ("4:5", (1080, 1350)),
    "story": ("9:16", (1080, 1920)),
    "square": ("1:1", (1080, 1080)),
}


@dataclass(frozen=True)
class ImageConfig:
    api_key: str = field(repr=False)
    model: str
    enabled: bool


def load_config(values: dict[str, str] | None = None) -> ImageConfig:
    """`.env` içinden Gemini görsel ayarlarını okur; geçersiz model adı varsayılana döner."""
    raw = read_ai_config(Path(".env")) if values is None else values
    key = raw.get("GEMINI_API_KEY", "").strip()
    model = raw.get("GEMINI_IMAGE_MODEL", "").strip() or DEFAULT_MODEL
    if not MODEL_PATTERN.fullmatch(model):
        model = DEFAULT_MODEL
    enabled = raw.get("GEMINI_ENABLED") == "true" and key not in PLACEHOLDER_KEYS
    return ImageConfig(api_key=key, model=model, enabled=enabled)


def reset_cooldown() -> None:
    """Testler ve elle sıfırlama için kota beklemesini kaldırır."""
    global _quota_until
    _quota_until = 0.0


def _quota_cooling() -> bool:
    return time.monotonic() < _quota_until


def _extract_image(payload: Any) -> bytes | None:
    """Gemini yanıtından ilk inline görseli çıkarır; beklenmeyen şemada None."""
    if not isinstance(payload, dict):
        return None
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        return None
    for candidate in candidates[:4]:
        content = candidate.get("content") if isinstance(candidate, dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list):
            continue
        for part in parts:
            inline = part.get("inlineData") if isinstance(part, dict) else None
            if not isinstance(inline, dict):
                continue
            data = inline.get("data")
            if isinstance(data, str) and data:
                try:
                    return base64.b64decode(data, validate=True)
                except (binascii.Error, ValueError):
                    continue
    return None


def normalize_image(data: bytes, size: tuple[int, int]) -> bytes | None:
    """Sağlayıcı çıktısını RGB JPEG'ye çevirip hedef boyuta kaplayarak kırpar."""
    try:
        with Image.open(io.BytesIO(data)) as source:
            if source.width < 256 or source.height < 256 or source.width * source.height > 40_000_000:
                return None
            image = ImageOps.exif_transpose(source).convert("RGB")
            fitted = ImageOps.fit(image, size, method=Image.Resampling.LANCZOS)
            out = io.BytesIO()
            fitted.save(out, format="JPEG", quality=90, optimize=True)
            return out.getvalue()
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def build_request(prompt: str, aspect: str) -> dict[str, Any]:
    ratio = ASPECTS.get(aspect, ASPECTS["portrait"])[0]
    return {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": ratio},
        },
    }


def generate_image(
    prompt: str,
    *,
    aspect: str = "portrait",
    timeout: float = DEFAULT_TIMEOUT,
    config: ImageConfig | None = None,
    client: httpx.Client | None = None,
) -> bytes | None:
    """Gemini ile arka plan görseli üretir; başarısızlıkta None (çağıran yedeğe düşer)."""
    if not prompt.strip():
        return None
    cfg = config or load_config()
    if not cfg.enabled or _quota_cooling():
        return None
    url = f"{HOST}/v1beta/models/{cfg.model}:generateContent"
    headers = {"x-goog-api-key": cfg.api_key, "content-type": "application/json"}
    owned = client is None
    http = client or httpx.Client(timeout=timeout, trust_env=False, follow_redirects=False)
    try:
        response = http.post(url, headers=headers, json=build_request(prompt, aspect), timeout=timeout)
        if response.status_code == 429:
            global _quota_until
            _quota_until = time.monotonic() + QUOTA_COOLDOWN_SECONDS
            return None
        if response.status_code != 200:
            return None
        raw = _extract_image(response.json())
    except (httpx.HTTPError, ValueError, TypeError):
        return None
    finally:
        if owned:
            http.close()
    if raw is None:
        return None
    size = ASPECTS.get(aspect, ASPECTS["portrait"])[1]
    return normalize_image(raw, size)
