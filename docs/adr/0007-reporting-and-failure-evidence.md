# 0007. Allure report with Playwright trace, video and screenshot on failure

- Status: Accepted
- Date: 2026-12-18

## Context

A failed UI test is only actionable if it carries evidence. Playwright can record a trace (DOM snapshot per
action, network, console, source) that opens in `playwright show-trace` or trace.playwright.dev.

## Decision

- pytest-playwright runs with `--tracing retain-on-failure --video retain-on-failure --screenshot only-on-failure`,
  so passing tests store nothing.
- **Allure** (`allure-pytest`) is the report. A hook attaches trace, video, screenshot and the AI triage result
  (ADR 0008) to each failed test.
- CI uploads the Allure HTML report and raw artifacts and writes a Markdown summary to the job summary.

## Consequences

- A failure can be debugged from its trace without re-running the test.
- Shards write to separate folders (`artifacts/cluster/<run id>/shard-<i>/`); their Allure results are merged
  before the report is built.
- The Allure command-line tool (Java-based) is needed in CI only.
