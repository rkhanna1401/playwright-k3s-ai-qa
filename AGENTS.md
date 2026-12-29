# AGENTS.md

Guide for AI coding agents (Claude Code, Codex, Copilot, Cursor and others) and for people new to this repo.

## What this project is

A small Playwright + Python test framework that runs on a k3s cluster, tests OWASP Juice Shop deployed in the
same cluster, triages its own failures with a pluggable LLM provider, and exposes itself to agents through an MCP server.
Every architectural choice has an ADR in `docs/adr/`: read the index before changing structure.

## Layout

```
docs/adr/                 Architecture decisions (start here)
docs/architecture/        Diagrams as code (build.py → svg, png, architecture.pdf)
src/qa_framework/
  config.py               All settings, typed (RUN_MODE, BROWSER, BASE_URL, AI_*)   ADR 0006
  readiness.py            Waits for the app before the first test                    ADR 0005
  security.py             Attack payloads, known_flaw marker                         ADR 0005
  data.py                 Test-data factories (unique users per test)
  browser/                Context state: banners dismissed, API-session login
  pages/                  Page objects (role-based locators, no waits)
  api/                    API clients built on Playwright APIRequestContext
  ai/                     Failure triage and locator suggestions (ports & adapters)  ADR 0008
  reporting/              Allure attachments, CI job summary                         ADR 0007
  plugins/fixtures.py     Fixtures; adapts pytest-playwright to RUN_MODE             ADR 0004
  plugins/sharding.py     Splits tests across Indexed Job pods                       ADR 0004
src/qa_mcp/               MCP server for agents                                      ADR 0009
tests/                    e2e/, api/, mobile/, security/, performance/
deploy/k3d/               k3d cluster definition                                     ADR 0003
deploy/helm/qa-stack/     Helm chart: Juice Shop, test Job, optional browser server
docker/                   Test-runner image (FROM mcr.microsoft.com/playwright/python)
.github/workflows/        ci.yml, agent.yml, eks.yml                                 ADR 0010
```

## Commands

```bash
uv sync --all-groups --all-extras    # create .venv and install everything from uv.lock
uv run playwright install            # browsers (local mode only; the image already has them)
uv run ruff check . && uv run ruff format --check .
uv run pytest --collect-only -q      # fast check that everything imports
./scripts/port-forward.ps1           # local runs: keeps Juice Shop on localhost:3000 (or scripts/port-forward.sh)
uv run pytest -m e2e -n 2            # run a marker locally; keep local parallelism low (tunnel), CI runs in-cluster
uv run pytest --shard-index 0 --shard-total 2
uv run python scripts/run_in_cluster.py --shards 2 -- -m e2e   # in-cluster run: build, import, helm test, collect
uv run python scripts/run_in_cluster.py --no-build             # reuse the image already in the cluster
```

## Conventions for writing tests

- Locators: `get_by_role`, `get_by_label`, `get_by_text`, `get_by_test_id`, in that order of preference.
  No XPath. No CSS unless there is no accessible alternative.
- Never use `time.sleep`, `wait_for_timeout` or manual polling. Use web-first assertions:
  `expect(locator).to_be_visible()`, `to_have_text`, `to_have_url`.
- One behaviour per test. Test data is created in the test (through the API) and never shared between tests.
- Log in through the API: use the `logged_in_page` fixture (or `user_session` for API tests). Only tests of
  the login page itself fill in the login form.
- Tests that buy or reserve something pick data by live state (`juice_shop.product_in_stock()`), never a
  fixed product: orders consume shared inventory.
- Locators must match exactly one element (Playwright strict mode). Scope them by role and name, or with
  `.filter(has_text=...)` on a row or list item; never fall back to `.first` to silence a strict-mode error.
- Every test has exactly one marker from `pyproject.toml` (`e2e`, `api`, `mobile`, `security`, `performance`).
- No secrets, emails or passwords in code. Generate test users; read keys from settings.
- Page objects return data or other page objects; assertions live in tests.
- Security tests assert the secure behaviour. A known flaw of the app is marked
  `@known_flaw("<OWASP category>", "<what is wrong>")` from `qa_framework.security`, never a bare xfail.
  Any xfail must be `strict=True, raises=AssertionError`.
- Mobile web tests use the `phone_page` fixture parametrized over `PHONES`; each phone runs only on its
  own engine (iPhone on WebKit, Pixel on Chromium), so run `--browser chromium --browser webkit`.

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
- Keep AI code provider-neutral: framework code uses only the `LLMClient` port; provider SDKs are imported
  only inside their adapter in `qa_framework/ai/adapters/` and installed as an optional extra.
- Keep `playwright` pinned and in step with the Docker image tag (ADR 0011).
- Juice Shop is deliberately vulnerable: never expose it outside the cluster.
