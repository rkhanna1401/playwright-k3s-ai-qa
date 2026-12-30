# 0007. Playwright trace, video and screenshot on failure; JUnit and the CI job summary as the report

- Status: Accepted
- Date: 2026-12-18

## Context

A failed UI test is only actionable if it carries evidence. Playwright can record a trace (DOM snapshot per
action, network, console, source) that opens in `playwright show-trace` or trace.playwright.dev. A separate
report server or HTML generator adds a tool to install and maintain without adding evidence.

## Decision

- pytest-playwright runs with `--tracing retain-on-failure --video retain-on-failure --screenshot only-on-failure`,
  so passing tests store nothing.
- Each shard writes JUnit XML. `scripts/run_in_cluster.py` turns the shards' JUnit files into the CI job
  summary: a results table, the failed tests and the AI triage of each failure (ADR 0008).
- CI uploads the JUnit files, traces, videos and screenshots as one workflow artifact.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| JUnit + job summary + Playwright traces | Nothing extra to install; the summary is on the run page; the trace is the richest evidence | No historical trends |
| Allure report | Rich HTML, history | Java command-line tool in CI; a second place to look |

## Consequences

- A failure can be debugged from its trace without re-running the test.
- Shards write to separate folders (`artifacts/cluster/<run id>/shard-<i>/`); the summary reads them all.
- Trends over many runs would need a report store, which is out of scope.
