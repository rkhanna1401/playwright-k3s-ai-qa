# syntax=docker/dockerfile:1
# Test-runner image: one pod of the Indexed Job runs this with pytest arguments (ADR 0004).
#
#   docker build -f docker/Dockerfile -t qa-runner:dev .
#   docker run --rm qa-runner:dev --collect-only -q
#
# The base image brings Python 3.12, the browsers and every OS library they need, matched to one Playwright
# release. Its tag must equal the playwright pin in pyproject.toml (ADR 0011); the build checks this.
ARG PLAYWRIGHT_VERSION=1.66.0
FROM mcr.microsoft.com/playwright/python:v${PLAYWRIGHT_VERSION}-noble

ARG PLAYWRIGHT_VERSION
# uv is copied as a single static binary from its own pinned image: no pip, no curl | sh.
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /usr/local/bin/uv

# The virtual environment lives outside /app so a bind-mounted /app can never hide it.
# UV_PYTHON_DOWNLOADS=never: use the image's Python, never fetch another one at build time.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    RUN_MODE=cluster

WORKDIR /app

# Layer 1, dependencies only. It changes when uv.lock changes, so editing a test reuses this cached layer.
# --frozen: install exactly what uv.lock says and fail if pyproject.toml and the lock disagree.
COPY pyproject.toml uv.lock .python-version README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --all-extras --no-install-project

# Layer 2, the framework and the tests. Installing the project registers the pytest11 sharding plugin.
COPY src ./src
COPY tests ./tests
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --all-extras \
 && python -c "import importlib.metadata as m, sys; v = m.version('playwright'); \
sys.exit(0 if v == '${PLAYWRIGHT_VERSION}' else f'playwright {v} in uv.lock, image is {sys.argv[1]}')" \
    "${PLAYWRIGHT_VERSION}"

# pwuser is the image's unprivileged user. The pod also enforces non-root, so the image works either way.
USER pwuser

# Everything after the image name is passed to pytest, e.g. `-m e2e --browser firefox`.
ENTRYPOINT ["pytest", "-p", "no:cacheprovider"]
