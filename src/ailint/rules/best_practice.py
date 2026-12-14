"""Best practice rules (BP) for LLM API usage quality."""

from __future__ import annotations

import ast

from ailint.rules import BaseRule, register_rule
from ailint.types import Category, RuleInfo, Severity, Violation


@register_rule
class BP001MissingSystemMessage(BaseRule):
    """Detect chat completions without a system message."""

    rule_info = RuleInfo(
        code="BP001",
        name="missing-system-message",
        description="Chat completion call without a system message",
        category=Category.BEST_PRACTICE,
        severity=Severity.INFO,
        rationale=(
            "A system message sets the behavior and persona of the assistant. "
            "Without it, the model uses default behavior which may not match your needs."
        ),
        fix_suggestion="Add a system message: {'role': 'system', 'content': '...'}",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            call_str = self._call_to_string(call.func)
            if call_str is None:
                continue

            # Only applies to chat completions
            if not any(
                call_str.endswith(p)
                for p in ["chat.completions.create", "ChatCompletion.create"]
            ):
                continue

            messages_arg = self._get_keyword_arg(call, "messages")
            if messages_arg is None:
                continue

            if not self._has_system_message(messages_arg):
                violations.append(
                    self._make_violation(
                        call,
                        "Chat completion without a system message; "
                        "add one to control model behavior",
                    )
                )

        return violations

    def _has_system_message(self, messages_node: ast.expr) -> bool:
        """Check if a messages list contains a system role message."""
        # Case 1: Inline list of dicts
        if isinstance(messages_node, ast.List):
            for elt in messages_node.elts:
                if isinstance(elt, ast.Dict):
                    for key, value in zip(elt.keys, elt.values, strict=True):
                        if (
                            key is not None
                            and self._get_string_value(key) == "role"
                            and value is not None
                            and self._get_string_value(value) in ("system", "developer")
                        ):
                            return True
        # Case 2: Variable reference -- can't statically determine, skip
        return isinstance(messages_node, ast.Name)


@register_rule
class BP002HighTemperatureDeterministic(BaseRule):
    """Detect high temperature for tasks that should be deterministic."""

    rule_info = RuleInfo(
        code="BP002",
        name="high-temperature",
        description="Temperature > 0 may cause non-deterministic output",
        category=Category.BEST_PRACTICE,
        severity=Severity.INFO,
        rationale=(
            "For tasks requiring consistent, reproducible output "
            "(classification, extraction, structured output), "
            "use temperature=0."
        ),
        fix_suggestion="Set temperature=0 for deterministic tasks.",
    )

    HIGH_TEMP_THRESHOLD = 1.5

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            temp_arg = self._get_keyword_arg(call, "temperature")
            if temp_arg is None:
                continue

            if (
                isinstance(temp_arg, ast.Constant)
                and isinstance(temp_arg.value, (int, float))
                and temp_arg.value > self.HIGH_TEMP_THRESHOLD
            ):
                    violations.append(
                        self._make_violation(
                            temp_arg,
                            f"Temperature set to {temp_arg.value}, which is "
                            "unusually high and will produce very random output",
                        )
                    )

        return violations


@register_rule
class BP003JsonModeWithoutPrompt(BaseRule):
    """Detect JSON mode without mentioning 'json' in the prompt."""

    rule_info = RuleInfo(
        code="BP003",
        name="json-mode-without-prompt",
        description="JSON response format requested but 'json' not mentioned in prompt",
        category=Category.BEST_PRACTICE,
        severity=Severity.WARNING,
        rationale=(
            "When using response_format={'type': 'json_object'}, OpenAI requires "
            "the word 'json' to appear in the prompt. Without it the call may fail."
        ),
        fix_suggestion="Include the word 'json' or 'JSON' in your system or user message.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            if not self._requests_json_mode(call):
                continue

            if not self._prompt_mentions_json(call):
                violations.append(
                    self._make_violation(
                        call,
                        "JSON response format requested but 'json' not found "
                        "in the prompt messages",
                    )
                )

        return violations

    def _requests_json_mode(self, call: ast.Call) -> bool:
        """Check if the call requests JSON response format."""
        rf_arg = self._get_keyword_arg(call, "response_format")
        if rf_arg is None:
            return False
        # Check for {"type": "json_object"}
        for node in ast.walk(rf_arg):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and "json" in node.value.lower()
            ):
                return True
        return False

    def _prompt_mentions_json(self, call: ast.Call) -> bool:
        """Check if the prompt/messages contain the word 'json'."""
        messages_arg = self._get_keyword_arg(call, "messages")
        content_arg = self._get_keyword_arg(call, "content")

        for arg in [messages_arg, content_arg]:
            if arg is None:
                continue
            for node in ast.walk(arg):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and "json" in node.value.lower()
                ):
                    return True
        return False


@register_rule
class BP004FunctionCallingNoSchema(BaseRule):
    """Detect function calling without proper schema validation."""

    rule_info = RuleInfo(
        code="BP004",
        name="function-calling-no-schema",
        description="Function calling / tools used without schema validation on the result",
        category=Category.BEST_PRACTICE,
        severity=Severity.INFO,
        rationale=(
            "When using function calling or tools, the model may return "
            "arguments that don't match the schema. Validate the output."
        ),
        fix_suggestion="Validate function call arguments with pydantic, jsonschema, or manual checks.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            tools_arg = self._get_keyword_arg(call, "tools")
            functions_arg = self._get_keyword_arg(call, "functions")

            if tools_arg is None and functions_arg is None:
                continue

            # Check if the function containing this call does any
            # json.loads or validation after the call
            parent_func = self._find_parent_function(call)
            if parent_func and not self._has_validation_after(parent_func, call):
                violations.append(
                    self._make_violation(
                        call,
                        "Function calling used but no schema validation found "
                        "for the returned arguments",
                    )
                )

        return violations

    def _find_parent_function(
        self, target: ast.Call
    ) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
        """Find the function containing a given call node."""
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for child in ast.walk(node):
                    if child is target:
                        return node
        return None

    def _has_validation_after(
        self,
        func: ast.FunctionDef | ast.AsyncFunctionDef,
        call: ast.Call,
    ) -> bool:
        """Check if there is validation logic after the API call."""
        found_call = False
        for node in ast.walk(func):
            if node is call:
                found_call = True
                continue
            if found_call and isinstance(node, ast.Call):
                call_str = self._call_to_string(node.func)
                if call_str and any(
                    v in call_str
                    for v in [
                        "json.loads",
                        "json_loads",
                        "validate",
                        "model_validate",
                        "parse_obj",
                        "jsonschema.validate",
                        "TypeAdapter",
                    ]
                ):
                    return True
        return False


@register_rule
class BP005NoModelFallback(BaseRule):
    """Detect missing model fallback strategy."""

    rule_info = RuleInfo(
        code="BP005",
        name="no-model-fallback",
        description="No model fallback strategy for API calls",
        category=Category.BEST_PRACTICE,
        severity=Severity.INFO,
        rationale=(
            "If a specific model is unavailable or rate-limited, having a "
            "fallback model prevents total failure."
        ),
        fix_suggestion="Implement a fallback: try a primary model, fall back to an alternative.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        # Find functions with API calls
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                api_calls = [
                    child
                    for child in ast.walk(node)
                    if isinstance(child, ast.Call) and self._is_api_call(child)
                ]
                if len(api_calls) == 1:
                    # Single API call in function - check for fallback pattern
                    call = api_calls[0]
                    model_arg = self._get_keyword_arg(call, "model")
                    if (
                        model_arg
                        and isinstance(model_arg, ast.Constant)
                        and not self._has_fallback_pattern(node, call)
                    ):
                        violations.append(
                            self._make_violation(
                                call,
                                f"Single API call in '{node.name}' with hardcoded "
                                "model and no fallback strategy",
                            )
                        )

        return violations

    def _has_fallback_pattern(
        self,
        func: ast.FunctionDef | ast.AsyncFunctionDef,
        call: ast.Call,
    ) -> bool:
        """Check if the function has a fallback pattern around the call."""
        # Pattern 1: Try/except with another API call in the except handler
        for node in ast.walk(func):
            if isinstance(node, ast.Try):
                has_call_in_body = False
                has_call_in_handler = False

                for body_child in ast.walk(
                    ast.Module(body=node.body, type_ignores=[])
                ):
                    if body_child is call:
                        has_call_in_body = True

                for handler in node.handlers:
                    for handler_child in ast.walk(handler):
                        if (
                            isinstance(handler_child, ast.Call)
                            and self._is_api_call(handler_child)
                        ):
                            has_call_in_handler = True

                if has_call_in_body and has_call_in_handler:
                    return True

        # Pattern 2: Models list iteration
        for node in ast.walk(func):
            if isinstance(node, ast.For):
                for child in ast.walk(node):
                    if isinstance(child, ast.Call) and self._is_api_call(child):
                        return True

        return False
