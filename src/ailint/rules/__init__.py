"""Rule registry and base classes for ailint rules."""

from __future__ import annotations

import ast
from abc import ABC, abstractmethod

from ailint.types import Category, RuleInfo, Severity, Violation

# Global rule registry
_RULE_REGISTRY: dict[str, type[BaseRule]] = {}


class BaseRule(ABC):
    """Base class for all ailint rules.

    Each rule must define:
    - rule_info: class-level RuleInfo describing the rule
    - check(): method that analyzes the AST and returns violations
    """

    rule_info: RuleInfo

    def __init__(self, file_path: str, source: str, tree: ast.Module) -> None:
        self.file_path = file_path
        self.source = source
        self.tree = tree
        self._source_lines = source.splitlines()

    @abstractmethod
    def check(self) -> list[Violation]:
        """Run this rule against the parsed AST and return any violations."""
        ...

    def _make_violation(
        self,
        node: ast.AST,
        message: str,
        end_node: ast.AST | None = None,
    ) -> Violation:
        """Create a Violation from an AST node."""
        line = getattr(node, "lineno", 0)
        col = getattr(node, "col_offset", 0)
        end_line = getattr(end_node or node, "end_lineno", None)
        end_col = getattr(end_node or node, "end_col_offset", None)

        snippet = ""
        if 0 < line <= len(self._source_lines):
            snippet = self._source_lines[line - 1].strip()

        return Violation(
            rule=self.rule_info,
            file_path=self.file_path,
            line=line,
            col=col,
            message=message,
            end_line=end_line,
            end_col=end_col,
            snippet=snippet,
        )

    def _get_string_value(self, node: ast.AST) -> str | None:
        """Extract a string value from a Constant node."""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return None

    def _is_api_call(self, node: ast.Call) -> bool:
        """Check if a Call node looks like an LLM API call."""
        call_str = self._call_to_string(node.func)
        if call_str is None:
            return False
        api_patterns = [
            "chat.completions.create",
            "completions.create",
            "messages.create",
            "generate_content",
            "Completion.create",
            "ChatCompletion.create",
            "embeddings.create",
        ]
        return any(call_str.endswith(p) for p in api_patterns)

    def _call_to_string(self, node: ast.AST) -> str | None:
        """Convert an attribute chain to a dotted string."""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            parent = self._call_to_string(node.value)
            if parent:
                return f"{parent}.{node.attr}"
        return None

    def _find_all_calls(self) -> list[ast.Call]:
        """Find all Call nodes in the AST."""
        calls: list[ast.Call] = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                calls.append(node)
        return calls

    def _find_api_calls(self) -> list[ast.Call]:
        """Find all LLM API Call nodes in the AST."""
        return [c for c in self._find_all_calls() if self._is_api_call(c)]

    def _get_keyword_arg(self, call: ast.Call, name: str) -> ast.expr | None:
        """Get a keyword argument from a Call node by name."""
        for kw in call.keywords:
            if kw.arg == name:
                return kw.value
        return None

    def _node_is_inside(
        self, target: ast.AST, container_type: type
    ) -> ast.AST | None:
        """Check if a node is nested inside a specific container type.

        Returns the container node if found, else None.
        """
        for node in ast.walk(self.tree):
            if isinstance(node, container_type):
                for child in ast.walk(node):
                    if child is target:
                        return node
        return None


def register_rule(rule_cls: type[BaseRule]) -> type[BaseRule]:
    """Decorator to register a rule class in the global registry."""
    _RULE_REGISTRY[rule_cls.rule_info.code] = rule_cls
    return rule_cls


def get_all_rules() -> dict[str, type[BaseRule]]:
    """Return all registered rules."""
    return dict(_RULE_REGISTRY)


def get_rules_by_category(category: Category) -> dict[str, type[BaseRule]]:
    """Return rules filtered by category."""
    return {
        code: cls
        for code, cls in _RULE_REGISTRY.items()
        if cls.rule_info.category == category
    }


def get_rule(code: str) -> type[BaseRule] | None:
    """Look up a rule by its code."""
    return _RULE_REGISTRY.get(code)


# Re-export for convenience
__all__ = [
    "BaseRule",
    "Category",
    "RuleInfo",
    "Severity",
    "Violation",
    "get_all_rules",
    "get_rule",
    "get_rules_by_category",
    "register_rule",
]
