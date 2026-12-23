"""Checkout journey: address -> delivery -> payment -> summary -> confirmation.

Each step returns the next page object, so a test reads like the user's path through the shop. Rows are
picked by visible text (`.filter(has_text=...)`) and the radio inside them by role: Juice Shop's radios have
no accessible name of their own (an accessibility defect the axe scan also reports).
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page


def _row(page: Page, text: str) -> Locator:
    return page.get_by_role("row").filter(has_text=text)


class AddressSelectPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="Select an address")

    def choose(self, full_name: str) -> DeliveryMethodPage:
        _row(self.page, full_name).get_by_role("radio").check()
        self.page.get_by_role("button", name="Continue").click()
        return DeliveryMethodPage(self.page)


class DeliveryMethodPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="Choose a delivery speed")

    def choose(self, method: str) -> PaymentPage:
        _row(self.page, method).get_by_role("radio").check()
        # The app labels this "Continue" button with a wrong aria-label; role locators use what assistive
        # technology announces, so the test has to use it too.
        self.page.get_by_role("button", name="Proceed to delivery method selection").click()
        return PaymentPage(self.page)


class PaymentPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="My Payment Options")

    def choose_card(self, last4: str) -> OrderSummaryPage:
        _row(self.page, last4).get_by_role("radio").check()
        self.page.get_by_role("button", name="Proceed to review").click()
        return OrderSummaryPage(self.page)


class OrderSummaryPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.total = _row(page, "Total Price")

    def place_order(self) -> OrderConfirmationPage:
        self.page.get_by_role("button", name="Complete your purchase").click()
        return OrderConfirmationPage(self.page)


class OrderConfirmationPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading = page.get_by_role("heading", name="Thank you for your purchase!")
        self.track_orders = page.get_by_role("link", name="Track Orders")

    def line(self, product_name: str) -> Locator:
        return _row(self.page, product_name)
