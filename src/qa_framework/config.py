"""Typed settings for the whole framework (ADR 0006).

Every value comes from environment variables or a local, git-ignored ``.env`` file.
"""

from enum import StrEnum
from functools import lru_cache
from typing import Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class RunMode(StrEnum):
    LOCAL = "local"  # browsers on this machine
    REMOTE = "remote"  # Playwright browser server in the cluster (ADR 0004)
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
    browser_ws_endpoint: str | None = None
    # How long the session waits for the app to answer before the first test (readiness.py).
    app_ready_timeout_s: float = Field(default=120, gt=0)
    # Web-first assertion timeout. Playwright's default is 5 s; a full SPA page under parallel browsers on a
    # small cluster measured up to ~7 s. Assertions still return as soon as the condition holds.
    expect_timeout_ms: int = Field(default=10_000, gt=0)

    shard_index: int | None = Field(default=None, ge=0)
    shard_total: int | None = Field(default=None, ge=1)

    # AI features are provider-neutral (ADR 0008, 0012). AI_PROVIDER names the adapter to load;
    # AI_MODEL overrides that adapter's default small model.
    ai_provider: str | None = None
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_triage: bool = True
    ai_max_triages: int = Field(default=5, ge=0)

    k8s_namespace: str = "qa"

    @model_validator(mode="after")
    def _remote_needs_endpoint(self) -> Self:
        # Fail at start-up with a clear message, not on the first test with a connection error.
        if self.run_mode is RunMode.REMOTE and not self.browser_ws_endpoint:
            raise ValueError("RUN_MODE=remote requires BROWSER_WS_ENDPOINT (e.g. ws://localhost:3001/)")
        return self

    @property
    def ai_enabled(self) -> bool:
        return self.ai_triage and bool(self.ai_provider) and self.ai_api_key is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()
