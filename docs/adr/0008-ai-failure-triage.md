# 0008. Provider-neutral AI failure triage that advises and never changes a result

- Status: Accepted
- Date: 2026-12-18

## Context

Most of the time spent on a red UI build goes into classifying the failure: product bug, broken test,
environment problem or flakiness. A language model does this well when it gets the right evidence. Commercial
"self-healing" features change tests silently, which hides real regressions. Providers and models change
quickly, so the framework must not depend on any one of them.

## Decision

1. **Triage on failure.** A pytest hook collects evidence the framework already has: the error and the
   failing line, the page URL, and Playwright's ARIA snapshot of the page at the moment of failure (what the
   page actually showed, as roles and names). Tokens and cookies are removed before anything is sent.
2. **One call, a validated answer.** The model returns JSON checked against a Pydantic schema: `category`
   (product_bug, test_bug, environment, flaky), `summary`, `evidence`, `suggested_action`. The answer is
   added to the pytest output, to the JUnit file and to the CI job summary.
3. **Ports and adapters.** Framework code depends only on an `LLMClient` protocol with one method,
   `complete_json(system, prompt, schema)`. Each provider is a module in `qa_framework/ai/adapters/`,
   selected by `AI_PROVIDER`:
   - `anthropic`: the provider's SDK, installed as an optional extra;
   - `openai_compatible`: plain HTTP to any OpenAI-compatible endpoint (`AI_BASE_URL`), which also covers
     local models.
4. **Small model tier.** Triage is a bounded task (a few thousand tokens in, a small object out), so each
   adapter defaults to its provider's small, fast tier; `AI_MODEL` overrides it.
5. **Guards.** AI runs only on failures, at most `AI_MAX_TRIAGES` (default 5) per shard, with a timeout.
   Without `AI_PROVIDER` the framework skips AI and behaves the same. Any AI error is reported as "no AI result".

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Own one-method port + a thin adapter per provider | Provider swap is configuration; no extra layer | One adapter to write per provider |
| A multi-provider library (LangChain, LiteLLM) | Many providers at once | A large dependency for a single call |
| Self-healing tests | Fewer red builds | Hides regressions; tests stop being trustworthy |

## Consequences

- Triage is advice: a test result is never changed by AI, and every answer lists its evidence.
- Adding a provider is one adapter file; no test or framework code changes.
- Page content is sent to the configured endpoint. Only the in-cluster demo app is tested; a production setup
  would need a data-handling approval or a self-hosted model behind the same port.
