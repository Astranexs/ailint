"""Main analyzer - walks Python AST and applies rules."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

# Force rule registration by importing all rule modules
import ailint.rules.best_practice as _bp  # noqa: F401
import ailint.rules.cost as _cost  # noqa: F401
import ailint.rules.deprecation as _dep  # noqa: F401
import ailint.rules.reliability as _rel  # noqa: F401
import ailint.rules.security as _sec  # noqa: F401
from ailint.config import AilintConfig
from ailint.rules import BaseRule, get_all_rules
from ailint.types import LintResult, Violation

# Default directories / files to skip
_DEFAULT_EXCLUDES = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "dist",
    "build",
    ".eggs",
    "*.egg-info",
}


def analyze_file(
    file_path: str | Path,
    config: AilintConfig | None = None,
) -> LintResult:
    """Analyze a single Python file and return lint results.

    Args:
        file_path: Path to the Python file to analyze.
        config: Optional configuration to filter rules.

    Returns:
        LintResult with all violations found.
    """
    if config is None:
        config = AilintConfig()

    path = Path(file_path)
    result = LintResult(files_scanned=1)

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Warning: Could not read {path}: {exc}", file=sys.stderr)
        return result

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        print(f"Warning: Syntax error in {path}: {exc}", file=sys.stderr)
        return result

    violations = _run_rules(str(path), source, tree, config)

    if violations:
        result.violations = violations
        result.files_with_violations = 1

    return result


def analyze_source(
    source: str,
    file_path: str = "<string>",
    config: AilintConfig | None = None,
) -> list[Violation]:
    """Analyze a source string directly. Useful for testing.

    Args:
        source: Python source code to analyze.
        file_path: Optional file path for violation reports.
        config: Optional configuration to filter rules.

    Returns:
        List of violations found.
    """
    if config is None:
        config = AilintConfig()

    tree = ast.parse(source, filename=file_path)
    return _run_rules(file_path, source, tree, config)


def analyze_directory(
    directory: str | Path,
    config: AilintConfig | None = None,
) -> LintResult:
    """Analyze all Python files in a directory recursively.

    Args:
        directory: Root directory to scan.
        config: Optional configuration to filter rules.

    Returns:
        Aggregated LintResult.
    """
    if config is None:
        config = AilintConfig()

    result = LintResult()
    root = Path(directory)

    for py_file in _find_python_files(root):
        file_result = analyze_file(py_file, config)
        result.merge(file_result)

    return result


def _run_rules(
    file_path: str,
    source: str,
    tree: ast.Module,
    config: AilintConfig,
) -> list[Violation]:
    """Run all applicable rules against a parsed AST."""
    violations: list[Violation] = []
    all_rules = get_all_rules()

    for code, rule_cls in all_rules.items():
        if not config.should_run_rule(code):
            continue
        if config.should_ignore_for_file(code, file_path):
            continue

        rule: BaseRule = rule_cls(file_path, source, tree)
        try:
            rule_violations = rule.check()
            violations.extend(rule_violations)
        except Exception as exc:
            print(
                f"Warning: Rule {code} failed on {file_path}: {exc}",
                file=sys.stderr,
            )

    violations.sort(key=lambda v: (v.file_path, v.line, v.col))
    return violations


def _find_python_files(root: Path) -> list[Path]:
    """Find all .py files under a directory, respecting exclusions."""
    files: list[Path] = []

    if root.is_file():
        if root.suffix == ".py":
            files.append(root)
        return files

    for item in sorted(root.iterdir()):
        if item.name in _DEFAULT_EXCLUDES:
            continue
        if item.name.endswith(".egg-info"):
            continue
        if item.is_dir():
            files.extend(_find_python_files(item))
        elif item.is_file() and item.suffix == ".py":
            files.append(item)

    return files
