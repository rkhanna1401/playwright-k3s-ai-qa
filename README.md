# Playwright on k3s, with AI triage and MCP

A small, deliberately focused test framework: **Playwright + Python + pytest**, running as sharded Jobs on a
**k3s** cluster, testing **OWASP Juice Shop** deployed in the same cluster, with an **LLM** triaging failures
and an **MCP** server that lets AI agents drive the framework from **GitHub Actions**.

> Status: scaffolding. ADRs, structure and environment are in place; tests, Helm chart and workflows come next.

## Architecture

Full set of diagrams (PNG and PDF): [docs/architecture](docs/architecture/README.md).

![System architecture](docs/architecture/png/01-system-architecture.png)


```
GitHub Actions (ubuntu-latest)            or        any host with Docker
 └─ k3d → k3s cluster, namespace qa
     ├─ OWASP Juice Shop          Deployment + ClusterIP Service       (ADR 0005)
     ├─ Test runner               Indexed Job, N pods = N shards       (ADR 0004)
     │    image FROM mcr.microsoft.com/playwright/python:v1.66.0-noble
     ├─ Browser server (optional) playwright run-server + HPA          (ADR 0004)
     └─ artifacts → node folder → docker cp → Allure + traces + AI triage (ADR 0007, 0008)
 Agent workflow: coding-agent action + Playwright MCP + qa-mcp        (ADR 0009)
```

## What it shows

| Area | How |
| --- | --- |
| Playwright vs Selenium | Auto-wait, context isolation, API login reuse, network mocking, traces, WebKit on Linux ([ADR 0002](docs/adr/0002-playwright-python-over-selenium-java.md)) |
| Kubernetes | k3s via k3d, Helm, Indexed Job sharding, optional remote browser server |
| Testing types | Functional, API, mobile web, accessibility, security, performance |
| AI | Evidence-first failure triage and suggest-only locator healing; any LLM provider through one adapter port ([ADR 0008](docs/adr/0008-ai-failure-triage-and-locator-suggestions.md), [ADR 0012](docs/adr/0012-model-selection-for-ai-features.md)) |
| MCP | Own `qa-mcp` server + Playwright MCP used by an agent in CI |
| DevOps | GitHub Actions with an ephemeral cluster, Trivy image scan, artifacts, job summary |

## Quick start (local)

```bash
uv sync --all-groups --all-extras
uv run playwright install
cp .env.example .env
uv run pytest --collect-only -q
```

Requires Python 3.12 (uv installs it), and for the cluster: Docker, k3d, kubectl, Helm.

Run the suite inside the cluster as a sharded Kubernetes Job (results land in `artifacts/cluster/<run id>/`):

```bash
k3d cluster create --config deploy/k3d/cluster.yaml
helm upgrade --install qa deploy/helm/qa-stack -n qa --create-namespace --wait
uv run python scripts/run_in_cluster.py --shards 2 -- -m e2e
```

## Decisions

See [docs/adr](docs/adr/README.md). Diagrams: [docs/architecture](docs/architecture/README.md).

## Honest limits

- Playwright tests mobile **web** through emulation; native apps still need Appium.
- WebKit is the Safari engine, not branded Safari.
- Python Playwright has no built-in visual snapshots or `--shard`; sharding is a small plugin here.
- No Grid-style session queue, so scaling is set per run (number of shards), not queue-driven.
