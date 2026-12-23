# Architecture Decision Records

Short records of the decisions that shape this framework, in the [MADR](https://adr.github.io/madr/) style.
Each one states the context, the decision, the options considered and the consequences.
A decision is never edited after it is accepted: a new ADR supersedes it.

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-playwright-python-over-selenium-java.md) | Playwright with Python and pytest instead of Selenium with Java | Accepted |
| [0003](0003-k3s-via-k3d-as-kubernetes-target.md) | k3s (through k3d) as the Kubernetes target, EKS optional | Accepted |
| [0004](0004-test-execution-model-on-kubernetes.md) | Run tests as sharded Kubernetes Jobs; browser-server mode optional | Accepted |
| [0005](0005-app-under-test-owasp-juice-shop.md) | OWASP Juice Shop as the in-cluster app under test | Accepted |
| [0006](0006-configuration-and-secrets.md) | One run-mode switch, typed settings, no secrets in the repo | Accepted |
| [0007](0007-reporting-and-failure-evidence.md) | Allure report with Playwright trace, video and screenshot on failure | Accepted |
| [0008](0008-ai-failure-triage-and-locator-suggestions.md) | Provider-neutral AI failure triage and suggest-only locator healing | Accepted (model tiers: see 0012) |
| [0009](0009-mcp-servers-and-agentic-ci.md) | Own MCP server plus Playwright MCP, used by a coding agent in GitHub Actions | Accepted |
| [0010](0010-ci-cd-on-github-actions.md) | CI/CD on GitHub Actions against an ephemeral k3s cluster | Accepted |
| [0011](0011-python-toolchain-and-dependency-management.md) | Python 3.12, uv and pinned dependencies | Accepted |
| [0012](0012-model-selection-for-ai-features.md) | Small model tier for in-framework AI; larger tier only for the agent workflow | Accepted |

New ADR: copy [template.md](template.md), take the next number, add it to this table.
