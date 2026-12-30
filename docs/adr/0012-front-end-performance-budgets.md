# 0012. Measure front-end performance in the browser, with loose timing budgets

- Status: Accepted
- Date: 2026-12-30

## Context

Timing assertions on shared CI runners and through a port-forward tunnel are noisy: the shop page measured
1.6 to 3.7 s for Largest Contentful Paint (LCP) across runs. A strict timing budget makes the suite flaky, and
a flaky check is soon ignored. Without any check, a large slowdown goes unnoticed until customers feel it.

## Decision

- Read LCP from the browser itself: a `PerformanceObserver` injected with `add_init_script` before
  navigation. The metric means what it means for a customer, not how long a Python call took.
- Test a slow phone network with Chromium's network emulation (Chrome DevTools Protocol, "Slow 4G"). Once the
  network is the bottleneck, the measurement is stable (5.5 to 5.6 s on every run). The test is marked
  `@pytest.mark.only_browser("chromium")`; other engines are deselected at collection, not skipped.
- Budgets are loose and in settings, because timings depend on the machine: `PERF_LCP_BUDGET_MS` (default 4 s,
  the edge of Google's "poor" rating) and `PERF_SLOW_NETWORK_BUDGET_MS` (default 8 s). An environment can
  raise them without a code change.
- Timed tests first load the shop once per engine in a throwaway context. An engine's first page pays for
  starting its content process (Firefox: about 4.3 s, then about 2.5 s), which is browser start-up, not the
  app. The measured page still gets a fresh context: a first visit with an empty cache.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Lighthouse | Complete audit, familiar scores | Chromium only, a Node toolchain beside Python, scores vary between runs |
| Strict timing budgets | Catch small slowdowns | Flaky on shared runners |
| Browser metrics in Playwright, loose budgets (chosen) | Same tool and fixtures as the functional tests; stable; seconds per run | Catches only large regressions; one lab page load, not field data |

## Consequences

- A large slowdown fails the run; small trends would need the numbers tracked over time.
- Load testing (many users against the API) is a separate concern and out of scope.
