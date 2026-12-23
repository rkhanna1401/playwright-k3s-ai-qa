# 0003. k3s (through k3d) as the Kubernetes target, EKS optional

- Status: Accepted
- Date: 2026-12-18

## Context

The suite must run on Kubernetes on every push, not only on a workstation. The cluster therefore has to be
quick to create and destroy, cheap, and identical between local runs and CI. k3s does not run natively on
Windows or macOS hosts. Managed cloud clusters bill for the control plane while idle and take minutes to create.

## Decision

- Use **k3s**, the lightweight CNCF-certified Kubernetes distribution, run inside Docker with **k3d**.
  The same `deploy/k3d/cluster.yaml` creates the cluster on a workstation with Docker and on GitHub-hosted
  `ubuntu-latest` runners.
- Deploy everything with **Helm** (`deploy/helm/qa-stack`), so the cluster is only a target.
- Treat **Amazon EKS** as an optional target, created with `eksctl` from a manual workflow that always deletes
  the cluster in an `always()` step. Not part of the default pipeline.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| k3d (k3s in Docker) | Cluster in about 30 s; runs anywhere Docker runs; free on hosted runners | Single host; not a multi-node cloud |
| kind | Widely used in CI | Not k3s; heavier footprint |
| Rancher Desktop | Runs k3s natively | Replaces the workstation's container runtime |
| EKS | Real cloud, node autoscaling | Idle control-plane cost; about 15 min to create |

## Consequences

- No cloud cost for development and CI on public repositories.
- Local runs are limited by host resources: keep shard counts small locally, larger in CI.
- The Helm chart must not depend on k3s-only features, so it also installs on EKS.
- Required tools: Docker, `k3d`, `kubectl`, `helm` (versions in the README).
