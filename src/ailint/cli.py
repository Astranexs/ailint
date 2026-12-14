"""CLI interface for ailint with rich output."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ailint.analyzer import analyze_directory, analyze_file
from ailint.config import AilintConfig, load_config
from ailint.reporter import write_report
from ailint.rules import get_all_rules, get_rule
from ailint.types import LintResult


def main(argv: list[str] | None = None) -> int:
    """Main CLI entry point.

    Returns:
        Exit code: 0 if no errors, 1 if violations found, 2 for usage errors.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.explain:
        return _handle_explain(args.explain)

    if args.list_rules:
        return _handle_list_rules()

    if not args.paths:
        parser.print_help()
        return 2

    # Load configuration
    config = _build_config(args)

    # Run analysis
    result = LintResult()

    for path_str in args.paths:
        path = Path(path_str)
        if path.is_file():
            file_result = analyze_file(path, config)
            result.merge(file_result)
        elif path.is_dir():
            dir_result = analyze_directory(path, config)
            result.merge(dir_result)
        else:
            print(f"Error: Path not found: {path}", file=sys.stderr)
            return 2

    # Output results
    color = not args.no_color and sys.stdout.isatty()
    write_report(result, sys.stdout, fmt=args.format, color=color)

    # Return exit code based on violations
    if result.total_violations > 0:
        return 1
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ailint",
        description="A static analysis linter for LLM API usage patterns in Python",
        epilog="Examples:\n"
        "  ailint .                     Scan current directory\n"
        "  ailint app.py                Scan a specific file\n"
        "  ailint . --format json       Output as JSON\n"
        "  ailint . --select SEC        Only security rules\n"
        "  ailint --explain SEC001      Explain a rule\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "paths",
        nargs="*",
        help="Files or directories to scan",
    )

    parser.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="text",
        help="Output format (default: text)",
    )

    parser.add_argument(
        "--select",
        help="Only run specific rules or categories (comma-separated)",
    )

    parser.add_argument(
        "--ignore",
        help="Ignore specific rules (comma-separated)",
    )

    parser.add_argument(
        "--config",
        help="Path to config file (default: .ailint.yml)",
    )

    parser.add_argument(
        "--explain",
        metavar="RULE",
        help="Show detailed explanation of a rule",
    )

    parser.add_argument(
        "--list-rules",
        action="store_true",
        help="List all available rules",
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="ailint 0.1.0",
    )

    return parser


def _build_config(args: argparse.Namespace) -> AilintConfig:
    """Build config from file + CLI overrides."""
    config = load_config(args.config)

    if args.select:
        config.select = [s.strip() for s in args.select.split(",")]

    if args.ignore:
        config.ignore = [s.strip() for s in args.ignore.split(",")]

    return config


def _handle_explain(rule_code: str) -> int:
    """Print a detailed explanation of a rule."""
    rule_cls = get_rule(rule_code.upper())
    if rule_cls is None:
        print(f"Error: Unknown rule '{rule_code}'", file=sys.stderr)
        print("Use --list-rules to see all available rules.", file=sys.stderr)
        return 2

    info = rule_cls.rule_info
    print(f"\n{info.code}: {info.name}")
    print(f"  Category: {info.category.value}")
    print(f"  Severity: {info.severity.value}")
    print(f"  Description: {info.description}")
    if info.rationale:
        print(f"  Rationale: {info.rationale}")
    if info.fix_suggestion:
        print(f"  Fix: {info.fix_suggestion}")
    print()
    return 0


def _handle_list_rules() -> int:
    """Print all available rules."""
    rules = get_all_rules()

    # Group by category
    by_category: dict[str, list[tuple[str, str, str]]] = {}
    for code, cls in sorted(rules.items()):
        cat = cls.rule_info.category.value
        by_category.setdefault(cat, []).append(
            (code, cls.rule_info.name, cls.rule_info.description)
        )

    category_names = {
        "SEC": "Security",
        "REL": "Reliability",
        "COST": "Cost",
        "DEP": "Deprecation",
        "BP": "Best Practice",
    }

    for cat in ["SEC", "REL", "COST", "DEP", "BP"]:
        if cat not in by_category:
            continue
        print(f"\n{category_names.get(cat, cat)} Rules:")
        for code, name, desc in by_category[cat]:
            print(f"  {code:8s} {name:35s} {desc}")

    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
