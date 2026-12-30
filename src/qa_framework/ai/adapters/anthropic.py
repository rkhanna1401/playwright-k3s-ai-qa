"""Adapter for the Anthropic API, through its official SDK (``uv sync --extra anthropic``)."""

from __future__ import annotations

from typing import Any

import anthropic

from qa_framework.ai.port import LLMError
from qa_framework.config import Settings

# Small, fast tier: triage is a bounded classification task (ADR 0008). AI_MODEL overrides it.
DEFAULT_MODEL = "claude-haiku-5-5"


class AnthropicClient:
    def __init__(self, settings: Settings) -> None:
        key = settings.ai_api_key.get_secret_value() if settings.ai_api_key else None
        # With no key the SDK falls back to its own credential lookup (environment, signed-in CLI).
        self._client = anthropic.Anthropic(api_key=key, timeout=settings.ai_timeout_s, max_retries=1)
        self._model = settings.ai_model or DEFAULT_MODEL

    def complete_json(self, system: str, prompt: str, schema: dict[str, Any]) -> str:
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=2048,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_config={
                    "effort": "low",  # short, bounded answer
                    "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)},
                },
            )
        except anthropic.APIError as error:
            raise LLMError(f"{type(error).__name__}: {error.message}") from error
        # Only a finished answer is guaranteed to match the schema (a refusal or a cut-off is not).
        if response.stop_reason != "end_turn":
            raise LLMError(f"no answer (stop_reason={response.stop_reason})")
        return next(block.text for block in response.content if block.type == "text")


def create(settings: Settings) -> AnthropicClient:
    return AnthropicClient(settings)
