"""Tests for best practice rules (BP001-BP005)."""

from __future__ import annotations

from tests.conftest import assert_no_violation, assert_violation_found


class TestBP001MissingSystemMessage:
    """Test BP001: Missing system message in chat completions."""

    def test_detects_no_system_message(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "user", "content": "Hello"},
    ],
)
'''
        assert_violation_found(source, "BP001")

    def test_ignores_with_system_message(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "system", "content": "You are helpful."},
        {"role": "user", "content": "Hello"},
    ],
)
'''
        assert_no_violation(source, "BP001")

    def test_ignores_with_developer_role(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "developer", "content": "You are helpful."},
        {"role": "user", "content": "Hello"},
    ],
)
'''
        assert_no_violation(source, "BP001")

    def test_ignores_variable_messages(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
msgs = build_messages()
client.chat.completions.create(
    model="gpt-4o",
    messages=msgs,
)
'''
        assert_no_violation(source, "BP001")


class TestBP002HighTemperature:
    """Test BP002: Unusually high temperature."""

    def test_detects_very_high_temperature(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    temperature=2.0,
)
'''
        assert_violation_found(source, "BP002")

    def test_ignores_normal_temperature(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    temperature=0.7,
)
'''
        assert_no_violation(source, "BP002")

    def test_ignores_zero_temperature(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hi"}],
    temperature=0,
)
'''
        assert_no_violation(source, "BP002")


class TestBP003JsonModeWithoutPrompt:
    """Test BP003: JSON mode without 'json' in prompt."""

    def test_detects_json_mode_no_mention(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Give me data"}],
    response_format={"type": "json_object"},
)
'''
        assert_violation_found(source, "BP003")

    def test_ignores_json_in_prompt(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Return as JSON"}],
    response_format={"type": "json_object"},
)
'''
        assert_no_violation(source, "BP003")


class TestBP004FunctionCallingNoSchema:
    """Test BP004: Function calling without schema validation."""

    def test_detects_no_validation(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
def process():
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"type": "function", "function": {"name": "get_weather"}}],
    )
    return response.choices[0].message.tool_calls
'''
        assert_violation_found(source, "BP004")

    def test_ignores_with_json_loads(self) -> None:
        source = '''
import json
from openai import OpenAI
client = OpenAI()
def process():
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "hi"}],
        tools=[{"type": "function", "function": {"name": "get_weather"}}],
    )
    args = json.loads(response.choices[0].message.tool_calls[0].function.arguments)
    return args
'''
        assert_no_violation(source, "BP004")


class TestBP005NoModelFallback:
    """Test BP005: No model fallback strategy."""

    def test_detects_single_hardcoded_model(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
def get_response(prompt):
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
    )
'''
        assert_violation_found(source, "BP005")

    def test_ignores_fallback_pattern(self) -> None:
        source = '''
from openai import OpenAI
client = OpenAI()
def get_response(prompt):
    try:
        return client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception:
        return client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
        )
'''
        assert_no_violation(source, "BP005")
