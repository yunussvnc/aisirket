import httpx
import pytest

from backend import site_fetch
from backend.site_fetch import Politeness, SiteFetcher, decode_body, is_public_ip

PAGE = b"<!doctype html><html lang='tr'><head><title>Test</title></head><body><h1>Merhaba</h1></body></html>"
HTML = {"content-type": "text/html; charset=utf-8"}


class Env:
    """Sahte çözümleyici + MockTransport; gerçek ağ yoktur."""

    def __init__(self, hosts, handler):
        self.hosts = hosts
        self.handler = handler
        self.requests: list[httpx.Request] = []
        self.resolved: list[str] = []
        self.now = 0.0

    def resolver(self, host, port):
        self.resolved.append(host)
        value = self.hosts[host]
        return value(len(self.resolved)) if callable(value) else value

    def transport(self):
        def handle(request):
            self.requests.append(request)
            return self.handler(request)
        return httpx.MockTransport(handle)

    def fetcher(self, **options):
        options.setdefault("politeness", Politeness(clock=lambda: self.now))
        options.setdefault("clock", lambda: self.now)
        return SiteFetcher(resolver=self.resolver, transport=self.transport(), **options)


def serve(body=PAGE, headers=None, status=200, robots=None):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404) if robots is None else httpx.Response(200, text=robots)
        return httpx.Response(status, content=body, headers=headers or HTML)
    return handler


def test_public_site_is_fetched_with_pinned_ip_host_header_and_sni():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve())
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "fetched" and result.http_status == 200 and "Merhaba" in (result.html or "")
    assert result.final_url == "https://ornek.com/" and result.page_bytes == len(PAGE)
    assert [r.url.path for r in env.requests] == ["/robots.txt", "/"]
    for request in env.requests:
        assert request.url.host == "93.184.216.34"  # IP'ye sabitlenmiş
        assert request.headers["host"] == "ornek.com"
        assert request.extensions["sni_hostname"] == "ornek.com"
        assert request.headers["user-agent"] == site_fetch.USER_AGENT
        assert "cookie" not in request.headers


@pytest.mark.parametrize("address", [
    "127.0.0.1", "127.1.2.3", "10.0.0.5", "172.16.0.1", "172.31.255.255", "192.168.1.1", "169.254.169.254", "169.254.1.1",
    "100.64.0.1", "100.127.255.255", "224.0.0.1", "239.255.255.250", "240.0.0.1", "255.255.255.255", "0.0.0.0", "192.0.0.1",
    "198.18.0.1", "::1", "::", "fe80::1", "fc00::1", "fd12::1", "ff02::1", "::ffff:10.0.0.1", "::ffff:127.0.0.1",
    "::ffff:8.8.8.8", "64:ff9b::808:808", "2002:808:808::1", "2001:0:4136:e378::1",
])
def test_blocked_ip_classes_never_connect(address):
    env = Env({"kotu.example.com": [address]}, serve())
    result = env.fetcher().fetch("https://kotu.example.com/")
    assert result.status == "blocked_url" and result.error_code == "private_address"
    assert env.requests == []


@pytest.mark.parametrize("address", ["8.8.8.8", "93.184.216.34", "1.1.1.1", "2606:4700:4700::1111"])
def test_public_ips_are_accepted(address):
    assert is_public_ip(address)


def test_mixed_resolution_is_rejected():
    env = Env({"karisik.example.com": ["93.184.216.34", "10.0.0.1"]}, serve())
    assert env.fetcher().fetch("https://karisik.example.com/").status == "blocked_url"
    assert env.requests == []


@pytest.mark.parametrize("url", [
    "ftp://ornek.com/", "file:///etc/passwd", "gopher://ornek.com/", "https://ornek.com:8443/", "http://ornek.com:22/",
    "https://kullanici:parola@ornek.com/", "https://kullanici@ornek.com/", "http://127.0.0.1/", "http://[::1]/",
    "http://2130706433/", "http://0x7f.1/", "https://localhost/", "https://intranet.internal/", "https://tek/",
    "https://ornek.com/" + "a" * 2100, "https://ornek.com/\nx", "", "javascript:alert(1)", "https://ornek..com/",
])
def test_invalid_urls_are_blocked_before_dns(url):
    env = Env({}, serve())
    result = env.fetcher().fetch(url)
    assert result.status == "blocked_url" and result.error_code == "invalid_url"
    assert env.requests == [] and env.resolved == []


def test_redirect_to_private_ip_is_blocked_on_that_hop():
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(302, headers={"location": "https://ic.example.com/yonetim"})

    env = Env({"ornek.com": ["93.184.216.34"], "ic.example.com": ["10.1.2.3"]}, handler)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "blocked_url" and result.error_code == "private_address"
    assert all(r.url.host == "93.184.216.34" for r in env.requests)
    assert result.redirects == ("https://ic.example.com/yonetim",)


@pytest.mark.parametrize("location", ["http://127.0.0.1/", "https://169.254.169.254/latest/meta-data/", "http://[::1]/",
                                      "ftp://ornek.com/x", "https://ornek.com:6379/"])
def test_redirect_to_literal_or_odd_targets_is_blocked(location):
    def handler(request):
        return httpx.Response(404) if request.url.path == "/robots.txt" else httpx.Response(301, headers={"location": location})

    env = Env({"ornek.com": ["93.184.216.34"]}, handler)
    assert env.fetcher().fetch("https://ornek.com/").status == "blocked_url"


def test_https_to_http_downgrade_is_refused_but_http_to_https_is_fine():
    def down(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(301, headers={"location": "http://ornek.com/"})

    env = Env({"ornek.com": ["93.184.216.34"]}, down)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "blocked_url" and result.error_code == "https_downgrade"

    def up(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.scheme == "http" or request.headers["host"] == "ornek.com" and request.url.scheme == "http":
            return httpx.Response(301, headers={"location": "https://ornek.com/"})
        return httpx.Response(200, content=PAGE, headers=HTML)

    env = Env({"ornek.com": ["93.184.216.34"]}, up)
    result = env.fetcher().fetch("http://ornek.com/")
    assert result.status == "fetched" and result.final_url == "https://ornek.com/"


def test_dns_rebinding_is_defeated_by_pinning():
    # İlk çözümleme genel, sonrakiler özel: tek çözümleme + sabit IP sayesinde bağlantı hep genel IP'ye gider.
    env = Env({"ornek.com": lambda call: ["93.184.216.34"] if call == 1 else ["127.0.0.1"]}, serve())
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "fetched"
    assert env.resolved == ["ornek.com"]
    assert {r.url.host for r in env.requests} == {"93.184.216.34"}


def test_dns_failure():
    def failing(host, port):
        raise OSError("nxdomain")

    result = SiteFetcher(resolver=failing, transport=httpx.MockTransport(lambda r: httpx.Response(200)),
                         politeness=Politeness()).fetch("https://yok.example.com/")
    assert result.status == "failed" and result.error_code == "dns_error"


def test_response_over_one_megabyte_is_aborted_while_streaming():
    chunks_sent = []

    def stream():
        for index in range(100):
            chunks_sent.append(index)
            yield b"x" * 100_000

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers=HTML, content=stream())

    env = Env({"ornek.com": ["93.184.216.34"]}, handler)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "response_too_large" and result.html is None
    assert len(chunks_sent) <= 12  # 100 parçanın tamamı okunmadı


def test_declared_content_length_over_limit_is_refused_without_reading():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(headers={**HTML, "content-length": "5000000"}, body=b"x"))
    assert env.fetcher().fetch("https://ornek.com/").error_code == "response_too_large"


def test_non_html_content_types_are_rejected_and_xhtml_accepted():
    for ctype in ("image/png", "application/pdf", "application/json", "text/plain"):
        env = Env({"ornek.com": ["93.184.216.34"]}, serve(headers={"content-type": ctype}))
        result = env.fetcher().fetch("https://ornek.com/")
        assert result.status == "failed" and result.error_code == "not_html", ctype
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(headers={"content-type": "application/xhtml+xml"}))
    assert env.fetcher().fetch("https://ornek.com/").status == "fetched"


def test_http_error_status_is_failed_with_code():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(status=503))
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "http_error" and result.http_status == 503


def test_charset_decoding_is_safe():
    turkish = "<title>Çiçek Şöför ğüış</title>".encode("iso-8859-9")
    assert "Çiçek" in decode_body(turkish, "text/html; charset=iso-8859-9")
    assert "Çiçek" in decode_body(b'<meta charset="windows-1254">' + turkish, "text/html")
    assert decode_body(b"\xff\xfe<p>", "text/html; charset=bilinmeyen-kodlama")  # bilinmeyen kodlama -> utf-8, hata yok
    assert "�" in decode_body(b"abc\xff", "text/html")


def test_robots_disallow_blocks_without_fetching_page():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(robots="User-agent: *\nDisallow: /\n"))
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "robots_blocked" and result.error_code == "robots_disallow" and result.html is None
    assert [r.url.path for r in env.requests] == ["/robots.txt"]


def test_robots_for_our_agent_and_allow_rules():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(robots="User-agent: AICompanyOS-SiteAudit\nDisallow: /\n"))
    assert env.fetcher().fetch("https://ornek.com/").status == "robots_blocked"
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(robots="User-agent: *\nDisallow: /gizli\n"))
    assert env.fetcher().fetch("https://ornek.com/").status == "fetched"
    env = Env({"ornek.com": ["93.184.216.34"]}, serve(robots="User-agent: googlebot\nDisallow: /\n"))
    assert env.fetcher().fetch("https://ornek.com/").status == "fetched"


def test_robots_server_error_is_treated_conservatively():
    def handler(request):
        return httpx.Response(500) if request.url.path == "/robots.txt" else httpx.Response(200, content=PAGE, headers=HTML)

    env = Env({"ornek.com": ["93.184.216.34"]}, handler)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "robots_unavailable"
    assert [r.url.path for r in env.requests] == ["/robots.txt"]


def redirecting(count, final=PAGE):
    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        step = int(request.url.path.strip("/") or 0)
        if step < count:
            return httpx.Response(302, headers={"location": f"/{step + 1}"})
        return httpx.Response(200, content=final, headers=HTML)
    return handler


def test_three_redirects_are_followed_and_a_fourth_is_refused():
    env = Env({"ornek.com": ["93.184.216.34"]}, redirecting(3))
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "fetched" and result.final_url == "https://ornek.com/3" and len(result.redirects) == 3
    env = Env({"ornek.com": ["93.184.216.34"]}, redirecting(4))
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "too_many_redirects"


def test_redirect_to_other_public_host_revalidates_and_checks_its_robots():
    def handler(request):
        host = request.headers["host"]
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /") if host == "diger.com" else httpx.Response(404)
        return httpx.Response(302, headers={"location": "https://diger.com/"}) if host == "ornek.com" else httpx.Response(200, content=PAGE, headers=HTML)

    env = Env({"ornek.com": ["93.184.216.34"], "diger.com": ["93.184.216.35"]}, handler)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "robots_blocked"
    assert env.resolved == ["ornek.com", "diger.com"]


def test_timeouts():
    def slow(request):
        raise httpx.ReadTimeout("yavaş", request=request)

    env = Env({"ornek.com": ["93.184.216.34"]}, slow)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "timeout"

    env = Env({"ornek.com": ["93.184.216.34"]}, lambda r: None)

    def trickle():
        for _ in range(10):
            env.now += 3.0  # her parça sahte saati 3 sn ilerletir: toplam 15 sn aşılır
            yield b"x" * 10

    def handler(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        return httpx.Response(200, headers=HTML, content=trickle())

    env.handler = handler
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "timeout"


def test_connect_error_is_a_clean_failure():
    def refuse(request):
        raise httpx.ConnectError("reddedildi", request=request)

    env = Env({"ornek.com": ["93.184.216.34"]}, refuse)
    result = env.fetcher().fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "request_failed"


def test_per_host_politeness_and_request_budget():
    env = Env({"ornek.com": ["93.184.216.34"]}, serve())
    fetcher = env.fetcher()
    assert fetcher.fetch("https://ornek.com/").status == "fetched"
    env.now += 5
    again = fetcher.fetch("https://ornek.com/")
    assert again.status == "failed" and again.error_code == "rate_limited"
    env.now += 6  # toplam 11 sn
    assert fetcher.fetch("https://ornek.com/").status == "fetched"
    env = Env({"ornek.com": ["93.184.216.34"]}, redirecting(3))
    result = env.fetcher(max_requests=3).fetch("https://ornek.com/")
    assert result.status == "failed" and result.error_code == "too_many_requests"


def test_cookies_are_never_stored_or_replayed():
    def handler(request):
        assert "cookie" not in request.headers
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        if request.url.path == "/":
            return httpx.Response(302, headers={"location": "/2", "set-cookie": "oturum=1; Path=/"})
        return httpx.Response(200, content=PAGE, headers=HTML)

    env = Env({"ornek.com": ["93.184.216.34"]}, handler)
    assert env.fetcher().fetch("https://ornek.com/").status == "fetched"
