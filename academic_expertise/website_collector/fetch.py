"""HTTP erişimi: yeniden deneme, robots.txt kontrolü ve isteğe bağlı JavaScript render (Playwright)."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = os.getenv(
    "WEBSITE_COLLECTOR_UA",
    "AcademicExpertiseWebsiteCollector/2.0 (student research project; polite crawler)",
)
CONNECT_TIMEOUT = 15
READ_TIMEOUT = 45
DEFAULT_DELAY = float(os.getenv("WEBSITE_COLLECTOR_DELAY", "0.7"))


class FetchError(Exception):
    """Sınıflandırılmış erişim hatası. `code` audit raporuna yazılır."""

    def __init__(self, code: str, message: str, http_status: int | None = None):
        super().__init__(message)
        self.code = code
        self.http_status = http_status


@dataclass
class FetchResult:
    url: str
    final_url: str
    html: str
    http_status: int | None
    method: str  # "static" | "playwright"


@dataclass
class Fetcher:
    respect_robots: bool = True
    delay: float = DEFAULT_DELAY
    session: requests.Session = field(default=None)  # type: ignore[assignment]
    _robots: dict = field(default_factory=dict)
    _last_request: float = 0.0
    _browser_ctx: object = None
    _playwright: object = None
    _browser: object = None

    def __post_init__(self) -> None:
        if self.session is None:
            self.session = requests.Session()
            retry = Retry(
                total=2, connect=1, read=2, backoff_factor=1.5,
                status_forcelist=(429, 500, 502, 503, 504),
                allowed_methods=frozenset(["GET"]), respect_retry_after_header=True,
            )
            adapter = HTTPAdapter(max_retries=retry, pool_connections=4, pool_maxsize=4)
            self.session.mount("https://", adapter)
            self.session.mount("http://", adapter)
            self.session.headers.update({
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en,tr;q=0.8",
            })

    # ------------------------------------------------------------------ robots
    def allowed(self, url: str) -> bool:
        if not self.respect_robots:
            return True
        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        if base not in self._robots:
            parser = RobotFileParser()
            try:
                resp = self.session.get(urljoin(base, "/robots.txt"),
                                        timeout=(CONNECT_TIMEOUT, 20))
                # RFC 9309: 4xx (401/403 dahil) = robots.txt yok -> kural yok.
                # Eski sürüm 401/403'ü "her şey yasak" sayıyordu; güvenlik duvarı robots.txt'ye
                # 403 döndürdüğünde yanlış 'blocked_by_robots_txt' raporlanıyordu.
                if resp.status_code >= 400:
                    parser.parse([])
                else:
                    parser.parse(resp.text.splitlines())
            except requests.RequestException:
                # robots.txt okunamazsa site erişimi de büyük olasılıkla başarısız olur;
                # karar asıl isteğe bırakılır.
                parser.parse([])
            self._robots[base] = parser
        return self._robots[base].can_fetch(USER_AGENT, url)

    def _throttle(self) -> None:
        wait = self.delay - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        self._last_request = time.monotonic()

    # ------------------------------------------------------------------ static
    def get(self, url: str) -> FetchResult:
        if not self.allowed(url):
            raise FetchError("blocked_by_robots_txt", f"robots.txt bu URL'ye izin vermiyor: {url}")
        self._throttle()
        try:
            resp = self.session.get(url, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT))
        except requests.exceptions.ProxyError as exc:
            raise FetchError("network_blocked", f"Proxy/ağ politikası isteği reddetti: {exc}") from exc
        except requests.exceptions.SSLError as exc:
            raise FetchError("ssl_error", str(exc)) from exc
        except requests.exceptions.Timeout as exc:
            raise FetchError("timeout", str(exc)) from exc
        except requests.RequestException as exc:
            raise FetchError("network_error", str(exc)) from exc
        if resp.status_code >= 400:
            raise FetchError("http_error", f"HTTP {resp.status_code} - {url}", resp.status_code)
        ctype = resp.headers.get("Content-Type", "")
        if "html" not in ctype and "xml" not in ctype and ctype:
            raise FetchError("not_html", f"HTML olmayan içerik ({ctype}) - {url}", resp.status_code)
        if not resp.encoding or resp.encoding.lower() == "iso-8859-1":
            resp.encoding = resp.apparent_encoding
        return FetchResult(url, resp.url, resp.text, resp.status_code, "static")

    # -------------------------------------------------------------- playwright
    @staticmethod
    def playwright_available() -> bool:
        try:
            import playwright.sync_api  # noqa: F401
        except Exception:
            return False
        return True

    def render(self, url: str, wait_ms: int = 2500, scrolls: int = 4) -> FetchResult:
        """JavaScript ile yüklenen sayfaları gerçek tarayıcıda (Chromium) render eder."""
        if not self.allowed(url):
            raise FetchError("blocked_by_robots_txt", f"robots.txt bu URL'ye izin vermiyor: {url}")
        if not self.playwright_available():
            raise FetchError(
                "js_rendering_unavailable",
                "Sayfa JavaScript ile yükleniyor; Playwright kurulu değil "
                "(pip install playwright && python -m playwright install chromium).",
            )
        from playwright.sync_api import Error as PWError
        from playwright.sync_api import sync_playwright

        self._throttle()
        try:
            if self._browser is None:
                self._playwright = sync_playwright().start()
                self._browser = self._playwright.chromium.launch(headless=True)
                self._browser_ctx = self._browser.new_context(user_agent=USER_AGENT, locale="en-GB")
            page = self._browser_ctx.new_page()
            try:
                response = page.goto(url, wait_until="domcontentloaded", timeout=60_000)
                try:
                    page.wait_for_load_state("networkidle", timeout=20_000)
                except PWError:
                    pass
                for _ in range(scrolls):
                    page.mouse.wheel(0, 20_000)
                    page.wait_for_timeout(600)
                page.wait_for_timeout(wait_ms)
                html = page.content()
                status = response.status if response else None
                final = page.url
            finally:
                page.close()
        except PWError as exc:
            msg = str(exc)
            if "ERR_TUNNEL_CONNECTION_FAILED" in msg or "ERR_PROXY" in msg:
                code = "network_blocked"
            elif any(e in msg for e in ("ERR_NAME_NOT_RESOLVED", "ERR_CONNECTION", "ERR_INTERNET_DISCONNECTED",
                                        "ERR_ADDRESS_UNREACHABLE", "ERR_TIMED_OUT")):
                code = "network_error"
            elif "Executable doesn't exist" in msg:
                code = "js_rendering_unavailable"
            else:
                code = "js_render_failed"
            raise FetchError(code, f"Playwright render hatası: {msg.splitlines()[0]}") from exc
        if status and status >= 400:
            raise FetchError("http_error", f"HTTP {status} - {url}", status)
        return FetchResult(url, final, html, status, "playwright")

    def close(self) -> None:
        try:
            if self._browser is not None:
                self._browser.close()
            if self._playwright is not None:
                self._playwright.stop()
        except Exception:
            pass
        self._browser = self._playwright = self._browser_ctx = None
