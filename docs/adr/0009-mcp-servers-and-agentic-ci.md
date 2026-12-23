# 0009. Own MCP server plus Playwright MCP, used by a coding agent in GitHub Actions

- Status: Accepted
- Date: 2026-12-18

## Context

The Model Context Protocol (MCP) lets an AI agent call tools in a standard way, independent of which model or
agent product is used. Two capabilities are useful to a test framework: an agent operating a browser (explore a
flow, then write a test for it) and an agent operating the framework (run a marker, read failures, traces and
pod logs).

## Decision

- **`qa-mcp`** (`src/qa_mcp/`): an MCP server built on the official Python MCP SDK. Tools:
  `run_tests(marker)`, `list_failures()`, `get_trace_summary(test_id)`, `get_triage(test_id)`,
  `get_pod_logs(app)`. Transport: stdio, so any MCP client can start it.
- **Playwright MCP** (`@playwright/mcp`): browser control through accessibility snapshots.
- **`agent.yml` workflow**: an MCP-capable coding-agent GitHub Action, configured with both servers, against the
  k3s cluster created in the same job. The agent action, its model and its API key are workflow configuration
  (the action's own inputs, `AGENT_MODEL`, the `AI_API_KEY` secret); the MCP servers and `AGENTS.md` are the
  same for any agent. Triggers:
  - an issue or PR comment asking for a test (for example "write a test for the password-reset flow"): the
    agent explores the app, writes a test following `AGENTS.md`, runs it through `qa-mcp` and opens a PR;
  - manual dispatch on a failed build: the agent investigates with `qa-mcp` and comments its findings.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Own server + Playwright MCP + an off-the-shelf coding-agent action | Covers building and consuming MCP; agent works on a real cluster; agent product is replaceable | Requires an API key secret; agent runs cost money |
| Playwright MCP only | Less to build | Agent cannot run or read the framework's results |
| Custom agent loop | Full control | Re-implements what agent actions already provide |

## Consequences

- Agent changes arrive as PRs and are merged only after human review.
- The workflow accepts only trusted triggers (repository members) and caps agent turns.
- Because the tools are exposed over MCP and the conventions live in `AGENTS.md`, switching to another agent
  changes only the agent step of `agent.yml`.
