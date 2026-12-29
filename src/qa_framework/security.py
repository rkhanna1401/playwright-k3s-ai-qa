"""Attack payloads and the convention for known security flaws.

Security tests assert the secure behaviour. Where the app under test is known to be vulnerable, the test is
marked ``known_flaw``: a strict expected failure, so the suite is a record of the security posture.
A flaw that gets fixed turns its test into an unexpected pass, which fails the run until the marker is
removed, and a control that breaks fails like any other test.
"""

import pytest

# Classic authentication bypass: closes the email string and comments out the password check.
SQLI_LOGIN_BYPASS = "' OR 1=1--"
# DOM XSS through the search box: the term is rendered as HTML, so the iframe runs its javascript: URL.
XSS_SEARCH_IFRAME = '<iframe src="javascript:alert(`xss`)">'
# An origin that must never be trusted by the API.
UNTRUSTED_ORIGIN = "https://attacker.example"


def known_flaw(category: str, description: str) -> pytest.MarkDecorator:
    """Mark a test of a known flaw, named by its OWASP Top 10 category.

    ``raises=AssertionError``: only a failed assertion counts as the expected failure. A timeout, a refused
    connection or a typo in the test fails the run instead of hiding behind the marker.
    """
    return pytest.mark.xfail(
        strict=True, raises=AssertionError, reason=f"Known flaw (OWASP {category}): {description}"
    )
