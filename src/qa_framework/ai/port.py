"""The one interface between the framework and any language model."""

from __future__ import annotations

from typing import Any, Protocol


class LLMError(Exception):
    """The model gave no usable answer: declined, cut off, timed out or unreachable."""


class LLMClient(Protocol):
    def complete_json(self, system: str, prompt: str, schema: dict[str, Any]) -> str:
        """Return the model's answer as JSON text that follows ``schema`` (a JSON Schema object).

        Adapters use their provider's structured-output feature where it exists; the caller validates the
        result either way, so an adapter never has to be trusted.
        """
        ...
