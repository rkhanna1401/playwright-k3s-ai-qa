"""Product catalogue (the shop's front page)."""

from __future__ import annotations

from urllib.parse import quote

from playwright.sync_api import Locator, Page

# The URL pattern the catalogue loads its products from; tests route it to mock the backend.
PRODUCTS_API = "**/rest/products/search*"


class SearchPage:
    PATH = "/#/search"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.products = page.get_by_role("main").get_by_role("article")
        # Angular Material's paginator announces "1 – 12 of 35" as a status region.
        self.paging_status = page.get_by_role("status")
        self.error_message = page.get_by_role("alert")

    def open(self, query: str | None = None) -> SearchPage:
        # The query is URL-encoded, as a browser would send a typed search term.
        self.page.goto(self.PATH if query is None else f"{self.PATH}?q={quote(query)}")
        return self

    def product(self, name: str) -> Locator:
        return self.products.filter(has_text=name)
