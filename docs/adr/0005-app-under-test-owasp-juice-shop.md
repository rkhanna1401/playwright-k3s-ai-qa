# 0005. OWASP Juice Shop as the in-cluster app under test

- Status: Accepted
- Date: 2026-12-18

## Context

Tests against public websites are flaky: locators change, bot protection blocks automation and data is not
under control. The target app must be deployable into the same cluster, reset on every run, and rich enough for
functional, API, mobile, security and performance tests.

## Decision

Deploy **OWASP Juice Shop** (`bkimminich/juice-shop`, version pinned in Helm values) into the `qa` namespace and
test only that. Juice Shop is an open-source online shop (Angular front end, Node.js REST API, SQLite) published
by OWASP as a deliberately insecure application. It has login and registration, a searchable product catalogue,
basket, checkout, an address book and a support chatbot.

## Options considered

| Option | Pros | Cons |
| --- | --- | --- |
| OWASP Juice Shop | Realistic shop; public image; known vulnerabilities make security tests meaningful; resets on restart | About 400 MB image; must never be exposed publicly |
| Purpose-built demo app | Full control | Effort goes into the app, not the framework; no real vulnerabilities |
| Public demo sites | Nothing to deploy | Flaky and uncontrolled |

## Consequences

- Runs are deterministic: each run starts from a fresh Juice Shop pod.
- Test users are created through the API by the tests; no real accounts exist anywhere.
- The Service stays `ClusterIP` (port-forward for local access). No Ingress.
- A NetworkPolicy admits connections only from pods in the release namespace; pods elsewhere in the cluster
  are refused. Policy rules reach a new pod a moment after it starts, so test runners wait until the app
  answers before the first test.
- One replica with the `Recreate` strategy: the database lives in the pod, so two instances would give tests
  two different data sets. A lenient liveness probe avoids restarts that would wipe test data mid-run.
- Security tests assert the secure behaviour. Juice Shop's known flaws are marked `known_flaw`, a strict
  expected failure named by OWASP Top 10 category that only an assertion failure satisfies
  (`raises=AssertionError`). The suite is then a record of the security posture: a control that breaks
  fails the run, and so does a flaw that gets fixed, until its marker is removed.
- Juice Shop runs with its built-in `quiet` configuration (Helm value `juiceShop.config`). Each successful
  attack solves a challenge, and by default every page then shows the solved challenges, which shifts layout
  and enters accessibility scans of unrelated tests. `quiet` turns off those notifications, hints and the
  tutorial; the flaws themselves are unchanged.
