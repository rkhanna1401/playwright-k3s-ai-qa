"""Checkout end to end, with accessibility gates on the pages a customer must get through.

Shows: API set-up + UI journey in one trace, a logged-in browser without the login form, page objects that
chain the journey, web-first assertions (no waits anywhere), and an axe-core scan run inside the same page.
"""

import pytest
from playwright.sync_api import Page, expect

from qa_framework import a11y
from qa_framework.api.juice_shop import JuiceShopApi, Session
from qa_framework.data import new_address, new_card
from qa_framework.pages.basket import BasketPage

# Rules each page violates today (axe rule ids). The check fails on anything new and on anything fixed,
# so this list can only shrink. See qa_framework/a11y.py for the policy.
KNOWN_A11Y_ISSUES = {
    "basket": {
        "aria-required-children",
        "button-name",
        "color-contrast",
        "label",
        "label-content-name-mismatch",
    },
    "order-confirmation": {"label", "label-content-name-mismatch", "link-in-text-block"},
}


@pytest.mark.e2e
def test_customer_buys_basket_and_checkout_pages_stay_accessible(
    juice_shop: JuiceShopApi, user_session: Session, logged_in_page: Page
) -> None:
    # Arrange through the API: only the journey under test goes through the UI.
    product = juice_shop.product_in_stock(quantity=2)
    juice_shop.add_to_basket(user_session, product.id, quantity=2)
    address = new_address()
    juice_shop.add_address(user_session, address)
    card = new_card()
    juice_shop.add_card(user_session, card)

    basket = BasketPage(logged_in_page).open()
    expect(basket.line(product.name)).to_contain_text("2")
    diff = a11y.compare(a11y.scan(logged_in_page, "basket"), KNOWN_A11Y_ISSUES["basket"])
    assert diff.clean, f"basket accessibility changed:\n{diff}"

    summary = basket.checkout().choose(address.full_name).choose("Standard Delivery").choose_card(card.last4)
    expect(summary.total).to_contain_text(f"{product.price * 2:.2f}")

    confirmation = summary.place_order()
    expect(confirmation.heading).to_be_visible()
    expect(confirmation.line(product.name)).to_be_visible()
    diff = a11y.compare(
        a11y.scan(logged_in_page, "order confirmation"), KNOWN_A11Y_ISSUES["order-confirmation"]
    )
    assert diff.clean, f"order confirmation accessibility changed:\n{diff}"

    # The UI said "thank you"; the backend must agree: the order emptied the basket.
    assert juice_shop.basket(user_session) == []
