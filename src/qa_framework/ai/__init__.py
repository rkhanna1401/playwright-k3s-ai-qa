"""AI failure triage (ADR 0008).

``port.LLMClient`` is the only thing the framework knows about a model. Each provider is an adapter module in
``adapters/``, chosen by ``AI_PROVIDER``. ``triage`` turns the evidence of one failure into a ``Triage``.
"""
