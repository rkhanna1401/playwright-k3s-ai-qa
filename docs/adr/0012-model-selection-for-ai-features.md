# 0012. Small model tier for in-framework AI; larger tier only for the agent workflow

- Status: Accepted
- Date: 2026-12-18

## Context

The framework uses a language model in two very different ways:

- **Bounded tasks inside a test run** (ADR 0008): classify a failure into one of four categories from supplied
  evidence, and propose a role-based locator from an ARIA snapshot. Input is a few thousand tokens of structured
  evidence; output is a small, schema-validated object. These run on every failed test.
- **Open-ended agent work** (ADR 0009): explore the app through Playwright MCP, write a new test, run it and
  iterate. Many turns, tool use and code generation.

Most providers offer a small, fast model tier and a large, more capable tier. For a call of about 10k input and
1k output tokens, the small tier typically costs one to two orders of magnitude less than the large tier.

## Decision

- In-framework AI (failure triage, locator suggestions) uses the provider's **small model tier**. Each adapter
  defines that default; `AI_MODEL` overrides it.
- The agent workflow uses its own setting (`AGENT_MODEL`, a GitHub Actions variable) and defaults to a **large
  model tier**, because quality of exploration and generated code matters more there than cost.
- Both read the key from the same secret (`AI_API_KEY`); changing model or provider is configuration, not code.
- Self-hosted small open-weight models are not used by default; one can be added later as another adapter
  behind the same port (ADR 0008).

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Small tier for bounded tasks, large tier for the agent | Low per-failure cost; each task gets a fitting model | Two model settings to maintain |
| One large model for everything | Simplest | Much higher triage cost for a task that does not need it |
| Self-hosted open-weight SLM in the cluster | No API cost; data stays in the cluster | Weaker at structured output over long evidence; 4-8 GB RAM per pod; minutes per call on CPU-only CI runners |

## Consequences

- AI cost per CI run stays negligible (`AI_MAX_TRIAGES` small-tier calls).
- If triage quality proves insufficient on real failures, raise `AI_MODEL` without code changes and record the
  measured reason in a new ADR.
- A call the provider declines or fails is reported as "no AI result"; the test outcome is unaffected (ADR 0008).
