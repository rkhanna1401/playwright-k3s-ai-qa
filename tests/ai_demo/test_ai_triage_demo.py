"""A test that fails on purpose, to show AI failure triage (ADR 0008).

The story: the shop renamed its button from "Add to Cart" to "Add to Basket", and this test was not updated.
On failure the triage hook sends the error and Playwright's ARIA snapshot of the page to the configured
model, which should name the cause (a stale locator) and the fix (the button's new name).

Excluded from normal runs; run it with ``uv run pytest -m ai_demo`` (and AI_PROVIDER set).
"""

import pytest
from playwright.sync_api import Page, expect

from qa_framework.pages.search import SearchPage

pytestmark = pytest.mark.ai_demo


def test_customer_can_add_a_product_to_the_cart(page: Page) -> None:
    shop = SearchPage(page).open()

    add_to_cart = shop.product("Apple Juice (1000ml)").get_by_role("button", name="Add to Cart")
    expect(add_to_cart).to_be_visible(timeout=5_000)
