import threading
import time

import httpx
import pytest

from backend import site_fetch
from backend.site_fetch import Politeness, SiteFetcher
from test_site_fetch import HTML, PAGE, Env


class HangingTransport(httpx.BaseTransport):
    """Başlık damlatan sunucu: close() çağrılana dek bloklanır (gerçek duvar saati sınırını sınar)."""

    def __init__(self):
        self.release = threading.Event()

    def handle_request(self, request):
        self.release.wait(10)
        raise httpx.ReadError("bağlantı kapatıldı", request=request)

    def close(self):
        self.release.set()


def test_wall_clock_deadline_aborts_slow_header_drip(monkeypatch):
    monkeypatch.setattr(site_fetch, "TOTAL_TIMEOUT", 0.4)
    fetcher = SiteFetcher(resolver=lambda host, port: ["93.184.216.34"], transport=HangingTransport(), politeness=Politeness())
    started = time.monotonic()
    result = fetcher.fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "timeout"
    assert time.monotonic() - started < 3  # 10 sn'lik bloklanma beklenmedi


def test_dns_resolution_is_bounded_by_total_deadline(monkeypatch):
    monkeypatch.setattr(site_fetch, "TOTAL_TIMEOUT", 0.3)
    gate = threading.Event()

    def stuck(host, port):
        gate.wait(10)
        return ["93.184.216.34"]

    fetcher = SiteFetcher(resolver=stuck, transport=httpx.MockTransport(lambda r: httpx.Response(200)), politeness=Politeness())
    started = time.monotonic()
    result = fetcher.fetch("https://ornek.com/")
    gate.set()
    assert result.status == "failed" and result.error_code == "timeout" and time.monotonic() - started < 3


@pytest.mark.parametrize("status,expected", [(429, "robots_unavailable"), (500, "robots_unavailable"),
                                             (503, "robots_unavailable"), (401, "fetched"), (403, "fetched"),
                                             (404, "fetched"), (410, "fetched")])
def test_robots_status_handling(status, expected):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(status)
        return httpx.Response(200, content=PAGE, headers=HTML)

    env = Env({"ornek.com": ["93.184.216.34"]}, handler)
    result = env.fetcher().fetch("https://ornek.com/")
    assert (result.error_code if result.status == "failed" else result.status) == expected
