# Architecture

Three diagrams, each answering one question. All of them are also in one document:
[architecture.pdf](architecture.pdf) (A4 landscape, a caption under each diagram).

| # | Diagram | Question it answers |
| --- | --- | --- |
| 1 | [System architecture](png/01-system-architecture.png) | What runs where, and which component talks to which? |
| 2 | [CI pipeline](png/02-ci-pipeline.png) | What happens on every push, stage by stage? |
| 3 | [Test lifecycle and AI triage](png/03-test-lifecycle-and-ai-triage.png) | What happens during one test, and when it fails? |

## 1. System architecture

![System architecture](png/01-system-architecture.png)

## 2. CI pipeline

![CI pipeline](png/02-ci-pipeline.png)

## 3. Test lifecycle and AI failure triage

![Test lifecycle and AI failure triage](png/03-test-lifecycle-and-ai-triage.png)

## Editing the diagrams

The diagrams are code: [build.py](build.py) draws each one as SVG and uses Playwright to export the PNGs
(2x resolution) and the PDF. Change a box or arrow there, then run:

```bash
uv run python docs/architecture/build.py
```

Keep the diagrams in step with the ADRs in [../adr](../adr/README.md).
