"""Adapter for any endpoint that speaks the OpenAI-compatible chat completions API.

Many hosted providers and local model servers offer this API, so one adapter covers them all. Plain HTTP
from the standard library: no SDK to install. Needs ``AI_BASE_URL`` (for example ``http://localhost:11434/v1``
for a local server) and ``AI_MODEL``; ``AI_API_KEY`` only if the endpoint requires one.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from qa_framework.ai.port import LLMError
from qa_framework.config import Settings


class OpenAICompatibleClient:
    def __init__(self, settings: Settings) -> None:
        if not settings.ai_base_url or not settings.ai_model:
            raise ValueError("AI_PROVIDER=openai_compatible needs AI_BASE_URL and AI_MODEL")
        if not settings.ai_base_url.startswith(("http://", "https://")):
            raise ValueError("AI_BASE_URL must be an http(s) URL")
        self._url = settings.ai_base_url.rstrip("/") + "/chat/completions"
        self._model = settings.ai_model
        self._key = settings.ai_api_key
        self._timeout = settings.ai_timeout_s

    def complete_json(self, system: str, prompt: str, schema: dict[str, Any]) -> str:
        body = {
            "model": self._model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "schema": schema, "strict": True},
            },
        }
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["Authorization"] = f"Bearer {self._key.get_secret_value()}"
        request = urllib.request.Request(self._url, json.dumps(body).encode(), headers, method="POST")  # noqa: S310
        try:
            # The URL comes from settings and is checked to be http(s) above.
            with urllib.request.urlopen(request, timeout=self._timeout) as response:  # noqa: S310
                choice = json.load(response)["choices"][0]
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as error:
            raise LLMError(f"{type(error).__name__}: {error}") from error
        if choice.get("finish_reason") not in (None, "stop"):
            raise LLMError(f"no answer (finish_reason={choice['finish_reason']})")
        return choice["message"]["content"]


def create(settings: Settings) -> OpenAICompatibleClient:
    return OpenAICompatibleClient(settings)
