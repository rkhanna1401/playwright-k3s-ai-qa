"""Test data factories.

Every test creates its own data, so tests never depend on each other or on run order, and shards running in
parallel never collide. Values are random per run: no fixed accounts, nothing secret in the repository.
"""

from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass, field

# Reserved test TLD (RFC 2606): these addresses can never reach a real mailbox.
EMAIL_DOMAIN = "example.test"


@dataclass(frozen=True)
class UserData:
    email: str
    password: str = field(repr=False)  # kept out of logs and assertion messages
    security_question_id: int = 1
    security_answer: str = field(default="qa-answer", repr=False)


def new_user(prefix: str = "qa") -> UserData:
    """A unique customer that does not exist yet. Register it with ``JuiceShopApi.register``."""
    return UserData(
        email=f"{prefix}.{uuid.uuid4().hex[:12]}@{EMAIL_DOMAIN}",
        # Mixed classes so it passes any password rule the app enforces.
        password=f"Qa1!{secrets.token_urlsafe(12)}",
    )


@dataclass(frozen=True)
class AddressData:
    full_name: str = "QA Customer"
    mobile: int = 5550100100
    zip_code: str = "10001"
    street: str = "1 Test Street"
    city: str = "Testville"
    state: str = "TS"
    country: str = "Testland"


@dataclass(frozen=True)
class CardData:
    holder: str = "QA Customer"
    # The industry-standard public test number: it can never charge anyone. Juice Shop takes no payment.
    number: str = field(default="4111111111111111", repr=False)
    exp_month: int = 12
    exp_year: int = 2090

    @property
    def last4(self) -> str:
        return self.number[-4:]


def new_address() -> AddressData:
    """A delivery address with a unique name, so a test can pick *its* row in any list."""
    return AddressData(full_name=f"QA Customer {uuid.uuid4().hex[:6]}")


def new_card() -> CardData:
    return CardData()
