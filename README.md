# Playwright on k3s, with AI failure triage

A small, focused example of three things working together:

- **Playwright + Python** tests across Chromium, Firefox and WebKit: functional, mobile, security, performance.
- **k3s (Kubernetes)**: the app and the tests run in the same cluster; the suite is a sharded Kubernetes Job,
  and CI creates a fresh cluster on every push.
- **AI**: when a test fails, a model reads the error and Playwright's snapshot of the page and says *why*:
  test bug, product bug, environment or flaky, with the evidence. Any provider, one small interface.
  It advises; it never changes a result.

The app under test is [OWASP Juice Shop](https://owasp.org/www-project-juice-shop/), deliberately vulnerable
and kept inside the cluster.

![System architecture](docs/architecture/png/01-system-architecture.png)

More diagrams (CI pipeline, test lifecycle with AI triage): [docs/architecture](docs/architecture/README.md).

## What the tests show

| Test | Playwright feature it shows |
| --- | --- |
| [Checkout](tests/e2e/test_checkout.py) | Log in through the API, buy in the UI, one trace; accessibility scan with a baseline |
| [Network mocking](tests/e2e/test_network_mocking.py) | `page.route()` replaces the backend: exact data, extreme data, an outage |
| [Mobile](tests/mobile/test_responsive.py) | Real device profiles (iPhone on WebKit, Pixel on Chromium), touch, layout checks |
| [Security](tests/security/) | SQL injection, DOM XSS caught by a `dialog` listener, access control, headers; known flaws are strict expected failures named by OWASP category |
| [Performance](tests/performance/test_web_performance.py) | Largest Contentful Paint read in the browser; Slow 4G through Chromium's DevTools Protocol |
| [AI demo](tests/ai_demo/test_ai_triage_demo.py) | Fails on purpose (a button was renamed) to show the AI triage |

No sleeps, no explicit waits: every action auto-waits and every assertion retries.

## How AI triage works

1. A test fails. The page is still open, so a pytest hook takes Playwright's **ARIA snapshot** (what the page
   showed, as roles and names) together with the error and the failing line. Tokens are removed.
2. One call to the configured model, which must answer in a fixed JSON schema: `category`, `summary`,
   `evidence`, `suggested_action`.
3. The verdict appears under the failure in the pytest output, in the JUnit file, and in the CI job summary.

Providers plug in behind one method (`LLMClient.complete_json`): one adapter uses a provider's SDK, another
speaks the widely supported OpenAI-compatible HTTP API, which also covers local models. Without `AI_PROVIDER` the suite runs the same,
without AI. Details: [ADR 0008](docs/adr/0008-ai-failure-triage.md).

## Try it

Needs Docker, [k3d](https://k3d.io), kubectl, Helm and [uv](https://docs.astral.sh/uv/) (which installs
Python 3.12).

```bash
uv sync --all-groups --all-extras
uv run playwright install
k3d cluster create --config deploy/k3d/cluster.yaml
helm upgrade --install qa deploy/helm/qa-stack -n qa --create-namespace --wait
```

Run on your machine (keep the tunnel open in a second terminal):

```bash
./scripts/port-forward.sh           # or scripts/port-forward.ps1; Juice Shop on localhost:3000
uv run pytest -n 2 --browser chromium --browser webkit
```

Run inside the cluster as a sharded Job (results in `artifacts/cluster/<run id>/`):

```bash
uv run python scripts/run_in_cluster.py --shards 2
```

See the AI triage: copy `.env.example` to `.env`, set `AI_PROVIDER` (and `AI_API_KEY` or `AI_BASE_URL`), then

```bash
uv run pytest -m ai_demo
```

## CI

[ci.yml](.github/workflows/ci.yml) on every push: lint and chart checks, image build, Trivy scan, a fresh k3s
cluster with k3d, the sharded Job across three browsers, results and AI triage in the job summary, then the
cluster is deleted. Actions are pinned to commit SHAs. AI triage turns on when the repository has an
`AI_PROVIDER` variable (and an `AI_API_KEY` secret if needed).

## Decisions

Every choice has a short ADR with the options considered: [docs/adr](docs/adr/README.md).
For AI assistants working on this repo: [AGENTS.md](AGENTS.md) (with Playwright MCP set up in `.mcp.json`).

## Honest limits

- Mobile means mobile **web** through emulation; native apps need Appium.
- WebKit is the Safari engine, not branded Safari.
- Timing budgets are loose on purpose: shared runners are noisy, so only large slowdowns fail.
- Scaling is a number of shards per run, not queue-driven.
- AI triage sends page content to the configured endpoint; fine for this demo app, a real product would need
  approval or a self-hosted model behind the same interface.
