"""Isolated real Nginx allowlist test. No production connection or credentials."""
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4


def docker(*args: str) -> str:
    return subprocess.check_output(["docker", *args], text=True, stderr=subprocess.STDOUT).strip()


def run() -> None:
    name = "aisirket-meta-" + uuid4().hex[:10]
    upstream, proxy = name + "-web", name + "-proxy"
    config = Path("infra/nginx.meta-public.conf").resolve()
    source = """from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'upstream')
    def do_POST(self):
        self.send_response(204); self.end_headers()
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def log_message(self, *args): pass
HTTPServer(('0.0.0.0', 8000), Handler).serve_forever()
"""
    docker("network", "create", name)
    try:
        docker("run", "--detach", "--rm", "--name", upstream, "--network", name, "--network-alias", "web",
               "python:3.12-slim", "python", "-c", source)
        docker("run", "--detach", "--rm", "--name", proxy, "--network", name,
               "-p", "127.0.0.1::8080", "-v", f"{config}:/etc/nginx/conf.d/default.conf:ro", "nginx:stable-alpine")
        port = docker("port", proxy, "8080/tcp").rsplit(":", 1)[1]
        base = "http://127.0.0.1:" + port
        for _ in range(50):
            try:
                with urllib.request.urlopen(base + "/webhooks/instagram", timeout=2) as response:
                    if response.read() == b"upstream":
                        break
            except (OSError, urllib.error.HTTPError):
                time.sleep(0.2)
        else:
            raise AssertionError("Webhook proxy did not become ready")
        with urllib.request.urlopen(urllib.request.Request(base + "/webhooks/instagram", data=b"{}"), timeout=3) as response:
            assert response.status == 204
        media = base + "/public/social-media/" + "a" * 64
        with urllib.request.urlopen(media, timeout=3) as response:
            assert response.read() == b"upstream"
        with urllib.request.urlopen(urllib.request.Request(media, method="HEAD"), timeout=3) as response:
            assert response.status == 200
        try:
            urllib.request.urlopen(urllib.request.Request(media, data=b"blocked"), timeout=3)
            raise AssertionError("Public media allowed POST")
        except urllib.error.HTTPError as error:
            assert error.code == 403
        for path in ["/", "/api/integrations/instagram", "/api/organization", "/docs", "/assets/app.js",
                     "/webhooks/instagram/", "/webhooks/instagram/../api/session"]:
            try:
                urllib.request.urlopen(base + path, timeout=3)
                raise AssertionError("Private path exposed: " + path)
            except urllib.error.HTTPError as error:
                assert error.code == 404, (path, error.code)
        token = "verify-token-log-canary"
        with urllib.request.urlopen(base + "/webhooks/instagram?hub.verify_token=" + token, timeout=3):
            pass
        assert token not in docker("logs", proxy)
        print("Meta public Nginx: GET/POST proxy, 8 private paths blocked, verify token absent from logs: passed")
    finally:
        for container in [proxy, upstream]:
            subprocess.run(["docker", "rm", "--force", container], capture_output=True)
        docker("network", "rm", name)


if __name__ == "__main__":
    run()
