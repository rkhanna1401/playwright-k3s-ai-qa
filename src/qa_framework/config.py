"""Typed settings for the whole framework (ADR 0006).

Every value comes from environment variables or a local, git-ignored ``.env`` file.
"""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class RunMode(StrEnum):
    LOCAL = "local"  # browsers on this machine
    CLUSTER = "cluster"  # tests run inside a Kubernetes Indexed Job pod


class BrowserName(StrEnum):
    CHROMIUM = "chromium"
    FIREFOX = "firefox"
    WEBKIT = "webkit"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    run_mode: RunMode = RunMode.LOCAL
    browser: BrowserName = BrowserName.CHROMIUM
    headless: bool = True
    base_url: str = "http://localhost:3000"
    # How long the session waits for the app to answer before the first test (readiness.py).
    app_ready_timeout_s: float = Field(default=120, gt=0)
    # Web-first assertion timeout. Playwright's default is 5 s; a full SPA page under parallel browsers on a
    # small cluster measured up to ~7 s. Assertions still return as soon as the condition holds.
    expect_timeout_ms: int = Field(default=10_000, gt=0)

    # Performance budgets (ADR 0012). Timings depend on the machine, so they are settings, not code.
    # LCP: Google rates above 4 s as poor (good is 2.5 s). Slow network: measured ~5.6 s on Slow 4G.
    perf_lcp_budget_ms: float = Field(default=4_000, gt=0)
    perf_slow_network_budget_ms: float = Field(default=8_000, gt=0)

    shard_index: int | None = Field(default=None, ge=0)
    shard_total: int | None = Field(default=None, ge=1)

    # AI failure triage is provider-neutral (ADR 0008). AI_PROVIDER names a module in ai/adapters/; unset,
    # the suite runs without AI. AI_MODEL overrides the adapter's default small model. AI_BASE_URL is the
    # endpoint for openai_compatible. AI_API_KEY is optional for endpoints that need none.
    ai_provider: str | None = Field(default=None, pattern=r"^[a-z][a-z0-9_]*$")
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_base_url: str | None = None
    ai_max_triages: int = Field(default=5, ge=0)
    ai_timeout_s: float = Field(default=60, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
