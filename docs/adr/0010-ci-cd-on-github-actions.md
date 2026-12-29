# 0010. CI/CD on GitHub Actions against an ephemeral k3s cluster

- Status: Accepted
- Date: 2026-12-18

## Context

A Kubernetes-based test setup is only proven if CI exercises it: create a cluster, install the chart, run the
suite inside it and publish the results.

## Decision

`ci.yml` on GitHub-hosted `ubuntu-latest`, on push to `main`, on pull requests (both skip Markdown-only and
`docs/` changes) and on manual dispatch with shard, browser and pytest inputs. Two jobs:

1. **`quality`** (about a minute): `ruff check`, `ruff format --check`, `pytest --collect-only`,
   `helm lint --strict` and a chart render, which also enforces `values.schema.json`.
2. **`cluster-tests`**, only if `quality` passes, so a typo never spends a full cluster run:
   1. Build the test-runner image with Buildx, caching layers in the GitHub Actions cache.
   2. Scan it with **Trivy** (official image, pinned by digest) for critical vulnerabilities that have a fix.
      A finding does not skip the tests; the run fails at the end, so both results are reported.
   3. Install k3d from its release with checksum verification, create the cluster from
      `deploy/k3d/cluster.yaml` (the same file developers use) and import the image.
   4. Run `scripts/run_in_cluster.py`, the same script developers run: it installs the chart, starts the
      sharded Job with `helm test`, copies results from the node with `docker cp` and writes a results table
      and the failed tests to the job summary.
   5. Always upload junit, Allure results, traces and videos as a workflow artifact; on failure print pods,
      the Job, events and Juice Shop logs; delete the cluster.

Supporting rules:

- `permissions: contents: read`; checkout does not keep credentials.
- A newer push to the same branch cancels the older run (`concurrency`).
- Actions are pinned to full commit SHAs with the release named in a comment, because a tag can be moved to
  different code. Dependabot proposes updates weekly.

Additional workflows: `agent.yml` (ADR 0009) and an optional manual `eks.yml` (ADR 0003).

## Consequences

- Every push validates the full Kubernetes path, with the same cluster file and script as a workstation.
- A run takes several minutes, most of it building and importing a ~3 GB image; the layer cache shortens
  builds when only tests change.
- The Allure HTML report and the AI triage section of the summary are added with the reporting module
  (ADR 0007, 0008); until then the raw Allure results are in the uploaded artifact.
- Juice Shop is pulled from Docker Hub inside the cluster; anonymous pull limits could slow a run.
