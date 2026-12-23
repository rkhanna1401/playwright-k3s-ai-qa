# 0008. Provider-neutral AI failure triage and suggest-only locator healing

- Status: Accepted (model tiers: see ADR 0012)
- Date: 2026-12-18

## Context

Most of the time spent on a red UI build goes into classifying the failure: product bug, broken test,
environment problem or flakiness. An evidence-first flow (gather evidence, analyse, probable root cause,
recommended action) works well for this when the evidence is structured. Commercial "self-healing locator"
features change locators silently, which hides real UI regressions. LLM providers and models change quickly,
so the framework must not depend on any one of them.

## Decision

1. **Failure triage.** On failure, a pytest hook collects evidence the framework already has:
   - the exception and the failing step;
   - console errors and failed network calls from the Playwright trace;
   - the page's ARIA snapshot at the moment of failure;
   - recent logs of the app-under-test pod, through the Kubernetes API (cluster mode only).

   It makes one LLM call with **structured output** validated against a Pydantic schema: `category`
   (product_bug, test_bug, environment, flaky), `probable_root_cause`, `evidence[]`, `recommended_action`,
   `confidence`. The result is attached to Allure and the CI summary.
2. **Locator suggestions, never silent healing.** When a locator times out, the ARIA snapshot and the failed
   locator are sent to the model, which proposes a role-based locator. The test still fails; the suggestion is
   reported for a human to accept.
3. **Ports and adapters.** Framework code depends only on an `LLMClient` protocol
   (`complete_structured(prompt, schema) -> model instance`). Each provider is an adapter in
   `qa_framework/ai/adapters/`, selected by `AI_PROVIDER` and installed as an optional extra, so only the SDK
   in use is installed. A no-op adapter is used when `AI_PROVIDER` or `AI_API_KEY` is unset, or
   `AI_TRIAGE=off`; the framework then behaves the same and skips AI.
4. **Configuration.** `AI_PROVIDER`, `AI_API_KEY` and an optional `AI_MODEL`; each adapter defines its own
   default model following ADR 0012.
5. **Cost and data guards.** AI runs only on failures, at most `AI_MAX_TRIAGES` (default 5) per run; evidence
   is trimmed and scrubbed of cookies and tokens before sending.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Own `LLMClient` port + one thin adapter per provider SDK | Provider swap is configuration; each adapter uses its SDK's native structured output | One adapter to write per provider |
| A multi-provider abstraction library (e.g. LangChain, LiteLLM) | Many providers at once | Extra dependency and layer for a single call; structured-output support varies |
| Silent self-healing | Fewer red builds | Hides regressions; tests stop being trustworthy |

## Consequences

- Triage is advice, not a verdict: a test result is never changed by AI.
- Every AI result lists its evidence, so it can be checked.
- Adding a provider means adding one adapter file and one optional extra; no test or framework code changes.
- Page content is sent to an external API. Only the in-cluster demo app is tested; a production setup would
  need the same scrubbing plus a data-handling approval, or a self-hosted model behind the same port.
