"""Provider adapters. Each module exposes ``create(settings) -> LLMClient``.

A module is imported only when ``AI_PROVIDER`` names it, so a provider's SDK is needed only when it is used.
"""

from __future__ import annotations

import importlib
import pkgutil

from qa_framework.ai.port import LLMClient
from qa_framework.config import Settings


def load_client(settings: Settings) -> LLMClient | None:
    """The configured client, or None when AI is off (``AI_PROVIDER`` unset)."""
    if not settings.ai_provider:
        return None
    # The name is validated by Settings (lowercase identifier), so only modules of this package can load.
    available = sorted(m.name for m in pkgutil.iter_modules(__path__))
    if settings.ai_provider not in available:
        raise ValueError(f"AI_PROVIDER={settings.ai_provider!r}: use one of {', '.join(available)}")
    module = importlib.import_module(f"{__name__}.{settings.ai_provider}")
    return module.create(settings)
