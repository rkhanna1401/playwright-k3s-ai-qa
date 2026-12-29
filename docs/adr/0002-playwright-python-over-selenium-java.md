# 0002. Playwright with Python and pytest instead of Selenium with Java

- Status: Accepted
- Date: 2026-12-18

## Context

A Selenium-based framework needs a lot of plumbing for capabilities a modern browser automation tool provides
natively: driver lifecycle management for parallel runs, explicit waits, CDP or BiDi code for network and
console access (CDP being Chromium-only), and custom listeners for failure evidence. The framework also has to
host AI and MCP components (ADR 0008, 0009), whose SDKs are Python-first.

## Decision

Use **Playwright for Python** with **pytest** and **pytest-playwright**.

| Concern | Selenium 4 + Java | Playwright + Python |
| --- | --- | --- |
| Waiting | Explicit `WebDriverWait` | Auto-wait on every action; web-first `expect` assertions that retry |
| Isolation | One browser per test; driver lifecycle managed by hand | New browser **context** per test in milliseconds; nothing shared |
| Login reuse | UI login per test or cookie injection | Log in once through the API, reuse `storage_state` |
| Network | CDP `NetworkInterceptor` (Chromium) or BiDi | `page.route()` mock/modify/abort, HAR record and replay, all engines |
| Console / events | CDP or BiDi listeners | `page.on("console")`, `page.on("request")`, all engines |
| Failure evidence | Custom screenshot listener | Trace (DOM snapshots, network, console, timeline) + video + screenshot |
| API testing | Separate library (e.g. RestAssured) | `APIRequestContext`, sharing cookies with the browser |
| Mobile web | Chrome device metrics via CDP | `devices[...]` presets with touch and mobile user agent on Chromium and WebKit (Firefox has no mobile mode); geolocation, permissions and offline emulation |
| Safari engine | Requires macOS | WebKit on Linux, so it runs in a Kubernetes pod |
| Locators | `By` / PageFactory | Role, label and text locators (`get_by_role`) |
| Drivers | Selenium Manager | Browsers pinned to the library version; no driver binaries |

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Playwright + Python + pytest | One language for tests, AI and MCP; pytest fixtures and plugins | No built-in visual snapshots or `--shard` (JS test runner only) |
| Playwright + TypeScript | Richest runner: sharding, visual comparison, UI mode | Second language for the AI and MCP components |
| Selenium 4 + Java | Mature, W3C standard, Grid | The plumbing listed above |

## Consequences

- A small sharding plugin is needed because Python has no `--shard` (ADR 0004).
- Visual regression is out of scope; if needed, use a pytest plugin or a small TypeScript suite.
- Mobile web tests pair each device profile with its real engine (iPhone with WebKit, Pixel with Chromium)
  and drop impossible pairs at collection; Firefox has no mobile mode.
- Documented limits: mobile web is emulated (native apps need Appium), WebKit is not branded Safari, and there
  is no Grid-style session queue for autoscaling.
