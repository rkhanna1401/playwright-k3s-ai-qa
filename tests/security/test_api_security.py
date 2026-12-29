"""Security checks over HTTP: authentication, access control, injection, CORS.

Each test asserts the secure behaviour. Known Juice Shop flaws are ``known_flaw`` (strict xfail), so the
suite records the security posture and turns red when a control breaks or a flaw is fixed.
Raw requests go through Playwright's APIRequestContext: the same tool as the UI tests, no extra HTTP client.
"""

import pytest
from playwright.sync_api import APIRequestContext

from qa_framework.api.juice_shop import JuiceShopApi
from qa_framework.data import new_user
from qa_framework.security import SQLI_LOGIN_BYPASS, UNTRUSTED_ORIGIN, known_flaw

pytestmark = pytest.mark.security


@pytest.mark.parametrize("path", ["/rest/basket/1", "/api/Cards", "/api/Addresss", "/api/Users"])
def test_customer_data_requires_authentication(api_request: APIRequestContext, path: str) -> None:
    response = api_request.get(path)

    assert response.status == 401, f"{path} answered {response.status} without a token"


@known_flaw("Injection", "the login query concatenates the email, so a quote ends it early.")
def test_login_rejects_sql_injection(api_request: APIRequestContext) -> None:
    response = api_request.post("/rest/user/login", data={"email": SQLI_LOGIN_BYPASS, "password": "x"})

    body = response.json() if response.ok else {}
    logged_in_as = body.get("authentication", {}).get("umail")
    assert response.status == 401, f"SQL injection logged in as {logged_in_as}"


@known_flaw("Broken Access Control", "a basket is served by its id to any logged-in customer (IDOR).")
def test_customer_cannot_read_another_customers_basket(
    api_request: APIRequestContext, juice_shop: JuiceShopApi
) -> None:
    owner, other = new_user(), new_user()
    juice_shop.register(owner)
    juice_shop.register(other)
    owner_session, other_session = juice_shop.login(owner), juice_shop.login(other)

    # `other` asks for the owner's basket by changing the id in the URL.
    response = api_request.get(f"/rest/basket/{owner_session.basket_id}", headers=other_session.headers)

    assert response.status in (401, 403), f"another customer's basket was served ({response.status})"


@known_flaw("Security Misconfiguration", "the API sends Access-Control-Allow-Origin: * to every origin.")
def test_api_does_not_trust_any_origin(api_request: APIRequestContext) -> None:
    response = api_request.get("/rest/products/search?q=", headers={"Origin": UNTRUSTED_ORIGIN})

    allowed = response.headers.get("access-control-allow-origin")
    assert allowed not in ("*", UNTRUSTED_ORIGIN), f"cross-origin reads allowed for {allowed!r}"
