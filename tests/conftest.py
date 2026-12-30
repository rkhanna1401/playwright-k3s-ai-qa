"""Tests get their fixtures from the framework plugin; keep this file thin.

Browser, context and page come from pytest-playwright, adapted to RUN_MODE by qa_framework.plugins.fixtures.
"""

pytest_plugins = ["qa_framework.plugins.fixtures", "qa_framework.plugins.triage"]
