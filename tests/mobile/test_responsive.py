"""Mobile web: the shop on phone screens, each phone on its own browser engine.

Playwright emulates a phone in one context option set: screen size, pixel density, touch, mobile user agent
and coarse pointer, so CSS media queries and touch handlers behave as on the device. Selenium needs a device
farm or Appium for the same check. This is mobile *web* emulation; native apps are out of scope.

Run both phones:  uv run pytest -m mobile --browser chromium --browser webkit
"""

import re

import pytest
from playwright.sync_api import Page, expect

from qa_framework.pages.navigation import LoginPage, Toolbar
from qa_framework.pages.search import SearchPage
from qa_framework.plugins.fixtures import PHONES

pytestmark = [pytest.mark.mobile, pytest.mark.parametrize("phone_page", PHONES, indirect=True)]


def test_phone_shows_products_in_one_column_without_sideways_scrolling(phone_page: Page) -> None:
    shop = SearchPage(phone_page).open()
    expect(shop.products.first).to_be_visible()

    # Layout is geometry, so it is measured once the products are rendered (web-first wait above).
    viewport_width = phone_page.viewport_size["width"]
    page_width = phone_page.evaluate("document.documentElement.scrollWidth")
    assert page_width <= viewport_width, f"page is {page_width}px wide on a {viewport_width}px screen"

    boxes = [shop.products.nth(i).bounding_box() for i in range(3)]
    assert all(box and box["x"] + box["width"] <= viewport_width for box in boxes), boxes
    # One column: same left edge, each card below the one before (a desktop grid shows 3 side by side).
    assert len({round(box["x"]) for box in boxes}) == 1, boxes
    assert boxes[0]["y"] < boxes[1]["y"] < boxes[2]["y"], boxes


def test_phone_customer_reaches_login_through_side_menu(phone_page: Page) -> None:
    SearchPage(phone_page).open()
    toolbar = Toolbar(phone_page)
    # The toolbar's account button is a wide-screen control; on a phone the side menu is the only way in,
    # so a broken side menu would lock phone customers out.
    expect(toolbar.account_button).to_be_hidden()

    side_menu = toolbar.open_side_menu(touch=True)
    side_menu.login_link.tap()

    login = LoginPage(phone_page)
    expect(phone_page).to_have_url(re.compile(r"#/login$"))
    expect(login.heading).to_be_visible()
    expect(login.email).to_be_visible()
