"""Juice Shop REST client built on Playwright's APIRequestContext.


Tests use it for set-up (create a user, fill a basket) and for API tests. Methods return typed models,
and any non-2xx response raises ``ApiError`` with the status and body, which is evidence for triage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse
from pydantic import BaseModel, ConfigDict

from qa_framework.data import AddressData, CardData, UserData


class ApiError(AssertionError):
    """A request the test relied on did not succeed."""

    def __init__(self, method: str, path: str, response: APIResponse) -> None:
        self.status = response.status
        self.body = response.text()[:500]
        super().__init__(f"{method} {path} -> {self.status}: {self.body}")


class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: int
    name: str
    price: float
    description: str = ""


class BasketLine(BaseModel):
    model_config = ConfigDict(extra="ignore")
    product_id: int
    name: str
    price: float
    quantity: int


@dataclass(frozen=True)
class Session:
    """A logged-in customer: what the API returns and what the browser needs to be logged in."""

    email: str
    token: str = field(repr=False)
    basket_id: int

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


class JuiceShopApi:
    def __init__(self, request: APIRequestContext) -> None:
        self._request = request

    # --- low level ---------------------------------------------------------------------------------
    def _call(self, method: str, path: str, **kwargs: Any) -> Any:
        response = self._request.fetch(path, method=method, **kwargs)
        if not response.ok:
            raise ApiError(method, path, response)
        return response.json()

    # --- health ------------------------------------------------------------------------------------
    def version(self) -> str:
        return self._call("GET", "/rest/admin/application-version")["version"]

    # --- users -------------------------------------------------------------------------------------
    def register(self, user: UserData) -> int:
        body = {
            "email": user.email,
            "password": user.password,
            "passwordRepeat": user.password,
            "securityQuestion": {"id": user.security_question_id},
            "securityAnswer": user.security_answer,
        }
        return self._call("POST", "/api/Users", data=body)["data"]["id"]

    def login(self, user: UserData) -> Session:
        auth = self._call("POST", "/rest/user/login", data={"email": user.email, "password": user.password})
        auth = auth["authentication"]
        return Session(email=user.email, token=auth["token"], basket_id=int(auth["bid"]))

    # --- catalogue ---------------------------------------------------------------------------------
    def search_products(self, query: str = "") -> list[Product]:
        data = self._call("GET", "/rest/products/search", params={"q": query})["data"]
        return [Product.model_validate(item) for item in data]

    def product_in_stock(self, quantity: int = 1) -> Product:
        """The product with the most stock that one customer may buy ``quantity`` of.

        Orders consume real inventory, so a test that always buys the same product empties it after enough
        runs. Choosing by live stock keeps tests independent of what earlier runs bought.
        """
        stock = self._call("GET", "/api/Quantitys")["data"]
        eligible = [
            q
            for q in stock
            if q["quantity"] >= quantity and (q["limitPerUser"] is None or q["limitPerUser"] >= quantity)
        ]
        if not eligible:
            raise LookupError(f"no product has {quantity} unit(s) in stock: reset the app")
        products = {p.id: p for p in self.search_products()}
        for q in sorted(eligible, key=lambda q: q["quantity"], reverse=True):
            if q["ProductId"] in products:
                return products[q["ProductId"]]
        raise LookupError("stock refers to no listed product")

    # --- basket ------------------------------------------------------------------------------------
    def add_to_basket(self, session: Session, product_id: int, quantity: int = 1) -> None:
        body = {"ProductId": product_id, "BasketId": str(session.basket_id), "quantity": quantity}
        self._call("POST", "/api/BasketItems/", data=body, headers=session.headers)

    def basket(self, session: Session) -> list[BasketLine]:
        data = self._call("GET", f"/rest/basket/{session.basket_id}", headers=session.headers)["data"]
        return [
            BasketLine(
                product_id=p["id"], name=p["name"], price=p["price"], quantity=p["BasketItem"]["quantity"]
            )
            for p in data.get("Products", [])
        ]

    # --- checkout set-up ---------------------------------------------------------------------------
    def add_address(self, session: Session, address: AddressData) -> int:
        body = {
            "fullName": address.full_name,
            "mobileNum": address.mobile,
            "zipCode": address.zip_code,
            "streetAddress": address.street,
            "city": address.city,
            "state": address.state,
            "country": address.country,
        }
        # The triple "s" is Juice Shop's real route name.
        return self._call("POST", "/api/Addresss", data=body, headers=session.headers)["data"]["id"]

    def add_card(self, session: Session, card: CardData) -> int:
        body = {
            "fullName": card.holder,
            "cardNum": int(card.number),
            "expMonth": card.exp_month,
            "expYear": card.exp_year,
        }
        return self._call("POST", "/api/Cards", data=body, headers=session.headers)["data"]["id"]
