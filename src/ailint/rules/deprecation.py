"""Deprecation rules (DEP) for detecting outdated models, APIs, and parameters."""

from __future__ import annotations

import ast

from ailint.models import (
    DEPRECATED_API_PATTERNS,
    DEPRECATED_MODELS,
    DEPRECATED_PARAMS,
)
from ailint.rules import BaseRule, register_rule
from ailint.types import Category, RuleInfo, Severity, Violation


@register_rule
class DEP001DeprecatedModel(BaseRule):
    """Detect usage of deprecated model names."""

    rule_info = RuleInfo(
        code="DEP001",
        name="deprecated-model",
        description="Deprecated model name used in API call",
        category=Category.DEPRECATION,
        severity=Severity.WARNING,
        rationale=(
            "Deprecated models will eventually be removed and may already "
            "have degraded performance or higher latency."
        ),
        fix_suggestion="Upgrade to the recommended replacement model.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            model_arg = self._get_keyword_arg(call, "model")
            if model_arg is None:
                continue

            model_name = self._get_string_value(model_arg)
            if model_name and model_name in DEPRECATED_MODELS:
                info = DEPRECATED_MODELS[model_name]
                msg = f"Model '{model_name}' is deprecated"
                if info.replacement:
                    msg += f"; use '{info.replacement}' instead"
                violations.append(self._make_violation(model_arg, msg))

        # Also check string assignments that look like model names
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and "model" in target.id.lower():
                        val = self._get_string_value(node.value)
                        if val and val in DEPRECATED_MODELS:
                            info = DEPRECATED_MODELS[val]
                            msg = f"Deprecated model '{val}' assigned to '{target.id}'"
                            if info.replacement:
                                msg += f"; use '{info.replacement}' instead"
                            violations.append(self._make_violation(node, msg))

        return violations


@register_rule
class DEP002DeprecatedApiPattern(BaseRule):
    """Detect deprecated API call patterns."""

    rule_info = RuleInfo(
        code="DEP002",
        name="deprecated-api-pattern",
        description="Deprecated API call pattern used",
        category=Category.DEPRECATION,
        severity=Severity.WARNING,
        rationale=(
            "Old-style API patterns (e.g., openai.ChatCompletion.create) are "
            "from the pre-v1 SDK and no longer supported."
        ),
        fix_suggestion="Migrate to the new client-based API (openai>=1.0).",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                call_str = self._call_to_string(node.func)
                if call_str is None:
                    continue

                for pattern, suggestion in DEPRECATED_API_PATTERNS:
                    if call_str == pattern or call_str.endswith(pattern):
                        violations.append(
                            self._make_violation(
                                node,
                                f"Deprecated API pattern '{pattern}': {suggestion}",
                            )
                        )

        return violations


@register_rule
class DEP003DeprecatedParameter(BaseRule):
    """Detect deprecated parameters in API calls."""

    rule_info = RuleInfo(
        code="DEP003",
        name="deprecated-parameter",
        description="Deprecated parameter used in API call",
        category=Category.DEPRECATION,
        severity=Severity.WARNING,
        rationale=(
            "Some API parameters have been renamed or removed in newer versions. "
            "Using deprecated parameters may cause errors."
        ),
        fix_suggestion="Replace with the current parameter name.",
    )

    def check(self) -> list[Violation]:
        violations: list[Violation] = []

        for call in self._find_api_calls():
            for kw in call.keywords:
                if kw.arg is None:
                    continue
                for _provider, params in DEPRECATED_PARAMS.items():
                    if kw.arg in params:
                        violations.append(
                            self._make_violation(
                                kw,
                                f"Deprecated parameter '{kw.arg}': "
                                f"{params[kw.arg]}",
                            )
                        )

        return violations
