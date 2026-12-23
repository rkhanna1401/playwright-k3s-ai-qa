# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-18

## Context

Test frameworks accumulate choices (run modes, locator strategy, browser images, wait strategy) whose reasons
are lost once the code is written. Without the reasoning, later changes either repeat old mistakes or keep
obsolete constraints.

## Decision

Keep Architecture Decision Records in `docs/adr/`, one Markdown file per decision, numbered and never rewritten
once accepted. A changed decision gets a new ADR that supersedes the old one.

## Consequences

- The reason for each structural choice is visible next to the code.
- Each ADR is short; detail lives in code and the README.
- Any change that alters the architecture includes an ADR (`AGENTS.md` says so for agents too).
