# AGENTS.md

Guide for AI coding assistants and for people new to this repo.

## What this project is

A small Playwright + Python test suite that runs on a k3s cluster, tests OWASP Juice Shop deployed in the same
cluster, and asks a pluggable AI model to triage its own failures. Every architectural choice has an ADR in
`docs/adr/`: read the index before changing structure.

## Layout

```
docs/adr/                 Architecture decisions (start here)
docs/architecture/        Diagrams as code (build.py → svg, png, architecture.pdf)
src/qa_framework/
  config.py               All settings, typed (RUN_MODE, BROWSER, BASE_URL, AI_*, PERF_*)  ADR 0006
  readiness.py            Waits for the app before the first test                         ADR 0005
  data.py                 Test-data factories (unique users per test)
  browser/                Context state: banners dismissed, API-session login
  pages/                  Page objects (role-based locators, no waits)
  api/                    API client built on Playwright APIRequestContext
  ai/                     Failure triage: LLMClient port, provider adapters                ADR 0008
  a11y.py                 Accessibility scans with a baseline
  security.py             Attack payloads, known_flaw marker                              ADR 0005
  performance.py          LCP and network emulation                                       ADR 0012
  plugins/fixtures.py     Fixtures and engine pairing                                     ADR 0004
  plugins/sharding.py     Splits tests across Indexed Job pods                            ADR 0004
  plugins/triage.py       Triages failed tests with the configured AI model               ADR 0008
tests/                    e2e/, mobile/, security/, performance/, ai_demo/
deploy/k3d/               k3d cluster definition                                          ADR 0003
deploy/helm/qa-stack/     Helm chart: Juice Shop and the test Job
docker/                   Test-runner image (FROM mcr.microsoft.com/playwright/python)
scripts/                  Port-forward, in-cluster run
.github/workflows/ci.yml  Lint, image scan, k3s cluster, sharded tests                    ADR 0010
```

## Commands

```bash
uv sync --all-groups --all-extras    # create .venv and install everything from uv.lock
uv run playwright install            # browsers (local mode only; the image already has them)
uv run ruff check . && uv run ruff format --check .
uv run pytest --collect-only -q      # fast check that everything imports
./scripts/port-forward.ps1           # local runs: keeps Juice Shop on localhost:3000 (or scripts/port-forward.sh)
uv run pytest -n 2                   # whole suite locally (the AI demo test is excluded by default)
uv run pytest -m ai_demo             # the test that fails on purpose, to see AI triage
uv run python scripts/run_in_cluster.py --shards 2 -- -m e2e   # in-cluster run: build, import, helm test, collect
```

## Conventions for writing tests

- Locators: `get_by_role`, `get_by_label`, `get_by_text`, `get_by_test_id`, in that order of preference.
  No XPath. No CSS unless there is no accessible alternative.
- Never use `time.sleep`, `wait_for_timeout` or manual polling. Use web-first assertions:
  `expect(locator).to_be_visible()`, `to_have_text`, `to_have_url`.
- One behaviour per test. Test data is created in the test (through the API) and never shared between tests.
- Log in through the API: use the `logged_in_page` fixture. Only tests of the login page fill in the form.
- Tests that buy something pick a product by live stock (`juice_shop.product_in_stock()`), never a fixed one.
- Locators must match exactly one element (Playwright strict mode); never use `.first` to silence it.
- Every test has exactly one marker from `pyproject.toml` (`e2e`, `mobile`, `security`, `performance`,
  `ai_demo`).
- No secrets, emails or passwords in code. Generate test users; read keys from settings.
- Page objects return data or other page objects; assertions live in tests.
- A known flaw of the app is marked `@known_flaw("<OWASP category>", "<what is wrong>")`, never a bare xfail.
  Any xfail must be `strict=True, raises=AssertionError`.
- Timing budgets are loose and in settings (`PERF_*`). A test that needs one engine's API is marked
  `@pytest.mark.only_browser("chromium")`; other engines are deselected.
- Mobile tests use the `phone_page` fixture over `PHONES`; run them with `--browser chromium --browser webkit`.

## Exploring the app with Playwright MCP

`.mcp.json` gives MCP clients a Playwright browser limited to `http://localhost:3000` (start the tunnel first).
Use it to read the accessibility tree before writing locators: call `browser_wait_for` for content to load,
then `browser_snapshot`, and use the roles and names it shows. Tests never call MCP; they use the framework.
If `clean_storage_state()` changes, regenerate the MCP state file:
`uv run python -c "import json; from qa_framework.browser.session import clean_storage_state as s; print(json.dumps(s('http://localhost:3000'), indent=2))" > .mcp/banners-dismissed.json`

## Rules for agents

- Changing architecture (run modes, deployment, AI behaviour, dependencies) means adding an ADR.
- Do not commit, push or open pull requests unless the human asks; never add co-author or "generated by"
  lines to commits, PRs or files.
- Add dependencies with `uv add`, never by editing the lock file.
- Keep AI code provider-neutral: framework code uses only the `LLMClient` port; a provider SDK is imported
  only inside its adapter in `qa_framework/ai/adapters/` and installed as an optional extra.
- Keep `playwright` pinned and in step with the Docker image tag (ADR 0011).
- Juice Shop is deliberately vulnerable: never expose it outside the cluster.
