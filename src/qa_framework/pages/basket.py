"""Basket page. Page objects expose locators and actions; assertions stay in tests (AGENTS.md)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from qa_framework.pages.checkout import AddressSelectPage


class BasketPage:
    PATH = "/#/basket"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name=re.compile(r"^Your Basket"))
        self.checkout_button = page.get_by_role("button", name="Checkout")

    def open(self) -> BasketPage:
        self.page.goto(self.PATH)
        return self

    def line(self, product_name: str) -> Locator:
        # A row, not a cell: the product image's alt text gives a second cell the same accessible name.
        return self.page.get_by_role("row").filter(has_text=product_name)

    def checkout(self) -> AddressSelectPage:
        # No wait needed: click() waits until the button is enabled (it is disabled while the basket loads).
        self.checkout_button.click()
        return AddressSelectPage(self.page)
