"""Security rules (SEC) for detecting API key leaks, prompt injection, etc."""

from __future__ import annotations

import ast
import re

from ailint.rules import BaseRule, register_rule
from ailint.types import Category, RuleInfo, Severity, Violation

# Patterns that look like API keys
_API_KEY_PATTERNS = [
    re.compile(r"sk-[a-zA-Z0-9]{20,}"),  # OpenAI keys
    re.compile(r"sk-proj-[a-zA-Z0-9]{20,}"),  # OpenAI project keys
    re.compile(r"sk-ant-[a-zA-Z0-9]{20,}"),  # Anthropic keys
    re.compile(r"AIza[a-zA-Z0-9_-]{35}"),  # Google API keys
    re.compile(r"key-[a-zA-Z0-9]{32,}"),  # Generic API keys
]

# Variable names likely to hold API keys
_KEY_VAR_NAMES = {
    "api_key",
    "apikey",
    "api_secret",
    "secret_key",
    "openai_api_key",
    "anthropic_api_key",
    "google_api_key",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "GOOGLE_API_KEY",
}

# Sensitive data patterns for SEC005
_SENSITIVE_PATTERNS = [
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"), "email address"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "SSN pattern"),
    (re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"), "credit card number"),
    (re.compile(r"\b(?:\+1)?[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"), "phone number"),
]


@register_rule
class SEC001HardcodedApiKey(BaseRule):
    """Detect hardcoded API keys in source code."""

    rule_info = RuleInfo(
        code="SEC001",
        name="hardcoded-api-key",
        description="Hardcoded API key detected in source code",
        category=Category.SECURITY,
        severity=Severity.ERROR,
        rationale=(
            "API keys in source code can be leaked through version control, "
            "logs, or error messages. Use environment variables instead."
        ),
        fix_suggestion="Use os.environ['API_KEY'] or a secrets manager.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for node in ast.walk(self.tree):
            # Check assignments: api_key = "sk-..."
            if isinstance(node, ast.Assign):
                self._check_assignment(node, violations)

            # Check keyword arguments: OpenAI(api_key="sk-...")
            elif isinstance(node, ast.Call):
                self._check_call_kwargs(node, violations)

            # Check attribute assignments: openai.api_key = "sk-..."
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Attribute):
                self._check_attribute_assign(node, violations)

        return violations

    def _check_assignment(self, node: ast.Assign, violations: list[Violation]) -> None:
        for target in node.targets:
            var_name = None
            if isinstance(target, ast.Name):
                var_name = target.id
            elif isinstance(target, ast.Attribute):
                var_name = target.attr

            if var_name and var_name.lower() in {n.lower() for n in _KEY_VAR_NAMES}:
                val = self._get_string_value(node.value)
                if val and self._looks_like_key(val):
                    violations.append(
                        self._make_violation(
                            node,
                            f"Hardcoded API key assigned to '{var_name}'",
                        )
                    )

            # Also check if the value looks like a key regardless of var name
            val = self._get_string_value(node.value)
            if (
                val
                and self._looks_like_key(val)
                and var_name
                and var_name.lower() not in {n.lower() for n in _KEY_VAR_NAMES}
            ):
                violations.append(
                    self._make_violation(
                        node,
                        f"String value looks like an API key in assignment to '{var_name}'",
                    )
                )

    def _check_call_kwargs(self, node: ast.Call, violations: list[Violation]) -> None:
        for kw in node.keywords:
            if kw.arg and kw.arg.lower() in {"api_key", "apikey", "secret", "secret_key"}:
                val = self._get_string_value(kw.value)
                if val and self._looks_like_key(val):
                    violations.append(
                        self._make_violation(
                            kw,
                            f"Hardcoded API key in '{kw.arg}' keyword argument",
                        )
                    )

    def _check_attribute_assign(self, node: ast.Assign, violations: list[Violation]) -> None:
        target = node.targets[0]
        if isinstance(target, ast.Attribute) and target.attr.lower() in {
            "api_key",
            "apikey",
        }:
            val = self._get_string_value(node.value)
            if val and self._looks_like_key(val):
                violations.append(
                    self._make_violation(
                        node,
                        f"Hardcoded API key assigned to attribute '{target.attr}'",
                    )
                )

    @staticmethod
    def _looks_like_key(value: str) -> bool:
        return any(p.search(value) for p in _API_KEY_PATTERNS)


@register_rule
class SEC002UnsanitizedUserInput(BaseRule):
    """Detect user input passed directly into prompts without sanitization."""

    rule_info = RuleInfo(
        code="SEC002",
        name="unsanitized-user-input",
        description="User input passed directly into prompt without sanitization",
        category=Category.SECURITY,
        severity=Severity.WARNING,
        rationale=(
            "Passing raw user input into LLM prompts can enable prompt injection attacks. "
            "Sanitize or validate user input before including it in prompts."
        ),
        fix_suggestion="Validate and sanitize user input before including in prompts.",
    )

    # Names that suggest user input
    _USER_INPUT_NAMES = {
        "user_input",
        "user_message",
        "user_query",
        "user_prompt",
        "user_text",
        "query",
        "request_body",
        "form_data",
        "request_text",
        "input_text",
        "raw_input",
        "user_data",
    }

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            self._check_fstring_in_messages(call, violations)
            self._check_format_in_messages(call, violations)

        return violations

    def _check_fstring_in_messages(self, call: ast.Call, violations: list[Violation]) -> None:
        """Check for f-strings containing user input in message content."""
        messages_arg = self._get_keyword_arg(call, "messages")
        content_arg = self._get_keyword_arg(call, "content")
        prompt_arg = self._get_keyword_arg(call, "prompt")

        for arg in [messages_arg, content_arg, prompt_arg]:
            if arg is None:
                continue
            for node in ast.walk(arg):
                if isinstance(node, ast.JoinedStr):
                    for value in node.values:
                        if isinstance(value, ast.FormattedValue):
                            name = self._extract_name(value.value)
                            if name and name.lower() in self._USER_INPUT_NAMES:
                                violations.append(
                                    self._make_violation(
                                        call,
                                        f"User input variable '{name}' used directly in prompt "
                                        "via f-string",
                                    )
                                )

    def _check_format_in_messages(self, call: ast.Call, violations: list[Violation]) -> None:
        """Check for .format() calls with user input in messages."""
        messages_arg = self._get_keyword_arg(call, "messages")
        content_arg = self._get_keyword_arg(call, "content")
        prompt_arg = self._get_keyword_arg(call, "prompt")

        for arg in [messages_arg, content_arg, prompt_arg]:
            if arg is None:
                continue
            for node in ast.walk(arg):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "format"
                ):
                    for format_arg in node.args:
                        name = self._extract_name(format_arg)
                        if name and name.lower() in self._USER_INPUT_NAMES:
                            violations.append(
                                self._make_violation(
                                    call,
                                    f"User input variable '{name}' used directly in "
                                    "prompt via .format()",
                                )
                            )
                    for kw in node.keywords:
                        name = self._extract_name(kw.value)
                        if name and name.lower() in self._USER_INPUT_NAMES:
                            violations.append(
                                self._make_violation(
                                    call,
                                    f"User input variable '{name}' used directly in "
                                    "prompt via .format()",
                                )
                            )

    @staticmethod
    def _extract_name(node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        return None


@register_rule
class SEC003NoOutputValidation(BaseRule):
    """Detect API responses used without output validation."""

    rule_info = RuleInfo(
        code="SEC003",
        name="no-output-validation",
        description="API response used without output validation",
        category=Category.SECURITY,
        severity=Severity.INFO,
        rationale=(
            "LLM outputs can contain unexpected content including code, "
            "formatting, or instructions. Validate responses before using them."
        ),
        fix_suggestion="Add validation/sanitization of LLM output before use.",
    )

    _DANGEROUS_USES = {"exec", "eval", "subprocess.run", "subprocess.call", "os.system"}

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        # Find variables that hold API responses
        response_vars: set[str] = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if (
                        isinstance(target, ast.Name)
                        and isinstance(node.value, ast.Call)
                        and self._is_api_call(node.value)
                    ):
                        response_vars.add(target.id)

        # Check if response content is used in dangerous functions
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                call_str = self._call_to_string(node.func)
                if call_str and call_str in self._DANGEROUS_USES:
                    for arg in node.args:
                        if self._uses_response_var(arg, response_vars):
                            violations.append(
                                self._make_violation(
                                    node,
                                    f"API response content passed to dangerous function "
                                    f"'{call_str}' without validation",
                                )
                            )

        return violations

    def _uses_response_var(self, node: ast.AST, response_vars: set[str]) -> bool:
        """Check if a node references any response variable."""
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and child.id in response_vars:
                return True
            if isinstance(child, ast.Attribute):
                name = self._extract_root_name(child)
                if name in response_vars:
                    return True
        return False

    @staticmethod
    def _extract_root_name(node: ast.Attribute) -> str:
        """Walk attribute chain to find the root Name."""
        current: ast.expr = node
        while isinstance(current, ast.Attribute):
            current = current.value
        if isinstance(current, ast.Name):
            return current.id
        return ""


@register_rule
class SEC004ApiKeyInFString(BaseRule):
    """Detect API keys used in string formatting or f-strings."""

    rule_info = RuleInfo(
        code="SEC004",
        name="api-key-in-fstring",
        description="API key variable used in string formatting or f-string",
        category=Category.SECURITY,
        severity=Severity.ERROR,
        rationale=(
            "Including API keys in formatted strings risks logging them, "
            "displaying them in error messages, or sending them in requests."
        ),
        fix_suggestion="Never include API keys in formatted strings or log messages.",
    )

    _KEY_NAMES = {"api_key", "apikey", "secret_key", "api_secret", "token", "auth_token"}

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for node in ast.walk(self.tree):
            # Check f-strings
            if isinstance(node, ast.JoinedStr):
                for value in node.values:
                    if isinstance(value, ast.FormattedValue):
                        name = self._extract_name(value.value)
                        if name and name.lower() in self._KEY_NAMES:
                            violations.append(
                                self._make_violation(
                                    node,
                                    f"API key variable '{name}' used in f-string",
                                )
                            )

            # Check .format() calls
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "format"
            ):
                for arg in node.args:
                    name = self._extract_name(arg)
                    if name and name.lower() in self._KEY_NAMES:
                        violations.append(
                            self._make_violation(
                                node,
                                f"API key variable '{name}' used in .format()",
                            )
                        )

            # Check % formatting
            if (
                isinstance(node, ast.BinOp)
                and isinstance(node.op, ast.Mod)
                and isinstance(node.right, ast.Tuple)
            ):
                for elt in node.right.elts:
                    name = self._extract_name(elt)
                    if name and name.lower() in self._KEY_NAMES:
                        violations.append(
                            self._make_violation(
                                node,
                                f"API key variable '{name}' used in % formatting",
                            )
                        )

        return violations

    @staticmethod
    def _extract_name(node: ast.AST) -> str | None:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        return None


@register_rule
class SEC005SensitiveDataInPrompt(BaseRule):
    """Detect sensitive data patterns in prompt templates."""

    rule_info = RuleInfo(
        code="SEC005",
        name="sensitive-data-in-prompt",
        description="Potential sensitive data (email, SSN, etc.) in prompt template",
        category=Category.SECURITY,
        severity=Severity.WARNING,
        rationale=(
            "Including sensitive data like emails, SSNs, or credit card numbers "
            "in prompts sends them to third-party API providers."
        ),
        fix_suggestion="Remove or mask sensitive data before including in prompts.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            # Check string arguments to the API call
            for node in ast.walk(call):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    for pattern, data_type in _SENSITIVE_PATTERNS:
                        if pattern.search(node.value):
                            violations.append(
                                self._make_violation(
                                    node,
                                    f"Potential {data_type} found in prompt string",
                                )
                            )
                            break  # One violation per string

        return violations
