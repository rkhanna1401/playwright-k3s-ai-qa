"""Security checks that need a real browser: script injection and the headers that protect pages.

Playwright observes what the attack would do to a customer: a ``dialog`` listener records any alert the page
raises, in every engine. Selenium can only see an alert by switching to it, after the fact.
"""

import pytest
from playwright.sync_api import APIRequestContext, Dialog, Page, expect

from qa_framework.pages.search import SearchPage
from qa_framework.security import XSS_SEARCH_IFRAME, known_flaw

pytestmark = pytest.mark.security


@known_flaw("Injection", "the search term is rendered as HTML (DOM XSS), so injected script runs.")
def test_search_shows_a_script_payload_as_text(page: Page) -> None:
    alerts: list[str] = []

    def record(dialog: Dialog) -> None:
        alerts.append(dialog.message)
        dialog.dismiss()

    page.on("dialog", record)
    SearchPage(page).open(XSS_SEARCH_IFRAME)

    # Secure: the term is echoed as plain text. Vulnerable: it becomes a live iframe, never shown as text.
    shown_as_text = page.get_by_role("main").get_by_text(XSS_SEARCH_IFRAME)
    expect(shown_as_text, "the search term was rendered as HTML, not shown as text").to_be_visible()
    assert alerts == [], f"injected script ran: {alerts}"


def test_responses_forbid_mime_sniffing_and_framing(api_request: APIRequestContext) -> None:
    headers = api_request.get("/").headers

    # nosniff: the browser must not run a file as script just because it looks like one.
    assert headers.get("x-content-type-options") == "nosniff"
    # SAMEORIGIN: other sites cannot embed the shop in a frame to trick clicks (clickjacking).
    assert headers.get("x-frame-options", "").upper() in ("DENY", "SAMEORIGIN")


@known_flaw("Security Misconfiguration", "no Content-Security-Policy, the main browser defence against XSS.")
def test_pages_send_a_content_security_policy(api_request: APIRequestContext) -> None:
    headers = api_request.get("/").headers

    assert "content-security-policy" in headers, "no Content-Security-Policy header"
