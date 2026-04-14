"""HTTP client that always routes through local SOCKS5."""

from __future__ import annotations

import time
from urllib.parse import urlparse

SOCKS_PROXY_URLS = (
    "socks5h://127.0.0.1:9050",
    "socks5h://127.0.0.1:9150",
)
DEFAULT_TIMEOUT = 10


class NetworkClient:

    def __init__(self) -> None:
        self.proxy_candidates = SOCKS_PROXY_URLS
        self.last_request_info: dict[str, str | int | float] = {}

    def fetch(self, url: str) -> str:

        try:
            import requests
        except Exception as exc:  # pragma: no cover - depends on local environment
            raise RuntimeError(
                "The 'requests' dependency is unavailable or broken. "
                "Install a working copy of 'requests' with SOCKS support to use networking."
            ) from exc

        normalized_url = self._normalize_url(url)

        last_error: Exception | None = None
        for proxy_url in self.proxy_candidates:
            proxies = {
                "http": proxy_url,
                "https": proxy_url,
            }

            print(f"[network] Sending request to: {normalized_url} via {proxy_url}")
            started_at = time.perf_counter()

            try:
                response = requests.get(
                    normalized_url,
                    proxies=proxies,
                    timeout=DEFAULT_TIMEOUT,
                )
                response.raise_for_status()
                html = response.text
                elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
                self.last_request_info = {
                    "requested_url": normalized_url,
                    "proxy_used": proxy_url,
                    "response_size": len(html.encode("utf-8")),
                    "request_time_ms": elapsed_ms,
                }
                print(f"[network] Received response: {len(html.encode('utf-8'))} bytes")
                return html
            except requests.exceptions.ProxyError as exc:
                last_error = exc
                continue
            except requests.exceptions.ConnectionError as exc:
                last_error = exc
                continue

        raise RuntimeError(
            "Could not connect through a local SOCKS5 proxy. "
            "Lucid tried 127.0.0.1:9050 and 127.0.0.1:9150. "
            "Start Tor Browser or another SOCKS5 proxy and try again."
        ) from last_error

    def _normalize_url(self, url: str) -> str:

        parsed = urlparse(url)
        if parsed.scheme:
            return url
        return f"https://{url}"
