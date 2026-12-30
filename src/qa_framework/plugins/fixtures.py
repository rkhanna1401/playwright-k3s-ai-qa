"""Framework fixtures, loaded as a pytest plugin by ``tests/conftest.py``.

pytest-playwright already owns the browser lifecycle (playwright -> browser -> context -> page), tracing,
video and screenshots. This plugin does not replace any of that; it overrides a few of its documented
extension fixtures so the same tests run on a workstation and in the cluster (ADR 0004):

    --base-url, --browser    filled from BASE_URL and BROWSER unless given on the command line
    browser_type_launch_args HEADLESS from settings
    browser_context_args     base URL, locale, banners dismissed

Load it with ``pytest_plugins`` in a conftest.py, not with ``-p``: ``-p`` registers it before
pytest-playwright, whose same-named fixtures would then win and silently drop these overrides.

It also adds the domain fixtures tests use: ``juice_shop`` (API), ``user``, ``user_session``,
``logged_in_page``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import pytest
from playwright.sync_api import APIRequestContext, BrowserContext, Page, Playwright, expect

from qa_framework.api.juice_shop import JuiceShopApi, Session
from qa_framework.browser.session import clean_storage_state, log_in
from qa_framework.config import Settings, get_settings
from qa_framework.data import UserData, new_user
from qa_framework.readiness import wait_until_ready

# --- settings and environment ----------------------------------------------------------------------


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session", autouse=True)
def app_ready(settings: Settings, base_url: str) -> str:
    """Block the session until the app answers (ADR 0005): environment problems fail fast and once,
    instead of as many unrelated test failures."""
    return wait_until_ready(base_url, timeout_s=settings.app_ready_timeout_s)


def pytest_configure(config: pytest.Config) -> None:
    """Feed BASE_URL and BROWSER into pytest-playwright's own options.

    pytest-playwright reads ``--base-url`` for its ``base_url`` fixture (registered after this plugin, so a
    fixture override here would lose) and ``--browser`` in its ``pytest_generate_tests`` hook (before any
    fixture runs). Filling the options is the supported route, and both flags on the command line still
    win. Every ``page.goto('/#/...')`` and API path is then relative to the app under test.
    """
    settings = get_settings()
    if not getattr(config.option, "base_url", None):
        config.option.base_url = settings.base_url.rstrip("/")
    if not getattr(config.option, "browser", None):
        config.option.browser = [settings.browser.value]
    expect.set_options(timeout=settings.expect_timeout_ms)


def pytest_report_header(config: pytest.Config) -> list[str]:
    s = get_settings()
    return [f"qa-framework: run_mode={s.run_mode} browser={s.browser} base_url={s.base_url}"]


# --- pytest-playwright extension points -----------------------------------------------------------


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict[str, Any], settings: Settings) -> dict[str, Any]:
    # --headed on the command line still wins: pytest-playwright already set headless=False for it.
    return {"headless": settings.headless, **browser_type_launch_args}


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any], base_url: str) -> dict[str, Any]:
    return {
        **browser_context_args,
        "base_url": base_url,
        "locale": "en-US",
        "storage_state": clean_storage_state(base_url),
    }


# --- domain fixtures ------------------------------------------------------------------------------


@pytest.fixture(scope="session")
def api_request(playwright: Playwright, base_url: str) -> Iterator[APIRequestContext]:
    context = playwright.request.new_context(base_url=base_url)
    yield context
    context.dispose()


@pytest.fixture(scope="session")
def juice_shop(api_request: APIRequestContext) -> JuiceShopApi:
    return JuiceShopApi(api_request)


@pytest.fixture
def user(juice_shop: JuiceShopApi) -> UserData:
    """A customer registered just for this test."""
    data = new_user()
    juice_shop.register(data)
    return data


@pytest.fixture
def user_session(juice_shop: JuiceShopApi, user: UserData) -> Session:
    """``user``, logged in through the API."""
    return juice_shop.login(user)


@pytest.fixture
def logged_in_context(
    new_context: Callable[..., BrowserContext], user_session: Session, base_url: str
) -> BrowserContext:
    """A browser context already logged in as ``user_session``: no login form, about 2 s saved per test.
    Only tests of the login page itself should use the form."""
    context = new_context()
    log_in(context, user_session, base_url)
    return context


@pytest.fixture
def logged_in_page(logged_in_context: BrowserContext) -> Page:
    return logged_in_context.new_page()


# --- engine pairing and mobile web emulation ----------------------------------------------------------

# One phone per mobile engine, with the engine its Playwright device profile names: iPhone -> WebKit
# (Safari), Pixel -> Chromium (Chrome). Firefox has no mobile mode.
PHONES = {"iPhone 15": "webkit", "Pixel 7": "chromium"}


def _cannot_run(item: pytest.Item) -> bool:
    params = getattr(getattr(item, "callspec", None), "params", {})
    browser = params.get("browser_name")
    if not browser:
        return False
    phone = params.get("phone_page")
    if phone and PHONES.get(phone) != browser:
        return True
    only = item.get_closest_marker("only_browser")
    return only is not None and browser not in only.args


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Drop browser pairings that cannot exist before any test runs, so reports are not filled with skips:
    a phone on another engine (an iPhone on Chromium; ``--browser chromium --browser webkit`` covers both
    phones), or a test marked ``only_browser`` (an engine-specific API such as Chromium's CDP)."""
    keep, drop = [], []
    for item in items:
        (drop if _cannot_run(item) else keep).append(item)
    if drop:
        items[:] = keep
        config.hook.pytest_deselected(items=drop)


@pytest.fixture
def phone_page(
    request: pytest.FixtureRequest,
    playwright: Playwright,
    browser_name: str,
    browser_context_args: dict[str, Any],
    new_context: Callable[..., BrowserContext],
) -> Page:
    """A page emulating the phone given as this fixture's parameter: screen size, pixel density, touch,
    mobile user agent. Use with ``@pytest.mark.parametrize("phone_page", PHONES, indirect=True)``."""
    device = dict(playwright.devices[request.param])
    engine = device.pop("default_browser_type")
    # Guards PHONES against a profile change in a future Playwright release.
    assert engine == PHONES[request.param] == browser_name, (request.param, engine, browser_name)
    # Settings already given for every context (e.g. --device on the command line) keep their value.
    device = {key: value for key, value in device.items() if key not in browser_context_args}
    return new_context(**device).new_page()
