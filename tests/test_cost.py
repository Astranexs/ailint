"""Tests for cost rules (COST001-COST004)."""

from __future__ import annotations

from tests.conftest import assert_no_violation, assert_violation_found


class TestCOST001ExpensiveModel:
    """Test COST001: Expensive model usage."""

    def test_detects_gpt4(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "hi"}],
)
'''
        assert_violation_found(source, "COST001")

    def test_detects_gpt4_turbo(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4-turbo",
    messages=[{"role": "user", "content": "hi"}],
)
'''
        assert_violation_found(source, "COST001")

    def test_detects_claude_opus(self) -> None:
        source = '''
import anthropic
client = anthropic.Anthropic()
client.messages.create(
    model="claude-3-opus-20240229",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=100,
)
'''
        assert_violation_found(source, "COST001")

    def test_ignores_cheap_model(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "hi"}],
)
'''
        assert_no_violation(source, "COST001")


class TestCOST002HighMaxTokens:
    """Test COST002: Unnecessarily high max_tokens."""

    def test_detects_high_max_tokens(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=16000,
)
'''
        assert_violation_found(source, "COST002")

    def test_ignores_reasonable_max_tokens(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=500,
)
'''
        assert_no_violation(source, "COST002")


class TestCOST003NoStreaming:
    """Test COST003: Large output without streaming."""

    def test_detects_large_no_stream(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=4000,
)
'''
        assert_violation_found(source, "COST003")

    def test_ignores_with_streaming(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=4000,
    stream=True,
)
'''
        assert_no_violation(source, "COST003")

    def test_ignores_small_max_tokens(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=100,
)
'''
        assert_no_violation(source, "COST003")


class TestCOST004RepeatedCalls:
    """Test COST004: Repeated identical API calls."""

    def test_detects_duplicate_calls(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
r1 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "What is 2+2?"}],
)
r2 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "What is 2+2?"}],
)
'''
        assert_violation_found(source, "COST004")

    def test_ignores_different_calls(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
r1 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Question 1"}],
)
r2 = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Question 2"}],
)
'''
        assert_no_violation(source, "COST004")
