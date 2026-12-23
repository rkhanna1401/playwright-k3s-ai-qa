# 0004. Run tests as sharded Kubernetes Jobs; browser-server mode optional

- Status: Accepted
- Date: 2026-12-18

## Context

Selenium Grid places browsers in the cluster and the tests outside, talking to a hub over HTTP; the hub's
session queue lets KEDA scale browser nodes from 0 to N. Playwright has no hub and no queue. Its usual model is
the opposite: tests run next to the browsers in the same container, and parallelism comes from splitting the
suite. The Kubernetes design should follow how the tool works while still allowing a Grid-like comparison.

## Decision

Support three run modes, selected by one setting (`RUN_MODE`, ADR 0006):

1. **`local`**: pytest launches browsers on the host.
2. **`cluster`** (main Kubernetes path): a Kubernetes **Indexed Job** with `completions = parallelism = N`.
   Each pod runs the image built from `mcr.microsoft.com/playwright/python` and executes one shard.
   A pytest plugin assigns tests to shards from `JOB_COMPLETION_INDEX` and `SHARD_TOTAL`. Results go to a volume
   that k3d maps to the host, from where CI publishes them.
3. **`remote`** (optional, Grid-like): a Deployment runs `playwright run-server` behind a Service, scaled by a
   HorizontalPodAutoscaler. Tests connect with `browser_type.connect(ws_endpoint)`.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| Indexed Job shards | Idiomatic for Playwright; scale is one number; pods are isolated and disposable | Artifacts must be collected from several pods |
| Browser-server Deployment | Same shape as Grid; tests can run from outside the cluster | Client and server versions must match exactly; no queue metric for KEDA |
| KEDA ScaledJob on a queue | Queue-driven scaling | Needs a queue (e.g. Redis) and a producer: disproportionate for this scope |

## Consequences

- Scaling is explicit (`shards: N` in Helm values), not queue-driven; the README states this.
- The Playwright version is pinned once and reused for the Python package, the runner image tag and the
  browser-server image, because remote mode fails on any version mismatch.
- Queue-driven scaling can later replace the Indexed Job with a KEDA `ScaledJob` (new ADR).

## Implementation notes (cluster mode)

- **Started by `helm test`.** The Job is a Helm `test` hook in the `qa-stack` chart, so install and upgrade never
  start a run. `before-hook-creation` deletes the previous run only when the next starts, so the last run's pods
  and logs stay readable. `scripts/run_in_cluster.py` builds and imports the image, sets the run's values on the
  release, runs `helm test` and collects results.
- **Failure semantics.** `backoffLimitPerIndex: 0`: a failed shard is not retried (a test failure is a result,
  not a flake to hide) and does not stop the other shards; the Job fails once every index has finished. A pod
  failure policy ignores disruptions (node drain, preemption) and fails the whole Job on pytest exit codes 3 and
  4, which would repeat in every shard. A shard that receives no tests exits 0.
- **Results.** Each shard writes junit XML, Allure results, traces and videos to
  `<hostPath>/<run id>/shard-<index>` through `subPathExpr`. On k3d the node is a container, so results are read
  with `docker cp` and the Allure results of all shards are merged by copying. Clusters without node access
  (e.g. EKS) need a PVC or object storage instead.
- **Pod hardening.** Non-root user, read-only root filesystem (`/tmp` and `HOME` on an `emptyDir`), all
  capabilities dropped, no service account token. A root init container holding only `CHOWN` hands the shard's
  results folder to the test user, because hostPath folders are created owned by root.
- **Browser shared memory.** `/dev/shm` is a memory-backed `emptyDir`; the container default of 64 MiB crashes
  Chromium pages.
- **Image.** `docker/Dockerfile` builds on `mcr.microsoft.com/playwright/python` and installs from `uv.lock`
  in a separate layer from the code. The build fails if the locked Playwright version differs from the image tag.
