"""Tests for reliability rules (REL001-REL005)."""

from __future__ import annotations

from tests.conftest import assert_no_violation, assert_violation_found


class TestREL001NoErrorHandling:
    """Test REL001: API calls without try/except."""

    def test_detects_unprotected_call(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "REL001")

    def test_ignores_wrapped_call(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
try:
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "hi"}],
    )
except Exception:
    pass
"""
        assert_no_violation(source, "REL001")


class TestREL002NoRetryLogic:
    """Test REL002: Missing retry logic."""

    def test_detects_no_retry(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
def call_api(prompt):
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
"""
        assert_violation_found(source, "REL002")

    def test_ignores_with_tenacity(self) -> None:
        source = """
import tenacity
from openai import OpenAI
client = OpenAI()
def call_api(prompt):
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
"""
        assert_no_violation(source, "REL002")

    def test_ignores_with_retry_decorator(self) -> None:
        source = """
from openai import OpenAI
from tenacity import retry
client = OpenAI()
@retry
def call_api(prompt):
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
"""
        assert_no_violation(source, "REL002")


class TestREL003NoTimeout:
    """Test REL003: API calls without timeout."""

    def test_detects_missing_timeout(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "REL003")

    def test_ignores_with_timeout(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    timeout=30,
)
"""
        assert_no_violation(source, "REL003")


class TestREL004NoRateLimiting:
    """Test REL004: API calls in loops without rate limiting."""

    def test_detects_bare_loop(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
for item in ["a", "b", "c"]:
    client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": item}],
    )
"""
        assert_violation_found(source, "REL004")

    def test_ignores_loop_with_sleep(self) -> None:
        source = """
import time
from openai import OpenAI
client = OpenAI()
for item in ["a", "b", "c"]:
    client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": item}],
    )
    time.sleep(1)
"""
        assert_no_violation(source, "REL004")


class TestREL005UnboundedTokens:
    """Test REL005: API calls without max_tokens."""

    def test_detects_missing_max_tokens(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "REL005")

    def test_ignores_with_max_tokens(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=100,
)
"""
        assert_no_violation(source, "REL005")

    def test_ignores_with_max_completion_tokens(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_completion_tokens=100,
)
"""
        assert_no_violation(source, "REL005")
