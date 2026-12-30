"""Turn the evidence of one failed test into a short, checkable verdict (ADR 0008)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from qa_framework.ai.port import LLMClient

SYSTEM = """You triage failed browser tests of a web shop. You get the test's error with the failing line, the
page URL, and the page's accessibility (ARIA) snapshot taken at the moment of failure.
Decide the most likely category:
- test_bug: the test is wrong or outdated (for example a locator whose role or name the page does not have)
- product_bug: the app behaves wrongly (wrong data, error message, missing feature)
- environment: the app or network was unavailable or misconfigured
- flaky: timing or ordering; the same test would likely pass on a re-run
Base every statement on the evidence given; quote names from the snapshot exactly. Be brief."""

# Trimmed so one call stays small. An error keeps its start (the failing line and locator) and its end (the
# exception); Playwright's own errors can embed a long page snapshot in between.
_ERROR_HEAD, _ERROR_TAIL = 2_500, 1_500
_MAX_SNAPSHOT = 8_000
# Tokens that could appear in an error or a page: JWTs, bearer headers, token or password fields.
_SECRETS = [
    re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+"),
    re.compile(r"(?i)(bearer\s+)\S+"),
    re.compile(r"(?i)(\"?(?:token|password|authorization)\"?\s*[:=]\s*\"?)[^\s\",}]+"),
]


class Triage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["test_bug", "product_bug", "environment", "flaky"]
    summary: str = Field(description="One sentence: the most likely cause of the failure")
    evidence: list[str] = Field(description="Facts from the evidence that support the summary, quoted")
    suggested_action: str = Field(description="One concrete next step for the engineer")

    def __str__(self) -> str:
        facts = "".join(f"\n  - {fact}" for fact in self.evidence)
        return f"{self.category}: {self.summary}\nEvidence:{facts}\nSuggested action: {self.suggested_action}"


def _trim(text: str, head: int, tail: int) -> str:
    if len(text) <= head + tail:
        return text
    return f"{text[:head]}\n[... {len(text) - head - tail} characters cut ...]\n{text[-tail:]}"


def scrub(text: str) -> str:
    for pattern in _SECRETS:
        text = pattern.sub(lambda m: (m.group(1) if m.groups() else "") + "[removed]", text)
    return text


@dataclass(frozen=True)
class Evidence:
    test_id: str
    error: str
    url: str | None = None
    aria_snapshot: str | None = None

    def to_prompt(self) -> str:
        parts = [f"Test: {self.test_id}", f"Error:\n{_trim(self.error, _ERROR_HEAD, _ERROR_TAIL)}"]
        if self.url:
            parts.append(f"Page URL: {self.url}")
        if self.aria_snapshot:
            parts.append(f"ARIA snapshot at failure:\n{self.aria_snapshot[:_MAX_SNAPSHOT]}")
        return scrub("\n\n".join(parts))


def triage(client: LLMClient, evidence: Evidence) -> Triage:
    """Ask the model and validate its answer; raises ``LLMError`` or ``ValidationError`` on a bad answer."""
    answer = client.complete_json(SYSTEM, evidence.to_prompt(), Triage.model_json_schema())
    return Triage.model_validate_json(answer)
