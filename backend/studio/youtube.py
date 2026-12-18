"""YouTube Data API v3 yükleyicisi (resumable upload).

Yükleme için API anahtarı yetmez: her kanal için OAuth istemcisi ve o kanalla verilmiş
refresh token gerekir. Gizli değerler yalnız ortam değişkenlerinden okunur:
  YOUTUBE_<SLUG>_CLIENT_ID, YOUTUBE_<SLUG>_CLIENT_SECRET, YOUTUBE_<SLUG>_REFRESH_TOKEN
Yükleme ayrıca YOUTUBE_UPLOAD_ENABLED=1 olmadan hiç denenmez. Videolar her zaman 'private' gider.
"""
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import httpx

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
CHUNK = 8 * 1024 * 1024
LANGUAGE = {"en": "en", "tr": "tr"}


class UploadError(RuntimeError):
    pass


@dataclass(frozen=True)
class Credentials:
    client_id: str
    client_secret: str
    refresh_token: str


def credentials(slug: str, env: Mapping[str, str] = os.environ) -> Credentials | None:
    prefix = f"YOUTUBE_{slug.upper()}_"
    values = [env.get(prefix + key, "").strip() for key in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN")]
    return Credentials(*values) if all(values) else None


def upload_enabled(env: Mapping[str, str] = os.environ) -> bool:
    return env.get("YOUTUBE_UPLOAD_ENABLED") == "1"


def auto_upload_enabled(env: Mapping[str, str] = os.environ) -> bool:
    """Patron izniyle: render biten video inceleme beklemeden (yine private) yüklenir."""
    return upload_enabled(env) and env.get("YOUTUBE_AUTO_UPLOAD") == "1"


def access_token(client: httpx.Client, creds: Credentials) -> str:
    response = client.post(TOKEN_URL, data={
        "client_id": creds.client_id, "client_secret": creds.client_secret,
        "refresh_token": creds.refresh_token, "grant_type": "refresh_token",
    })
    if response.status_code != 200:
        raise UploadError(f"OAuth token alınamadı (HTTP {response.status_code})")
    token = response.json().get("access_token")
    if not isinstance(token, str) or not token:
        raise UploadError("OAuth yanıtında access_token yok")
    return token


def upload(client: httpx.Client, creds: Credentials, video: Path, title: str, description: str,
           language: str) -> str:
    """Videoyu private olarak yükler ve YouTube video kimliğini döndürür."""
    size = video.stat().st_size
    headers = {"Authorization": f"Bearer {access_token(client, creds)}"}
    body = {
        "snippet": {"title": title[:100], "description": description[:5000],
                    "defaultLanguage": LANGUAGE[language], "defaultAudioLanguage": LANGUAGE[language],
                    "categoryId": "1"},
        # "Çocuklara yönelik" beyanı bilerek gönderilmez: patron yayınlamadan önce Studio'da seçer.
        "status": {"privacyStatus": "private"},
    }
    start = client.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                        json=body, headers={**headers, "X-Upload-Content-Type": "video/mp4",
                                            "X-Upload-Content-Length": str(size)})
    location = start.headers.get("Location")
    if start.status_code != 200 or not location:
        raise UploadError(f"Yükleme oturumu açılamadı (HTTP {start.status_code})")
    sent = 0
    with video.open("rb") as handle:
        while True:
            data = handle.read(CHUNK)
            end = sent + len(data) - 1
            response = client.put(location, content=data, headers={
                **headers, "Content-Type": "video/mp4", "Content-Range": f"bytes {sent}-{end}/{size}",
            })
            sent += len(data)
            if response.status_code in (200, 201):
                video_id = response.json().get("id")
                if not isinstance(video_id, str):
                    raise UploadError("YouTube yanıtında video kimliği yok")
                return video_id
            if response.status_code != 308 or sent >= size:
                raise UploadError(f"Video parçası gönderilemedi (HTTP {response.status_code})")
