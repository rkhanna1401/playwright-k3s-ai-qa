"""Wait until the app under test answers before the first test runs.

Why this exists: in the cluster, a freshly started test pod is briefly refused by the NetworkPolicy, and
Juice Shop itself may still be booting (ADR 0005). Without this wait the first tests of a shard would fail
for reasons that have nothing to do with the product. Polling is acceptable here because this is
infrastructure set-up, not a test step; tests themselves never poll (AGENTS.md).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

VERSION_PATH = "/rest/admin/application-version"


class AppNotReadyError(RuntimeError):
    """The app did not answer within the timeout: an environment problem, not a test failure."""


def wait_until_ready(base_url: str, timeout_s: float = 120, interval_s: float = 2) -> str:
    """Poll the app's version endpoint until it returns 200. Returns the reported version."""
    url = base_url.rstrip("/") + VERSION_PATH
    deadline = time.monotonic() + timeout_s
    last_error = "no attempt made"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as response:  # noqa: S310 (URL comes from settings)
                return str(json.load(response).get("version", "unknown"))
        except (urllib.error.URLError, ConnectionError, TimeoutError, ValueError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(interval_s)
    raise AppNotReadyError(f"{url} not ready after {timeout_s:.0f}s (last error: {last_error})")
