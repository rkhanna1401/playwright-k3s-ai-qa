"""Browser-context state: banner dismissal and logging in without the UI.

Playwright lets a context carry cookies, storage and init scripts *before the first page loads*. Selenium
can only set cookies for a domain after a page of that domain is open, which forces an extra navigation.
"""

from __future__ import annotations

import json
from typing import Any

from playwright.sync_api import BrowserContext

from qa_framework.api.juice_shop import Session

# Juice Shop remembers dismissed banners in these cookies. While its welcome dialog is open, Angular hides
# the rest of the page from the accessibility tree, so role-based locators would find nothing.
_BANNER_COOKIES = ("welcomebanner_status", "cookieconsent_status")


def banner_cookies(base_url: str) -> list[dict[str, Any]]:
    return [{"name": name, "value": "dismiss", "url": base_url} for name in _BANNER_COOKIES]


def clean_storage_state(base_url: str) -> dict[str, Any]:
    """Storage state for every new context: banners already dismissed."""
    cookies = [_as_cookie(c, base_url) for c in banner_cookies(base_url)]
    return {"cookies": cookies, "origins": []}


def log_in(context: BrowserContext, session: Session, base_url: str) -> None:
    """Make ``context`` logged in as ``session``, exactly as the app's own login does.

    The app keeps the session in three places: a ``token`` cookie, ``token`` in localStorage and the basket
    id in sessionStorage. sessionStorage is not part of Playwright's storage state, so an init script sets
    both storage values before any page script runs.
    """
    context.add_cookies([{"name": "token", "value": session.token, "url": base_url}])
    context.add_init_script(
        f"window.localStorage.setItem('token', {json.dumps(session.token)});"
        f"window.sessionStorage.setItem('bid', {json.dumps(str(session.basket_id))});"
    )


def _as_cookie(param: dict[str, Any], base_url: str) -> dict[str, Any]:
    # storage_state needs full cookies (domain/path) rather than the url shorthand add_cookies accepts.
    host = base_url.split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    return {
        "name": param["name"],
        "value": param["value"],
        "domain": host,
        "path": "/",
        "expires": -1,
        "httpOnly": False,
        "secure": False,
        "sameSite": "Lax",
    }
