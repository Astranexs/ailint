"""Reliability rules (REL) for error handling, retries, timeouts, etc."""

from __future__ import annotations

import ast

from ailint.rules import BaseRule, register_rule
from ailint.types import Category, RuleInfo, Severity, Violation


@register_rule
class REL001NoErrorHandling(BaseRule):
    """Detect API calls without try/except error handling."""

    rule_info = RuleInfo(
        code="REL001",
        name="no-error-handling",
        description="LLM API call without try/except error handling",
        category=Category.RELIABILITY,
        severity=Severity.WARNING,
        rationale=(
            "LLM API calls can fail due to rate limits, network issues, "
            "invalid inputs, or service outages. Always handle errors."
        ),
        fix_suggestion="Wrap API calls in try/except to handle APIError, RateLimitError, etc.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []
        api_calls = self._find_api_calls()

        for call in api_calls:
            if not self._is_inside_try_except(call):
                call_str = self._call_to_string(call.func) or "API call"
                violations.append(
                    self._make_violation(
                        call,
                        f"'{call_str}' called without try/except error handling",
                    )
                )

        return violations

    def _is_inside_try_except(self, target: ast.Call) -> bool:
        """Check if a call node is inside a Try block's body (not handler)."""
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Try):
                # Check if target is in the try body (not in except handlers)
                for body_node in ast.walk(ast.Module(body=node.body, type_ignores=[])):
                    if body_node is target:
                        return True
        return False


@register_rule
class REL002NoRetryLogic(BaseRule):
    """Detect API calls without retry logic."""

    rule_info = RuleInfo(
        code="REL002",
        name="no-retry-logic",
        description="LLM API call without retry logic for transient failures",
        category=Category.RELIABILITY,
        severity=Severity.INFO,
        rationale=(
            "API calls can fail transiently due to rate limits or server errors. "
            "Retry with exponential backoff for resilient applications."
        ),
        fix_suggestion=("Use tenacity, backoff, or manual retry logic with exponential backoff."),
    )

    _RETRY_DECORATORS = {"retry", "retrying", "backoff.on_exception", "with_retries"}
    _RETRY_IMPORTS = {"tenacity", "backoff", "retrying", "urllib3.util.retry"}

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        # Check if any retry library is imported
        has_retry_import = self._has_retry_import()

        if has_retry_import:
            return violations

        # Check each function containing API calls
        for node in ast.walk(self.tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                api_calls = self._find_api_calls_in(node)
                if (
                    api_calls
                    and not self._has_retry_decorator(node)
                    and not self._has_retry_loop(node)
                ):
                    violations.append(
                        self._make_violation(
                            api_calls[0],
                            f"API call in '{node.name}' has no retry logic",
                        )
                    )

        return violations

    def _has_retry_import(self) -> bool:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in self._RETRY_IMPORTS:
                        return True
            elif (
                isinstance(node, ast.ImportFrom)
                and node.module
                and any(node.module.startswith(m) for m in self._RETRY_IMPORTS)
            ):
                return True
        return False

    def _has_retry_decorator(self, func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        for dec in func.decorator_list:
            dec_str = self._call_to_string(dec if not isinstance(dec, ast.Call) else dec.func)
            if dec_str and any(r in dec_str for r in self._RETRY_DECORATORS):
                return True
        return False

    def _has_retry_loop(self, func: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """Check if the function has a for/while loop with API calls and break."""
        for node in ast.walk(func):
            if isinstance(node, (ast.For, ast.While)):
                has_api = False
                has_break = False
                for child in ast.walk(node):
                    if isinstance(child, ast.Call) and self._is_api_call(child):
                        has_api = True
                    if isinstance(child, ast.Break):
                        has_break = True
                if has_api and has_break:
                    return True
        return False

    def _find_api_calls_in(self, node: ast.AST) -> list[ast.Call]:
        return [
            child
            for child in ast.walk(node)
            if isinstance(child, ast.Call) and self._is_api_call(child)
        ]


@register_rule
class REL003NoTimeout(BaseRule):
    """Detect API calls without a timeout specified."""

    rule_info = RuleInfo(
        code="REL003",
        name="no-timeout",
        description="LLM API call without timeout parameter",
        category=Category.RELIABILITY,
        severity=Severity.WARNING,
        rationale=(
            "API calls without timeouts can hang indefinitely, blocking your "
            "application. Always specify a timeout."
        ),
        fix_suggestion="Add timeout parameter: client.chat.completions.create(..., timeout=30)",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            if not self._has_timeout(call):
                call_str = self._call_to_string(call.func) or "API call"
                violations.append(
                    self._make_violation(
                        call,
                        f"'{call_str}' called without a timeout parameter",
                    )
                )

        return violations

    def _has_timeout(self, call: ast.Call) -> bool:
        return self._get_keyword_arg(call, "timeout") is not None


@register_rule
class REL004NoRateLimiting(BaseRule):
    """Detect API calls in loops without rate limiting."""

    rule_info = RuleInfo(
        code="REL004",
        name="no-rate-limiting",
        description="API calls in a loop without rate limiting or delays",
        category=Category.RELIABILITY,
        severity=Severity.WARNING,
        rationale=(
            "Making API calls in a tight loop without rate limiting will "
            "trigger rate limit errors and waste API credits."
        ),
        fix_suggestion="Add time.sleep(), asyncio.sleep(), or a rate limiter between calls.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for node in ast.walk(self.tree):
            if isinstance(node, (ast.For, ast.While)):
                api_calls_in_loop = [
                    child
                    for child in ast.walk(node)
                    if isinstance(child, ast.Call) and self._is_api_call(child)
                ]
                if api_calls_in_loop and not self._has_delay_in_loop(node):
                    violations.append(
                        self._make_violation(
                            api_calls_in_loop[0],
                            "API call in loop without rate limiting or delay",
                        )
                    )

        return violations

    def _has_delay_in_loop(self, loop_node: ast.AST) -> bool:
        """Check if the loop body has sleep/delay calls."""
        for child in ast.walk(loop_node):
            if isinstance(child, ast.Call):
                call_str = self._call_to_string(child.func)
                if call_str and any(
                    delay in call_str
                    for delay in ["time.sleep", "asyncio.sleep", "sleep", "rate_limit"]
                ):
                    return True
        return False


@register_rule
class REL005UnboundedTokens(BaseRule):
    """Detect API calls without max_tokens limit."""

    rule_info = RuleInfo(
        code="REL005",
        name="unbounded-tokens",
        description="API call without max_tokens parameter, allowing unbounded output",
        category=Category.RELIABILITY,
        severity=Severity.INFO,
        rationale=(
            "Without max_tokens, the model may generate very long responses, "
            "increasing cost and latency unpredictably."
        ),
        fix_suggestion="Set max_tokens to a reasonable limit for your use case.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            has_max_tokens = (
                self._get_keyword_arg(call, "max_tokens") is not None
                or self._get_keyword_arg(call, "max_completion_tokens") is not None
            )
            if not has_max_tokens:
                call_str = self._call_to_string(call.func) or "API call"
                violations.append(
                    self._make_violation(
                        call,
                        f"'{call_str}' called without max_tokens limit",
                    )
                )

        return violations
