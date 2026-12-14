"""Tests for deprecation rules (DEP001-DEP003)."""

from __future__ import annotations

from tests.conftest import assert_no_violation, assert_violation_found


class TestDEP001DeprecatedModel:
    """Test DEP001: Deprecated model names."""

    def test_detects_deprecated_gpt35_snapshot(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-3.5-turbo-0613",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "DEP001")

    def test_detects_deprecated_gpt4_snapshot(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4-0613",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "DEP001")

    def test_detects_text_davinci(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.completions.create(
    model="text-davinci-003",
    prompt="Hello",
)
"""
        assert_violation_found(source, "DEP001")

    def test_detects_deprecated_model_in_variable(self) -> None:
        source = """
model_name = "gpt-3.5-turbo-0613"
"""
        assert_violation_found(source, "DEP001")

    def test_detects_deprecated_claude(self) -> None:
        source = """
import anthropic
client = anthropic.Anthropic()
client.messages.create(
    model="claude-2.1",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=100,
)
"""
        assert_violation_found(source, "DEP001")

    def test_ignores_current_model(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_no_violation(source, "DEP001")


class TestDEP002DeprecatedApiPattern:
    """Test DEP002: Deprecated API patterns."""

    def test_detects_old_completion(self) -> None:
        source = """
import openai
openai.Completion.create(model="text-davinci-003", prompt="Hello")
"""
        assert_violation_found(source, "DEP002")

    def test_detects_old_chat_completion(self) -> None:
        source = """
import openai
openai.ChatCompletion.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "DEP002")

    def test_ignores_new_api(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_no_violation(source, "DEP002")


class TestDEP003DeprecatedParameter:
    """Test DEP003: Deprecated parameters."""

    def test_detects_engine_param(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    engine="gpt-4",
    messages=[{"role": "user", "content": "hi"}],
)
"""
        assert_violation_found(source, "DEP003")

    def test_detects_max_tokens_to_sample(self) -> None:
        source = """
import anthropic
client = anthropic.Anthropic()
client.messages.create(
    model="claude-3-haiku-20240307",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens_to_sample=100,
)
"""
        assert_violation_found(source, "DEP003")

    def test_ignores_current_params(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    max_tokens=100,
)
"""
        assert_no_violation(source, "DEP003")
