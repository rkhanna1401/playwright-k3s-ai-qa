# 0010. CI/CD on GitHub Actions against an ephemeral k3s cluster

- Status: Accepted
- Date: 2026-12-18

## Context

A Kubernetes-based test setup is only proven if CI exercises it: create a cluster, install the chart, run the
suite inside it and publish the results.

## Decision

`ci.yml` on GitHub-hosted `ubuntu-latest`, on push and pull request:

1. **Quality**: `ruff check`, `ruff format --check`, `pytest --collect-only`.
2. **Build**: build the test-runner image; scan it with **Trivy** (fail on critical vulnerabilities).
3. **Deploy**: create the k3d cluster, import the image, `helm upgrade --install` Juice Shop and the test Job.
4. **Test**: wait for the Indexed Job; collect `artifacts/` through the k3d host volume.
5. **Report**: merge shard results, build Allure, upload artifacts, write the job summary with AI triage.
6. **Tear down**: delete the cluster.

Additional workflows: `agent.yml` (ADR 0009) and an optional manual `eks.yml` (ADR 0003).

## Consequences

- Every push validates the full Kubernetes path.
- Cluster creation adds a few minutes per run; image caching reduces it.
- Actions are pinned to major versions; pinning to commit SHAs is a later hardening step.
