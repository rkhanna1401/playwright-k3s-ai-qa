# Architecture

Six diagrams, each answering one question. All of them are also in one document:
[architecture.pdf](architecture.pdf) (A4 landscape, a caption under each diagram).

| # | Diagram | Question it answers |
| --- | --- | --- |
| 1 | [System architecture](png/01-system-architecture.png) | What runs where in a CI run, and which component talks to which? |
| 2 | [Framework internals](png/02-framework-internals.png) | How is the Python code layered, and where do Playwright, the LLM provider and MCP plug in? |
| 3 | [CI pipeline](png/03-ci-pipeline.png) | What happens on every push, stage by stage? |
| 4 | [Test lifecycle and AI triage](png/04-test-lifecycle-and-ai-triage.png) | What happens during one test, and when it fails? |
| 5 | [MCP agent workflow](png/05-mcp-agent-workflow.png) | How does an agent write a new test and propose it? |
| 6 | [Run modes](png/06-run-modes.png) | Where do the browsers run for `local`, `remote` and `cluster`? |

## 1. System architecture

![System architecture](png/01-system-architecture.png)

## 2. Framework internals

![Framework internals](png/02-framework-internals.png)

## 3. CI pipeline

![CI pipeline](png/03-ci-pipeline.png)

## 4. Test lifecycle and AI failure triage

![Test lifecycle and AI failure triage](png/04-test-lifecycle-and-ai-triage.png)

## 5. MCP agent workflow

![MCP agent workflow](png/05-mcp-agent-workflow.png)

## 6. Run modes

![Run modes](png/06-run-modes.png)

## Editing the diagrams

The diagrams are code: [build.py](build.py) draws each one as SVG and uses Playwright to export the PNGs
(2x resolution) and the PDF. Change a box or arrow there, then run:

```bash
uv run python docs/architecture/build.py
```

Outputs: `svg/` (vector sources), `png/` (for the README and slides), `architecture.pdf`.
Keep the diagrams in step with the ADRs in [../adr](../adr/README.md): when a decision changes a component
or a flow, update the diagram in the same change.
