# 0009. Playwright MCP for exploring the app while writing tests

- Status: Accepted
- Date: 2026-12-18

## Context

Good locators come from the page's accessibility tree: the roles and names a user and a screen reader see.
The Model Context Protocol (MCP) lets any AI coding assistant call tools in a standard way. Playwright MCP
gives such an assistant a real browser it reads through accessibility snapshots, so locators it proposes match
the conventions in `AGENTS.md` instead of being guessed.

## Decision

- `.mcp.json` registers Playwright MCP as a project server for any MCP client. The package is pinned to an
  exact release, because an unpinned `npx` would run whatever is newest.
- It drives the installed Chrome (`--browser=chrome`). Each Playwright MCP release is built on a pre-release of
  the next Playwright version, so it cannot share the test runner's pinned browsers (ADR 0011).
- `--isolated` keeps the profile in memory. `--storage-state=.mcp/banners-dismissed.json` starts it from the
  same state as the tests; the `quality` CI job fails if that file drifts from `clean_storage_state()`.
- `--allowed-origins=http://localhost:3000` keeps the browser on the app under test. This is a guard rail, not
  a security boundary; the boundary remains that Juice Shop is reachable only through a local tunnel or inside
  the cluster (ADR 0005).
- Tests never call MCP: MCP is for writing tests, the framework is for running them.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Playwright MCP for exploration | Locators come from the real accessibility tree; works with any MCP client | Needs Node.js and Chrome on the workstation |
| Own MCP server for running tests | An agent could also run the suite | More to build and secure; the CLI already does it |
| No MCP | Nothing to set up | Assistants guess locators from source code |

## Consequences

- Output goes to `artifacts/mcp/`, which is git-ignored.
- Switching AI assistant changes nothing in the repository.
