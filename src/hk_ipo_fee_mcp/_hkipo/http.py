"""Polite HTTP: identifies itself, honours robots.txt, rate-limits per host, retries."""
from __future__ import annotations
import time, threading, urllib.robotparser
from urllib.parse import urlparse
import requests

import os
CONTACT = os.environ.get("HKIPO_CONTACT", "+https://hk-ipo-calc.pages.dev/; ztz1024666@gmail.com")
DEFAULT_UA = f"hk-ipo-fee-mcp/0.1 (MCP server; {CONTACT})"
WIKIMEDIA_UA = f"hk-ipo-fee-mcp/0.1 (HK IPO open-data MCP server; {CONTACT}) python-requests"

class RobotsDisallowed(Exception):
    pass

class PoliteSession:
    def __init__(self, user_agent: str = DEFAULT_UA, min_interval: float = 1.0,
                 timeout: float = 30, retries: int = 3, respect_robots: bool = True):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = user_agent
        self.ua = user_agent
        self.min_interval = min_interval
        self.timeout, self.retries, self.respect_robots = timeout, retries, respect_robots
        self._last: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._lock = threading.Lock()

    def _robots_ok(self, url: str) -> bool:
        p = urlparse(url); base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.s.get(base + "/robots.txt", timeout=self.timeout)
                if r.status_code == 200 and "html" not in r.headers.get("content-type", ""):
                    rp.parse(r.text.splitlines())
                else:
                    rp = None  # no robots.txt => no robots restrictions
            except requests.RequestException:
                rp = None
            self._robots[base] = rp
        rp = self._robots[base]
        return True if rp is None else rp.can_fetch(self.ua, url)

    def _wait(self, host: str):
        with self._lock:
            dt = time.monotonic() - self._last.get(host, 0)
            if dt < self.min_interval:
                time.sleep(self.min_interval - dt)
            self._last[host] = time.monotonic()

    def get(self, url: str, **kw) -> requests.Response:
        if self.respect_robots and not self._robots_ok(url):
            raise RobotsDisallowed(url)
        host = urlparse(url).netloc
        err = None
        for attempt in range(self.retries):
            self._wait(host)
            try:
                r = self.s.get(url, timeout=self.timeout, **kw)
                if r.status_code in (429, 500, 502, 503, 504):
                    time.sleep(float(r.headers.get("Retry-After", 2 ** (attempt + 1))))
                    err = requests.HTTPError(f"{r.status_code} for {url}"); continue
                r.raise_for_status()
                return r
            except requests.RequestException as e:
                err = e; time.sleep(2 ** attempt)
        raise err
