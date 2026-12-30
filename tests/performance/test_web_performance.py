"""Front-end performance of the shop page: how fast the main content appears, also on a slow phone network.

Timings depend on the machine, so budgets are loose and come from settings (PERF_*), which CI can raise
without a code change (ADR 0012).
"""

import time

import pytest
from playwright.sync_api import Browser, Page, expect

from qa_framework.config import Settings
from qa_framework.pages.search import SearchPage
from qa_framework.performance import SLOW_4G, emulated_network, observe_lcp, read_lcp_ms

pytestmark = pytest.mark.performance


def open_shop(page: Page, timeout_ms: float | None = None) -> None:
    expect(SearchPage(page).open().products).not_to_have_count(0, timeout=timeout_ms)


@pytest.fixture(scope="session")
def warmed_up_browser(browser: Browser, browser_context_args: dict) -> Browser:
    """Load the shop once per engine, in a context of its own, before any timing. An engine's first page pays
    for starting its content process (measured: Firefox's first LCP ~4.3 s, then ~2.5 s): browser start-up,
    not the app. The measured page still gets a fresh context: a first visit with an empty cache."""
    context = browser.new_context(**browser_context_args)
    open_shop(context.new_page())
    context.close()
    return browser


@pytest.mark.usefixtures("warmed_up_browser")
def test_shop_shows_its_main_content_within_budget(page: Page, settings: Settings) -> None:
    observe_lcp(page)
    open_shop(page)

    lcp_ms = read_lcp_ms(page)
    assert lcp_ms is not None, "this engine reported no Largest Contentful Paint"
    assert lcp_ms <= settings.perf_lcp_budget_ms, f"LCP {lcp_ms:.0f} ms > {settings.perf_lcp_budget_ms} ms"


# Network emulation goes through the Chrome DevTools Protocol, so other engines are deselected.
@pytest.mark.only_browser("chromium")
@pytest.mark.usefixtures("warmed_up_browser")
def test_shop_is_usable_on_a_slow_mobile_network(page: Page, settings: Settings) -> None:
    budget_ms = settings.perf_slow_network_budget_ms
    with emulated_network(page, SLOW_4G):
        started = time.perf_counter()
        # Timed from before navigation: goto itself waits for the load event, most of the time on Slow 4G.
        open_shop(page, timeout_ms=budget_ms)
        elapsed_ms = (time.perf_counter() - started) * 1000

    assert elapsed_ms <= budget_ms, f"products shown after {elapsed_ms:.0f} ms on Slow 4G > {budget_ms} ms"
