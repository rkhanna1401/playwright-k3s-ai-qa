# 0006. One run-mode switch, typed settings, no secrets in the repo

- Status: Accepted
- Date: 2026-12-18

## Context

Frameworks that select the execution target with several independent flags allow invalid combinations
(two modes on at once). Credentials kept in test-data files end up in version control.

## Decision

- All settings live in one typed class (`qa_framework.config.Settings`, built on `pydantic-settings`), read
  from environment variables with an optional git-ignored `.env`. `.env.example` documents every key.
- One enum switch: `RUN_MODE=local|remote|cluster`, plus `BROWSER=chromium|firefox|webkit` and `BASE_URL`.
  Invalid values fail at start-up.
- Secrets (`AI_API_KEY`, tokens) come only from the environment: GitHub Actions secrets in CI,
  Kubernetes Secrets in the cluster. Test users are generated per run, so no account data is stored.

## Consequences

- One place documents everything that can be configured.
- CI and Helm set the same variable names, so runs behave the same everywhere.
- `.gitignore` blocks `.env`, auth state, traces and reports from the first commit.
