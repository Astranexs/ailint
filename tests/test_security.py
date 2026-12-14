"""Tests for security rules (SEC001-SEC005)."""

from __future__ import annotations

from tests.conftest import assert_no_violation, assert_violation_found


class TestSEC001HardcodedApiKey:
    """Test SEC001: Hardcoded API keys in source code."""

    def test_detects_openai_key_assignment(self) -> None:
        source = """
api_key = "sk-abc123def456ghi789jkl012mno345pqr678"
"""
        assert_violation_found(source, "SEC001")

    def test_detects_key_in_openai_constructor(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI(api_key="sk-proj-abc123def456ghi789jkl012mno345pqr678xyz")
"""
        assert_violation_found(source, "SEC001")

    def test_detects_attribute_assignment(self) -> None:
        source = """
import openai
openai.api_key = "sk-abc123def456ghi789jkl012mno345pqr678"
"""
        assert_violation_found(source, "SEC001")

    def test_detects_anthropic_key(self) -> None:
        source = """
api_key = "sk-ant-abc123def456ghi789jkl012mno345pqr678"
"""
        assert_violation_found(source, "SEC001")

    def test_detects_google_key(self) -> None:
        source = """
api_key = "AIzaSyB-abc123def456ghi789jkl012mno345p"
"""
        assert_violation_found(source, "SEC001")

    def test_ignores_env_var(self) -> None:
        source = """
import os
api_key = os.environ["OPENAI_API_KEY"]
"""
        assert_no_violation(source, "SEC001")

    def test_ignores_placeholder(self) -> None:
        source = """
api_key = "your-api-key-here"
"""
        assert_no_violation(source, "SEC001")


class TestSEC002UnsanitizedUserInput:
    """Test SEC002: User input in prompts without sanitization."""

    def test_detects_fstring_user_input(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
user_input = "hello"
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": f"Answer: {user_input}"}],
)
"""
        assert_violation_found(source, "SEC002")

    def test_detects_format_user_input(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
user_query = "hello"
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Answer: {}".format(user_query)}],
)
"""
        assert_violation_found(source, "SEC002")

    def test_ignores_non_user_variables(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
system_prompt = "You are helpful"
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": f"Process: {system_prompt}"}],
)
"""
        assert_no_violation(source, "SEC002")


class TestSEC003NoOutputValidation:
    """Test SEC003: API responses used without validation."""

    def test_detects_exec_on_response(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "code"}],
)
exec(response.choices[0].message.content)
"""
        assert_violation_found(source, "SEC003")

    def test_detects_eval_on_response(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "calc"}],
)
result = eval(response.choices[0].message.content)
"""
        assert_violation_found(source, "SEC003")

    def test_ignores_safe_usage(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "hello"}],
)
text = response.choices[0].message.content
print(text)
"""
        assert_no_violation(source, "SEC003")


class TestSEC004ApiKeyInFString:
    """Test SEC004: API keys in string formatting."""

    def test_detects_fstring_key(self) -> None:
        source = """
api_key = "test"
msg = f"Key is {api_key}"
"""
        assert_violation_found(source, "SEC004")

    def test_detects_format_key(self) -> None:
        source = """
api_key = "test"
msg = "Key is {}".format(api_key)
"""
        assert_violation_found(source, "SEC004")

    def test_detects_percent_format_key(self) -> None:
        source = """
api_key = "test"
msg = "Key is %s" % (api_key,)
"""
        assert_violation_found(source, "SEC004")

    def test_ignores_safe_variables(self) -> None:
        source = """
username = "alice"
msg = f"Hello {username}"
"""
        assert_no_violation(source, "SEC004")


class TestSEC005SensitiveData:
    """Test SEC005: Sensitive data in prompt templates."""

    def test_detects_email_in_prompt(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Process user@example.com"}],
)
"""
        assert_violation_found(source, "SEC005")

    def test_detects_ssn_in_prompt(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "SSN is 123-45-6789"}],
)
"""
        assert_violation_found(source, "SEC005")

    def test_ignores_clean_prompt(self) -> None:
        source = """
from openai import OpenAI
client = OpenAI()
client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "What is the weather today?"}],
)
"""
        assert_no_violation(source, "SEC005")
