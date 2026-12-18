"""Bir YouTube kanalını stüdyoya bağlar (tek seferlik OAuth izni).

Kullanım:
  python -m backend.studio.oauth_setup <foreign|local> <client_secret.json> [--env .env]

Tarayıcı açılır; patron ilgili kanalın Google hesabıyla girip izin verir. Masaüstü OAuth
akışı (127.0.0.1 loopback + PKCE S256 + state) kullanılır. Alınan refresh token ekrana
yazılmaz; yalnız .env dosyasına YOUTUBE_<SLUG>_* olarak kaydedilir. Doğrulama için
bağlanan kanalın adı gösterilir.
"""
import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import httpx

from backend.studio import CHANNELS
from backend.studio.youtube import TOKEN_URL

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels"
SCOPES = (
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",  # kanal doğrulama ve video istatistikleri
    "https://www.googleapis.com/auth/yt-analytics.readonly",  # izlenme süresi, kalma oranı, trafik
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",  # gelir raporları
)
TIMEOUT = 300


class SetupError(RuntimeError):
    pass


def load_client(path: Path) -> tuple[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    block = data.get("installed") or data.get("web")
    if not block or not block.get("client_id") or not block.get("client_secret"):
        raise SetupError("client_secret.json içinde 'installed' istemci bilgisi yok")
    return block["client_id"], block["client_secret"]


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def auth_url(client_id: str, redirect_uri: str, challenge: str, state: str) -> str:
    return AUTH_URL + "?" + urlencode({
        "client_id": client_id, "redirect_uri": redirect_uri, "response_type": "code",
        "scope": " ".join(SCOPES), "access_type": "offline", "prompt": "consent select_account",
        "code_challenge": challenge, "code_challenge_method": "S256", "state": state,
    })


def upsert_env(text: str, values: dict[str, str]) -> str:
    """Var olan anahtarları günceller, olmayanları sona ekler; diğer satırlara dokunmaz."""
    lines = text.splitlines()
    remaining = dict(values)
    for index, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if key in remaining:
            lines[index] = f"{key}={remaining.pop(key)}"
    lines.extend(f"{key}={value}" for key, value in remaining.items())
    return "\n".join(lines) + "\n"


def wait_for_code(server: HTTPServer, state: str) -> str:
    result: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 - http.server arayüzü
            query = parse_qs(urlparse(self.path).query)
            ok = query.get("state", [""])[0] == state and "code" in query
            if ok:
                result["code"] = query["code"][0]
            else:
                result["error"] = query.get("error", ["geçersiz yanıt"])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            message = "Kanal bağlandı, bu sekmeyi kapatabilirsin." if ok else "Bağlantı başarısız."
            self.wfile.write(f"<p>{message}</p>".encode())

        def log_message(self, *args: object) -> None:
            return

    server.RequestHandlerClass = Handler
    server.timeout = TIMEOUT
    while not result:
        server.handle_request()
        if not result:
            raise SetupError("İzin süresi doldu")
    if "error" in result:
        raise SetupError(f"Google izni reddedildi: {result['error']}")
    return result["code"]


def exchange(client: httpx.Client, client_id: str, client_secret: str, code: str,
             verifier: str, redirect_uri: str) -> dict[str, str]:
    response = client.post(TOKEN_URL, data={
        "client_id": client_id, "client_secret": client_secret, "code": code,
        "code_verifier": verifier, "grant_type": "authorization_code", "redirect_uri": redirect_uri,
    })
    if response.status_code != 200:
        raise SetupError(f"Token alınamadı (HTTP {response.status_code})")
    tokens = response.json()
    granted = set(tokens.get("scope", "").split())
    if not tokens.get("refresh_token"):
        raise SetupError("Google refresh token vermedi; izinleri kaldırıp tekrar dene")
    if not set(SCOPES) <= granted:
        raise SetupError("İzinlerin bir kısmı verilmedi; izin ekranında tüm kutuları işaretle")
    return tokens


def channel_title(client: httpx.Client, access_token: str) -> str:
    response = client.get(CHANNELS_URL, params={"part": "snippet", "mine": "true"},
                          headers={"Authorization": f"Bearer {access_token}"})
    items = response.json().get("items", []) if response.status_code == 200 else []
    if not items:
        raise SetupError("Bu Google hesabında YouTube kanalı bulunamadı")
    return str(items[0]["snippet"]["title"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", choices=sorted(CHANNELS))
    parser.add_argument("client_secret", type=Path)
    parser.add_argument("--env", type=Path, default=Path(".env"))
    args = parser.parse_args(argv)
    client_id, client_secret = load_client(args.client_secret)
    verifier, challenge = pkce_pair()
    state = secrets.token_urlsafe(24)
    server = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    redirect_uri = f"http://127.0.0.1:{server.server_port}"
    url = auth_url(client_id, redirect_uri, challenge, state)
    print(f"{CHANNELS[args.slug][0]} için tarayıcı açılıyor. Açılmazsa bu adrese git:\n{url}")
    webbrowser.open(url)
    try:
        code = wait_for_code(server, state)
    finally:
        server.server_close()
    with httpx.Client(timeout=30) as client:
        tokens = exchange(client, client_id, client_secret, code, verifier, redirect_uri)
        title = channel_title(client, tokens["access_token"])
    prefix = f"YOUTUBE_{args.slug.upper()}_"
    current = args.env.read_text(encoding="utf-8") if args.env.exists() else ""
    content = upsert_env(current, {
        prefix + "CLIENT_ID": client_id, prefix + "CLIENT_SECRET": client_secret,
        prefix + "REFRESH_TOKEN": tokens["refresh_token"],
    })
    # Sır içeren dosya yalnız sahibine açık olsun (Linux/Oracle'da 0600; Windows'ta etkisiz).
    fd = os.open(args.env, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(content)
    os.chmod(args.env, 0o600)
    print(f"Bağlandı: {title} -> {args.slug}. Bilgiler {args.env} dosyasına yazıldı.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SetupError as error:
        print(f"Hata: {error}", file=sys.stderr)
        sys.exit(1)
