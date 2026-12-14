"""Cost rules (COST) for detecting wasteful API usage patterns."""

from __future__ import annotations

import ast

from ailint.models import get_model_info, is_expensive_model
from ailint.rules import BaseRule, register_rule
from ailint.types import Category, RuleInfo, Severity, Violation


@register_rule
class COST001ExpensiveModel(BaseRule):
    """Detect expensive model used where a cheaper one may suffice."""

    rule_info = RuleInfo(
        code="COST001",
        name="expensive-model",
        description="Expensive model used; consider whether a cheaper alternative works",
        category=Category.COST,
        severity=Severity.INFO,
        rationale=(
            "Models like gpt-4, gpt-4-turbo, and claude-3-opus are significantly "
            "more expensive. For many tasks, cheaper models produce equivalent results."
        ),
        fix_suggestion=(
            "Consider gpt-4o-mini, claude-3-haiku, or gemini-1.5-flash for "
            "simpler tasks like classification, extraction, or summarization."
        ),
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            model_arg = self._get_keyword_arg(call, "model")
            if model_arg is None:
                continue

            model_name = self._get_string_value(model_arg)
            if model_name and is_expensive_model(model_name):
                info = get_model_info(model_name)
                tier_label = info.cost_tier.value if info else "high"
                violations.append(
                    self._make_violation(
                        model_arg,
                        f"Model '{model_name}' is in the {tier_label} cost tier; "
                        "consider a cheaper alternative if the task allows it",
                    )
                )

        return violations


@register_rule
class COST002HighMaxTokens(BaseRule):
    """Detect unnecessarily high max_tokens values."""

    rule_info = RuleInfo(
        code="COST002",
        name="high-max-tokens",
        description="max_tokens set very high, which may waste tokens and increase cost",
        category=Category.COST,
        severity=Severity.INFO,
        rationale=(
            "Setting max_tokens very high (>4096) means you're prepared to pay "
            "for a very long response. Set it to what you actually need."
        ),
        fix_suggestion="Set max_tokens to the expected response length plus a margin.",
    )

    HIGH_TOKEN_THRESHOLD = 4096

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            max_tokens_arg = self._get_keyword_arg(call, "max_tokens")
            if max_tokens_arg is None:
                max_tokens_arg = self._get_keyword_arg(call, "max_completion_tokens")
            if max_tokens_arg is None:
                continue

            if (
                isinstance(max_tokens_arg, ast.Constant)
                and isinstance(max_tokens_arg.value, int)
                and max_tokens_arg.value > self.HIGH_TOKEN_THRESHOLD
            ):
                violations.append(
                    self._make_violation(
                        max_tokens_arg,
                        f"max_tokens set to {max_tokens_arg.value}, which is "
                        f"above the {self.HIGH_TOKEN_THRESHOLD} threshold",
                    )
                )

        return violations


@register_rule
class COST003NoStreaming(BaseRule):
    """Detect large expected outputs without streaming enabled."""

    rule_info = RuleInfo(
        code="COST003",
        name="no-streaming",
        description="Large max_tokens without streaming enabled",
        category=Category.COST,
        severity=Severity.INFO,
        rationale=(
            "For large outputs, streaming reduces time-to-first-token "
            "and improves perceived performance."
        ),
        fix_suggestion="Add stream=True for responses expected to be long.",
    )

    STREAMING_THRESHOLD = 2048

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            max_tokens_arg = self._get_keyword_arg(call, "max_tokens")
            if max_tokens_arg is None:
                max_tokens_arg = self._get_keyword_arg(call, "max_completion_tokens")
            if max_tokens_arg is None:
                continue

            if (
                isinstance(max_tokens_arg, ast.Constant)
                and isinstance(max_tokens_arg.value, int)
                and max_tokens_arg.value > self.STREAMING_THRESHOLD
            ):
                stream_arg = self._get_keyword_arg(call, "stream")
                if stream_arg is None or (
                        isinstance(stream_arg, ast.Constant)
                        and stream_arg.value is not True
                    ):
                        violations.append(
                            self._make_violation(
                                call,
                                f"max_tokens is {max_tokens_arg.value} but streaming "
                                "is not enabled",
                            )
                        )

        return violations


@register_rule
class COST004RepeatedIdenticalCalls(BaseRule):
    """Detect repeated identical API calls that should be cached."""

    rule_info = RuleInfo(
        code="COST004",
        name="repeated-identical-calls",
        description="Identical API call made multiple times; consider caching",
        category=Category.COST,
        severity=Severity.WARNING,
        rationale=(
            "Making the same API call multiple times with identical parameters "
            "wastes tokens and money. Cache results instead."
        ),
        fix_suggestion="Use functools.lru_cache, a dict cache, or a caching library.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []
        seen_calls: dict[str, ast.Call] = {}

        api_calls = self._find_api_calls()

        for call in api_calls:
            # Build a signature from the call
            sig = self._call_signature(call)
            if sig is None:
                continue

            if sig in seen_calls:
                violations.append(
                    self._make_violation(
                        call,
                        "This API call appears identical to one on line "
                        f"{seen_calls[sig].lineno}; consider caching the result",
                    )
                )
            else:
                seen_calls[sig] = call

        return violations

    def _call_signature(self, call: ast.Call) -> str | None:
        """Create a rough signature of a call for deduplication."""
        func_str = self._call_to_string(call.func)
        if func_str is None:
            return None

        parts = [func_str]
        for kw in sorted(call.keywords, key=lambda k: k.arg or ""):
            if kw.arg is None:
                continue
            serialized = self._serialize_node(kw.value)
            parts.append(f"{kw.arg}={serialized}")
        return "|".join(parts)

    def _serialize_node(self, node: ast.expr) -> str:
        """Recursively serialize an AST node to a comparable string."""
        if isinstance(node, ast.Constant):
            return repr(node.value)
        if isinstance(node, ast.List):
            items = ",".join(self._serialize_node(e) for e in node.elts)
            return f"[{items}]"
        if isinstance(node, ast.Dict):
            pairs: list[str] = []
            for k, v in zip(node.keys, node.values, strict=True):
                k_str = self._serialize_node(k) if k is not None else "**"
                v_str = self._serialize_node(v) if v is not None else "?"
                pairs.append(f"{k_str}:{v_str}")
            return "{" + ",".join(pairs) + "}"
        if isinstance(node, ast.Name):
            return f"name({node.id})"
        return f"<{type(node).__name__}>"
