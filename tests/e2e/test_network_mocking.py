"""Network interception: control what the backend says, without touching the backend.

Playwright routes requests inside the browser context, so each test gets its own fake backend responses with
no proxy, no stub server and no effect on other tests running in parallel. Selenium has no equivalent built in
(it needs BrowserMob/mitmproxy or CDP-only tricks). Three patterns:

    fulfil   replace a response completely   -> deterministic UI, independent of database content
    modify   fetch the real one, change it   -> edge-case data the database does not contain
    fail     return an error                 -> outage handling, which a real backend rarely lets you test
"""

import pytest
from playwright.sync_api import Page, Route, expect

from qa_framework.pages.search import PRODUCTS_API, SearchPage


def _product(product_id: int, name: str, price: float) -> dict:
    return {"id": product_id, "name": name, "description": "test data", "price": price,
            "deluxePrice": price, "image": "apple_juice.jpg"}  # fmt: skip


@pytest.mark.e2e
def test_catalogue_shows_exactly_what_the_api_returns(page: Page) -> None:
    catalogue = [_product(9001, "Mocked Mango Juice", 4.20), _product(9002, "Mocked Kiwi Juice", 2.50)]
    page.route(PRODUCTS_API, lambda route: route.fulfill(json={"status": "success", "data": catalogue}))

    shop = SearchPage(page).open()

    expect(shop.products).to_have_count(2)
    expect(shop.product("Mocked Mango Juice")).to_contain_text("4.2")
    expect(shop.product("Mocked Kiwi Juice")).to_contain_text("2.5")


@pytest.mark.e2e
def test_catalogue_handles_extreme_product_data(page: Page) -> None:
    """Real response, plus one product with data no seed contains: a very long name and a large price."""
    long_name = "Extra Large Family Pack " * 6

    def add_edge_case(route: Route) -> None:
        response = route.fetch()  # the real backend answer
        body = response.json()
        body["data"].insert(0, _product(9100, long_name.strip(), 99999.99))
        route.fulfill(response=response, json=body)

    page.route(PRODUCTS_API, add_edge_case)
    shop = SearchPage(page).open()

    edge_case = shop.product("Extra Large Family Pack")
    expect(edge_case).to_contain_text("99999.99")
    expect(edge_case.get_by_role("button", name="Add to Basket")).to_be_visible()
    # The real catalogue still renders around the injected product.
    expect(shop.product("Apple Juice (1000ml)")).to_be_visible()


@pytest.mark.e2e
@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="Known defect: a failing product API shows an empty shop with no error message. "
    "strict=True turns this red once it is fixed, so the marker cannot go stale; raises=AssertionError "
    "keeps a timeout or a broken test from counting as the expected failure.",
)
def test_catalogue_tells_the_customer_when_products_cannot_load(page: Page) -> None:
    with page.expect_response(PRODUCTS_API) as failed:
        page.route(PRODUCTS_API, lambda route: route.fulfill(status=500, json={"error": "unavailable"}))
        shop = SearchPage(page).open()
    assert failed.value.status == 500  # the outage really happened

    expect(shop.paging_status).to_contain_text("0 of 0")  # what the customer sees today: an empty shop
    expect(shop.error_message).to_be_visible()  # what they should see: fails today -> xfail
