"""Accessibility scans with axe-core, run inside the page Playwright already drives.

Policy: a baseline ratchet. Each test lists the axe rules a page is *known* to violate today. The check
fails when a page violates a rule that is not in the list (a regression) and also when a listed rule no
longer fires (a fix: shrink the list). So the baseline can only get smaller, and nothing new slips in.
Zero-violation gates on an app with existing debt stay red forever and get ignored; this one stays honest.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import allure
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page

# WCAG 2.0, 2.1 and 2.2 level A and AA: the common legal and contractual target.
WCAG_AA_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]

_axe = Axe()


@dataclass(frozen=True)
class Violation:
    rule: str
    impact: str
    help: str
    targets: tuple[str, ...]

    def __str__(self) -> str:
        where = f"{len(self.targets)} element(s), e.g. {self.targets[0]}"
        return f"[{self.impact}] {self.rule}: {self.help} ({where})"


@dataclass(frozen=True)
class BaselineDiff:
    new: list[Violation]  # violated now, not in the baseline: regressions
    fixed: set[str]  # in the baseline, no longer violated: remove from the baseline

    @property
    def clean(self) -> bool:
        return not self.new and not self.fixed

    def __str__(self) -> str:
        lines = [f"new violation  {v}" for v in self.new]
        lines += [f"fixed, remove from baseline: {rule}" for rule in sorted(self.fixed)]
        return "\n".join(lines) or "matches baseline"


def scan(page: Page, name: str) -> list[Violation]:
    """Run axe on the current page and attach the full result to the Allure report."""
    options = {"resultTypes": ["violations"], "runOnly": {"type": "tag", "values": WCAG_AA_TAGS}}
    raw = _axe.run(page, options=options).response["violations"]
    allure.attach(json.dumps(raw, indent=2), name=f"axe {name}", attachment_type=allure.attachment_type.JSON)
    return [
        Violation(
            rule=v["id"],
            impact=v.get("impact") or "unknown",
            help=v["help"],
            targets=tuple(str(n["target"][0]) for n in v["nodes"]),
        )
        for v in raw
    ]


def compare(violations: list[Violation], baseline: set[str]) -> BaselineDiff:
    found = {v.rule for v in violations}
    return BaselineDiff(new=[v for v in violations if v.rule not in baseline], fixed=baseline - found)
