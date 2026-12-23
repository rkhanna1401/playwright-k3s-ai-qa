# 0011. Python 3.12, uv and pinned dependencies

- Status: Accepted
- Date: 2026-12-18

## Context

Tests run on workstations, on CI runners and in the Playwright container image in k3s, and must behave the same
in all three. The official image `mcr.microsoft.com/playwright/python:v1.66.0-noble` is based on Ubuntu 24.04,
whose Python is 3.12.

## Decision

- **Python 3.12** everywhere (`.python-version`, `requires-python = ">=3.12,<3.13"`).
- **uv** manages the virtual environment (`.venv/`) and the committed lock file (`uv.lock`). `uv sync`
  reproduces the environment; `uv add` changes it.
- **Playwright is pinned exactly** (`playwright==1.66.0`) and the image tag follows it, because browsers and
  the remote browser server are tied to the library version (ADR 0004).
- **ruff** for linting and formatting. Optional dependency groups keep the default install small
  (`load` for Locust).

## Consequences

- Local setup is `uv sync --all-groups && uv run playwright install`.
- Upgrading Playwright changes `pyproject.toml`, the Dockerfile and the Helm values together.
