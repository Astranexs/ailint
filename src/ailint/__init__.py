"""ailint - A static analysis linter for LLM API usage patterns in Python.

Scans Python codebases using AST analysis to detect security issues,
reliability problems, cost inefficiencies, deprecations, and best practice
violations in LLM API usage.
"""

from __future__ import annotations

from ailint.analyzer import analyze_directory, analyze_file, analyze_source
from ailint.types import Category, LintResult, RuleInfo, Severity, Violation

__version__ = "0.1.0"
__all__ = [
    "Category",
    "LintResult",
    "RuleInfo",
    "Severity",
    "Violation",
    "__version__",
    "analyze_directory",
    "analyze_file",
    "analyze_source",
]
