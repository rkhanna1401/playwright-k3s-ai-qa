"""Browser performance: Largest Contentful Paint and network emulation.

LCP is read from the browser itself (``PerformanceObserver``), so it means what it means for a customer, not
how long a Python call took.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from playwright.sync_api import Page

# Records the latest LCP candidate as the page loads; ``buffered`` includes entries from before the observer.
_OBSERVE_LCP = """
(() => {
  window.__lcp = null;
  if (!(PerformanceObserver.supportedEntryTypes || []).includes("largest-contentful-paint")) return;
  new PerformanceObserver(list => {
    for (const entry of list.getEntries()) window.__lcp = entry.startTime;
  }).observe({ type: "largest-contentful-paint", buffered: true });
})();
"""

# Waits two animation frames, so the paint of what the test just saw has reached the observer.
_READ_LCP = """
() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(window.__lcp))))
"""

# Lighthouse's mobile "Slow 4G": 150 ms round trip, 1.6 Mbit/s down, 750 kbit/s up (throughput in bytes/s).
SLOW_4G = {"offline": False, "latency": 150, "downloadThroughput": 1.6e6 / 8, "uploadThroughput": 750e3 / 8}


def observe_lcp(page: Page) -> None:
    """Start recording before navigation: call it before ``goto``."""
    page.add_init_script(_OBSERVE_LCP)


def read_lcp_ms(page: Page) -> float | None:
    """LCP so far, or None if the engine does not report it. Read once the content under test is visible."""
    return page.evaluate(_READ_LCP)


@contextmanager
def emulated_network(page: Page, conditions: dict[str, float | bool]) -> Iterator[None]:
    """Throttle the page's network through the Chrome DevTools Protocol (Chromium only)."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", conditions)
    try:
        yield
    finally:
        cdp.detach()
