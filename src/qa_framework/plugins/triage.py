"""Triage failed tests with the configured AI model (ADR 0008). Loaded by ``tests/conftest.py``.

On a failure, the page is still open (fixtures tear down after the report is made), so the hook can take
Playwright's ARIA snapshot of what the page showed at that moment. The verdict goes to:
- the pytest output, as an "AI triage" section of the failure;
- the JUnit file, as the ``ai_triage`` property, which the CI job summary reads.
The test result itself never changes.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from playwright.sync_api import Page

from qa_framework.ai.adapters import load_client
from qa_framework.ai.port import LLMClient
from qa_framework.ai.triage import Evidence, triage
from qa_framework.config import get_settings

_CLIENT = pytest.StashKey[LLMClient | None]()
_USED = pytest.StashKey[int]()


def pytest_configure(config: pytest.Config) -> None:
    # Fails at start-up on a misconfigured provider, not on the first failure.
    config.stash[_CLIENT] = load_client(get_settings())
    config.stash[_USED] = 0


def pytest_report_header(config: pytest.Config) -> str:
    settings = get_settings()
    if config.stash[_CLIENT] is None:
        return "ai-triage: off (AI_PROVIDER unset)"
    return f"ai-triage: {settings.ai_provider}, at most {settings.ai_max_triages} per run"


def _evidence(item: pytest.Item, report: pytest.TestReport) -> Evidence:
    page = next((value for value in item.funcargs.values() if isinstance(value, Page)), None)
    url = snapshot = None
    if page is not None and not page.is_closed():
        url = page.url
        try:
            snapshot = page.locator("body").aria_snapshot(timeout=5_000)
        except Exception as error:  # noqa: BLE001 - evidence is best effort; the error itself is still sent
            snapshot = f"(no snapshot: {type(error).__name__})"
    return Evidence(test_id=item.nodeid, error=report.longreprtext, url=url, aria_snapshot=snapshot)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo) -> Iterator[None]:
    report: pytest.TestReport = yield
    client = item.config.stash[_CLIENT]
    # Only real failures of the test body: not set-up errors, not expected failures (xfail).
    if client is None or report.when != "call" or not report.failed:
        return report
    if item.config.stash[_USED] >= get_settings().ai_max_triages:
        report.sections.append(("AI triage", "skipped: AI_MAX_TRIAGES reached for this run"))
        return report
    item.config.stash[_USED] += 1
    try:
        verdict = triage(client, _evidence(item, report))
    except Exception as error:  # noqa: BLE001 - AI is advice: never let it break or change the run
        report.sections.append(("AI triage", f"no AI result ({type(error).__name__}: {error})"))
        return report
    report.sections.append(("AI triage", str(verdict)))
    # The JUnit writer takes properties from the teardown report, which copies them from the item.
    item.user_properties.append(("ai_triage", verdict.model_dump_json()))
    return report
