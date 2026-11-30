"""Güvenli web sitesi çekici (Faz 11).

İşletme web sitesini doğrudan sunucumuzdan çeker; bu yüzden asıl risk SSRF'tir. Kurallar:

* yalnız http/https, port 80/443, kullanıcı bilgisi yok, IP literal'i yok;
* ana makine adı enjekte edilebilir bir çözümleyiciyle çözülür ve YALNIZ genel (public) IP'lere çözülmelidir;
* bağlantı çözülen IP'ye sabitlenir (DNS rebinding'e karşı): istek IP'ye gider, `Host` başlığı ve TLS SNI
  gerçek ad olarak gönderilir; bir çalıştırma içinde her ad yalnız bir kez çözülür;
* en çok 3 yönlendirme; HER sıçramada şema, ad ve IP yeniden doğrulanır; https→http düşürme reddedilir;
* 8 sn bağlanma / 15 sn toplam zaman aşımı, 1 MB yanıt sınırı (akış sırasında kesilir);
* yalnız text/html veya xhtml; /robots.txt (bizim UA veya *) yasaklıyorsa sayfa çekilmez ('robots_blocked');
* ana makine başına 10 sn'de bir sayfa çekimi ve çalıştırma başına en çok N istek;
* çerez saklanmaz, JavaScript çalıştırılmaz (sınırlama: yalnız statik HTML okunur).

Gerçek ağ erişimi yalnız `SiteFetcher` içindeki httpx istemcisindedir; testler `transport` ve `resolver` enjekte eder.
"""

import ipaddress
import re
import socket
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx

USER_AGENT = "AICompanyOS-SiteAudit/1.0 (+bilgi: patron iletişim)"
ROBOTS_TOKEN = "AICompanyOS-SiteAudit"
MAX_URL = 2048
MAX_BYTES = 1_000_000
MAX_ROBOTS_BYTES = 200_000
MAX_STORED_HTML = 300_000  # ham HTML bunun ötesinde saklanmaz (bu modül hiçbir şey saklamaz; sabit tüketicilere sınırdır)
MAX_REDIRECTS = 3
CONNECT_TIMEOUT = 8.0
TOTAL_TIMEOUT = 15.0
HOST_INTERVAL = 10.0
MAX_REQUESTS_PER_RUN = 8
HTML_TYPES = ("text/html", "application/xhtml+xml")

Status = Literal["fetched", "failed", "robots_blocked", "blocked_url"]
Resolver = Callable[[str, int], Sequence[str]]
Clock = Callable[[], float]

MESSAGES: dict[str, str] = {
    "invalid_url": "Adres geçersiz veya güvenli değil; istek yapılmadı.",
    "private_address": "Adres genel olmayan bir IP'ye çözülüyor; istek yapılmadı.",
    "https_downgrade": "Yönlendirme https'ten http'ye düşürüyor; reddedildi.",
    "dns_error": "Alan adı çözümlenemedi.",
    "too_many_redirects": "Çok fazla yönlendirme.",
    "response_too_large": "Yanıt 1 MB sınırını aştı; kesildi.",
    "not_html": "Yanıt HTML değil.",
    "http_error": "Site hata durumu döndürdü.",
    "timeout": "Site zaman aşımına uğradı.",
    "request_failed": "Siteye bağlanılamadı.",
    "robots_disallow": "robots.txt bu adresin çekilmesini yasaklıyor; sayfa çekilmedi.",
    "robots_unavailable": "robots.txt okunamadı (sunucu hatası); güvenli tarafta kalınarak çekilmedi.",
    "rate_limited": "Aynı siteye 10 saniye içinde tekrar istek yapılamaz.",
    "too_many_requests": "Çalıştırma başına istek sınırı doldu.",
    "no_url": "İşletme kaydında web adresi yok.",
}


def message(code: str | None) -> str:
    return MESSAGES.get(code or "", "Beklenmeyen hata.")


@dataclass(frozen=True)
class FetchResult:
    status: Status
    url: str
    final_url: str | None = None
    http_status: int | None = None
    error_code: str | None = None
    html: str | None = None
    page_bytes: int = 0
    redirects: tuple[str, ...] = ()


class _Stop(Exception):
    def __init__(self, status: Status, code: str, http_status: int | None = None) -> None:
        super().__init__(code)
        self.status, self.code, self.http_status = status, code, http_status


# --- IP ve ad doğrulama ------------------------------------------------------------------------

_BLOCKED_V6 = tuple(ipaddress.ip_network(net) for net in ("64:ff9b::/96", "64:ff9b:1::/48", "2002::/16", "2001::/32",
                                                          "100::/64", "fec0::/10"))
_BLOCKED_V4 = tuple(ipaddress.ip_network(net) for net in ("100.64.0.0/10", "169.254.0.0/16", "192.0.0.0/24",
                                                          "198.18.0.0/15", "240.0.0.0/4"))


def is_public_ip(value: str) -> bool:
    """Yalnız genel yönlendirilebilir adresler: loopback, özel, link-local (169.254.169.254 dahil), CGNAT,
    multicast, ayrılmış, belirtilmemiş ve IPv4-eşlemeli/gömülü IPv6 adresleri reddedilir."""
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    if ip.version == 6:
        assert isinstance(ip, ipaddress.IPv6Address)
        if ip.ipv4_mapped is not None or ip.sixtofour is not None or ip.teredo is not None:
            return False
        if any(ip in net for net in _BLOCKED_V6):
            return False
    elif any(ip in net for net in _BLOCKED_V4):
        return False
    return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved
                or ip.is_unspecified or not ip.is_global)


def default_resolver(host: str, port: int) -> list[str]:
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


@dataclass(frozen=True)
class Target:
    scheme: str
    host: str  # küçük harf, IDNA/ascii
    port: int
    explicit_port: bool
    path_query: str

    @property
    def origin(self) -> str:
        return f"{self.scheme}://{self.host}" + (f":{self.port}" if self.explicit_port else "")

    @property
    def url(self) -> str:
        return self.origin + self.path_query


_HOST_RE = re.compile(r"[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9\-]{0,61}[a-z0-9])?)+")


def parse_target(url: str) -> Target:
    """Adres kurallarını uygular; ihlalde `blocked_url` ile durur. DNS çözümlemesi yapmaz."""
    if not url or len(url) > MAX_URL or any(ord(char) < 33 or ord(char) == 127 for char in url):
        raise _Stop("blocked_url", "invalid_url")
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        raise _Stop("blocked_url", "invalid_url") from None
    if parts.scheme not in ("http", "https") or not host or "@" in parts.netloc:
        raise _Stop("blocked_url", "invalid_url")
    if port not in (None, 80, 443):
        raise _Stop("blocked_url", "invalid_url")
    host = host.rstrip(".").lower()
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal", ".lan", ".home.arpa", ".onion")):
        raise _Stop("blocked_url", "invalid_url")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise _Stop("blocked_url", "invalid_url")  # IP literal'i kabul edilmez; alan adı gerekir
    if re.fullmatch(r"[0-9a-fx.]+", host) or "." not in host:
        raise _Stop("blocked_url", "invalid_url")
    try:
        ascii_host = host.encode("idna").decode("ascii")
    except UnicodeError:
        raise _Stop("blocked_url", "invalid_url") from None
    if not _HOST_RE.fullmatch(ascii_host):
        raise _Stop("blocked_url", "invalid_url")
    default = 443 if parts.scheme == "https" else 80
    path = parts.path or "/"
    query = f"?{parts.query}" if parts.query else ""
    return Target(parts.scheme, ascii_host, port or default, port is not None and port != default, path + query)


# --- nezaket (ana makine başına hız sınırı) ------------------------------------------------------

class Politeness:
    """Ana makine başına en çok bir çalıştırma girişi / `interval` sn. Süreç içi, iş parçacığı güvenli."""

    def __init__(self, interval: float = HOST_INTERVAL, clock: Clock = time.monotonic) -> None:
        self.interval, self.clock = interval, clock
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def admit(self, host: str) -> bool:
        now = self.clock()
        with self._lock:
            last = self._last.get(host)
            if last is not None and now - last < self.interval:
                return False
            self._last[host] = now
            if len(self._last) > 2000:  # sınırsız büyümeyi önle
                for key in [k for k, v in self._last.items() if now - v >= self.interval]:
                    del self._last[key]
            return True


POLITENESS = Politeness()


@dataclass
class _Response:
    status: int
    headers: httpx.Headers
    body: bytes
    location: str | None


@dataclass
class _Run:
    started: float
    requests: int = 0
    resolved: dict[str, list[str]] = field(default_factory=dict)
    admitted: set[str] = field(default_factory=set)
    robots: dict[str, RobotFileParser | None] = field(default_factory=dict)


def decode_body(body: bytes, content_type: str) -> str:
    """Karakter kümesini güvenle çözer: başlık, sonra meta, sonra utf-8; hatalı baytlar değiştirilir."""
    charset = None
    match = re.search(r"charset\s*=\s*[\"']?([A-Za-z0-9_\-:.]+)", content_type, re.IGNORECASE)
    if match:
        charset = match.group(1)
    if charset is None:
        sniff = re.search(rb"<meta[^>]+charset\s*=\s*[\"']?\s*([A-Za-z0-9_\-:.]+)", body[:2048], re.IGNORECASE)
        if sniff:
            charset = sniff.group(1).decode("ascii", "ignore")
    for candidate in (charset, "utf-8"):
        if not candidate:
            continue
        try:
            return body.decode(candidate, errors="replace")
        except (LookupError, ValueError):
            continue
    return body.decode("utf-8", errors="replace")


class SiteFetcher:
    def __init__(self, resolver: Resolver | None = None, transport: httpx.BaseTransport | None = None,
                 clock: Clock = time.monotonic, politeness: Politeness | None = None,
                 max_requests: int = MAX_REQUESTS_PER_RUN) -> None:
        self.resolver = resolver or default_resolver
        self.transport = transport
        self.clock = clock
        self.politeness = politeness or POLITENESS
        self.max_requests = max_requests

    # -- genel giriş ---------------------------------------------------------------------------
    def fetch(self, url: str) -> FetchResult:
        run = _Run(started=self.clock())
        current = url
        redirects: list[str] = []
        try:
            target = parse_target(current)
            for hop in range(MAX_REDIRECTS + 1):
                self._robots_check(run, target)
                response = self._request(run, target, MAX_BYTES, html_only=True)
                if response.status in (301, 302, 303, 307, 308) and response.location:
                    if hop == MAX_REDIRECTS:
                        raise _Stop("failed", "too_many_redirects", response.status)
                    nxt = parse_target(urljoin(target.url, response.location))
                    if target.scheme == "https" and nxt.scheme == "http":
                        raise _Stop("blocked_url", "https_downgrade", response.status)
                    redirects.append(nxt.url)
                    target = nxt
                    continue
                if not 200 <= response.status < 300:
                    raise _Stop("failed", "http_error", response.status)
                html = decode_body(response.body, response.headers.get("content-type", ""))
                return FetchResult("fetched", url, target.url, response.status, None, html, len(response.body),
                                   tuple(redirects))
        except _Stop as stop:
            return FetchResult(stop.status, url, redirects[-1] if redirects else None, stop.http_status, stop.code,
                               None, 0, tuple(redirects))
        raise AssertionError("unreachable")  # pragma: no cover

    # -- robots.txt ----------------------------------------------------------------------------
    def _robots_check(self, run: _Run, target: Target) -> None:
        if target.host not in run.admitted:
            if not self.politeness.admit(target.host):
                raise _Stop("failed", "rate_limited")
            run.admitted.add(target.host)
        key = target.origin
        if key not in run.robots:
            run.robots[key] = self._load_robots(run, target)
        parser = run.robots[key]
        if parser is not None and not parser.can_fetch(ROBOTS_TOKEN, target.url):
            raise _Stop("robots_blocked", "robots_disallow")

    def _load_robots(self, run: _Run, target: Target) -> RobotFileParser | None:
        robots = Target(target.scheme, target.host, target.port, target.explicit_port, "/robots.txt")
        for _ in range(MAX_REDIRECTS + 1):
            response = self._request(run, robots, MAX_ROBOTS_BYTES, html_only=False)
            if response.status in (301, 302, 303, 307, 308) and response.location:
                nxt = parse_target(urljoin(robots.url, response.location))
                if robots.scheme == "https" and nxt.scheme == "http":
                    raise _Stop("blocked_url", "https_downgrade", response.status)
                robots = nxt
                continue
            if response.status == 429 or response.status >= 500:
                raise _Stop("failed", "robots_unavailable", response.status)  # geçici hata: güvenli tarafta kal
            if 400 <= response.status < 500:
                return None  # 404/401/403 vb.: robots.txt yok/erişilemez sayılır, kısıtlama yok
            if response.status != 200:
                raise _Stop("failed", "robots_unavailable", response.status)
            parser = RobotFileParser()
            parser.parse(decode_body(response.body, response.headers.get("content-type", "")).splitlines())
            return parser
        raise _Stop("failed", "robots_unavailable")

    # -- tek HTTP isteği (IP sabitlemeli) -----------------------------------------------------------
    def _resolve(self, run: _Run, target: Target) -> list[str]:
        cached = run.resolved.get(target.host)
        if cached is not None:
            return cached
        try:
            addresses = [str(item) for item in self._resolve_bounded(run, target)][:16]
        except (OSError, UnicodeError):
            raise _Stop("failed", "dns_error") from None
        if not addresses:
            raise _Stop("failed", "dns_error")
        if not all(is_public_ip(item) for item in addresses):
            raise _Stop("blocked_url", "private_address")
        ordered = sorted(dict.fromkeys(addresses), key=lambda item: ":" in item)  # IPv4 önce
        run.resolved[target.host] = ordered  # bu çalıştırmada ad bir daha çözülmez (rebinding'e karşı sabit)
        return ordered

    def _remaining(self, run: _Run) -> float:
        remaining = TOTAL_TIMEOUT - (self.clock() - run.started)
        if remaining <= 0:
            raise _Stop("failed", "timeout")
        return remaining

    def _resolve_bounded(self, run: _Run, target: Target) -> Sequence[str]:
        """Çözümleyiciyi kalan toplam süreyle sınırlar (getaddrinfo'nun kendi zaman aşımı yoktur)."""
        box: dict[str, Any] = {}

        def work() -> None:
            try:
                box["value"] = self.resolver(target.host, target.port)
            except BaseException as error:  # noqa: BLE001 - iş parçacığından taşınır
                box["error"] = error

        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        worker.join(self._remaining(run))
        if worker.is_alive():
            raise _Stop("failed", "timeout")
        if "error" in box:
            raise box["error"]
        value: Sequence[str] = box["value"]
        return value

    def _budget(self, run: _Run) -> None:
        if self.clock() - run.started > TOTAL_TIMEOUT:
            raise _Stop("failed", "timeout")
        run.requests += 1
        if run.requests > self.max_requests:
            raise _Stop("failed", "too_many_requests")

    def _request(self, run: _Run, target: Target, limit: int, html_only: bool) -> _Response:
        self._budget(run)
        addresses = self._resolve(run, target)
        host_header = target.host + (f":{target.port}" if target.explicit_port else "")
        # UA'daki "ş" ASCII dışıdır; httpx'e UTF-8 bayt olarak verilir (spesifikasyondaki tam metin korunur).
        headers = [(b"Host", host_header.encode("ascii")), (b"User-Agent", USER_AGENT.encode("utf-8")),
                   (b"Accept", b"text/html,application/xhtml+xml;q=0.9,*/*;q=0.1"), (b"Accept-Language", b"tr,en;q=0.5")]
        extensions: dict[str, Any] = {"sni_hostname": target.host} if target.scheme == "https" else {}
        last_error: _Stop | None = None
        for address in addresses[:3]:
            pinned = httpx.URL(target.url).copy_with(host=address)
            try:
                return self._send(run, pinned, headers, extensions, limit, html_only)
            except httpx.ConnectError:
                last_error = _Stop("failed", "request_failed")
                continue
            except httpx.TimeoutException:
                raise _Stop("failed", "timeout") from None
            except httpx.HTTPError:
                raise _Stop("failed", "request_failed") from None
        raise last_error or _Stop("failed", "request_failed")

    def _send(self, run: _Run, url: httpx.URL, headers: list[tuple[bytes, bytes]], extensions: dict[str, Any], limit: int,
              html_only: bool) -> _Response:
        remaining = self._remaining(run)
        timeout = httpx.Timeout(remaining, connect=min(CONNECT_TIMEOUT, remaining))
        # Her istek için yeni istemci: çerez kavanozu paylaşılmaz, proxy/ortam ayarları okunmaz.
        client = httpx.Client(transport=self.transport, timeout=timeout, follow_redirects=False, trust_env=False,
                              cookies=None)
        # Gerçek duvar saati sınırı: httpx zaman aşımları işlem başınadır (yavaş başlık/gövde damlatma toplamı aşar);
        # bekçi süre dolunca istemciyi kapatır, bloklanmış okuma hata verir ve toplam süre aşımı olarak raporlanır.
        expired = threading.Event()

        def expire() -> None:
            expired.set()
            client.close()

        watchdog = threading.Timer(remaining, expire)
        watchdog.daemon = True
        watchdog.start()
        try:
            return self._stream(run, client, url, headers, extensions, limit, html_only)
        except httpx.HTTPError:
            if expired.is_set():
                raise _Stop("failed", "timeout") from None
            raise
        finally:
            watchdog.cancel()
            client.close()

    def _stream(self, run: _Run, client: httpx.Client, url: httpx.URL, headers: list[tuple[bytes, bytes]],
                extensions: dict[str, Any], limit: int, html_only: bool) -> _Response:
        with client.stream("GET", url, headers=headers, extensions=extensions) as response:
            status = response.status_code
            if status in (301, 302, 303, 307, 308):
                return _Response(status, response.headers, b"", response.headers.get("location"))
            if html_only and 200 <= status < 300:
                ctype = response.headers.get("content-type", "").split(";")[0].strip().lower()
                if ctype not in HTML_TYPES:
                    raise _Stop("failed", "not_html", status)
            declared = response.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > limit:
                raise _Stop("failed", "response_too_large", status)
            if not (200 <= status < 300) and html_only:
                return _Response(status, response.headers, b"", None)
            body = bytearray()
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > limit:
                    raise _Stop("failed", "response_too_large", status)
                if self.clock() - run.started > TOTAL_TIMEOUT:
                    raise _Stop("failed", "timeout", status)
            return _Response(status, response.headers, bytes(body), None)
