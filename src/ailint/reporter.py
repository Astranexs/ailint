"""Output formatting for ailint results (text, JSON, SARIF)."""

from __future__ import annotations

import json
from typing import TextIO

from ailint.types import LintResult, Severity, Violation


def format_text(result: LintResult, *, color: bool = True) -> str:
    """Format results as human-readable text."""
    if not result.violations:
        return _success_message(result, color=color)

    lines: list[str] = []
    current_file = ""

    for v in result.violations:
        if v.file_path != current_file:
            current_file = v.file_path
            if lines:
                lines.append("")
            lines.append(_colorize(current_file, "bold", color=color))

        severity_str = _severity_indicator(v.severity, color=color)
        lines.append(
            f"  {v.line}:{v.col}  {severity_str}  {v.code}  {v.message}"
        )
        if v.snippet:
            lines.append(f"    > {v.snippet}")

    lines.append("")
    lines.append(_summary_line(result, color=color))

    return "\n".join(lines)


def format_json(result: LintResult) -> str:
    """Format results as JSON."""
    data = {
        "files_scanned": result.files_scanned,
        "files_with_violations": result.files_with_violations,
        "total_violations": result.total_violations,
        "violations": [_violation_to_dict(v) for v in result.violations],
    }
    return json.dumps(data, indent=2)


def format_sarif(result: LintResult) -> str:
    """Format results as SARIF (Static Analysis Results Interchange Format)."""
    rules_map: dict[str, dict] = {}
    sarif_results: list[dict] = []

    for v in result.violations:
        if v.code not in rules_map:
            rules_map[v.code] = {
                "id": v.code,
                "name": v.rule.name,
                "shortDescription": {"text": v.rule.description},
                "fullDescription": {"text": v.rule.rationale or v.rule.description},
                "defaultConfiguration": {
                    "level": _severity_to_sarif_level(v.severity)
                },
                "helpUri": f"https://github.com/ailint-dev/ailint#rule-{v.code.lower()}",
            }

        sarif_results.append(
            {
                "ruleId": v.code,
                "level": _severity_to_sarif_level(v.severity),
                "message": {"text": v.message},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": v.file_path},
                            "region": {
                                "startLine": v.line,
                                "startColumn": v.col + 1,
                            },
                        }
                    }
                ],
            }
        )

    sarif = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "ailint",
                        "version": "0.1.0",
                        "informationUri": "https://github.com/ailint-dev/ailint",
                        "rules": list(rules_map.values()),
                    }
                },
                "results": sarif_results,
            }
        ],
    }
    return json.dumps(sarif, indent=2)


def write_report(
    result: LintResult,
    output: TextIO,
    *,
    fmt: str = "text",
    color: bool = True,
) -> None:
    """Write a formatted report to an output stream."""
    if fmt == "json":
        output.write(format_json(result))
    elif fmt == "sarif":
        output.write(format_sarif(result))
    else:
        output.write(format_text(result, color=color))
    output.write("\n")


def _violation_to_dict(v: Violation) -> dict:
    return {
        "code": v.code,
        "severity": v.severity.value,
        "message": v.message,
        "file": v.file_path,
        "line": v.line,
        "col": v.col,
        "rule_name": v.rule.name,
        "category": v.rule.category.value,
        "fix_suggestion": v.rule.fix_suggestion,
    }


def _severity_indicator(severity: Severity, *, color: bool = True) -> str:
    indicators = {
        Severity.ERROR: ("E", "red"),
        Severity.WARNING: ("W", "yellow"),
        Severity.INFO: ("I", "blue"),
    }
    letter, color_name = indicators[severity]
    if color:
        return _colorize(letter, color_name, color=True)
    return letter


def _severity_to_sarif_level(severity: Severity) -> str:
    mapping = {
        Severity.ERROR: "error",
        Severity.WARNING: "warning",
        Severity.INFO: "note",
    }
    return mapping[severity]


def _success_message(result: LintResult, *, color: bool = True) -> str:
    check = _colorize("OK", "green", color=color)
    return f"{check} No violations found ({result.files_scanned} files scanned)"


def _summary_line(result: LintResult, *, color: bool = True) -> str:
    by_sev = result.violations_by_severity()
    parts: list[str] = []

    for sev in [Severity.ERROR, Severity.WARNING, Severity.INFO]:
        count = len(by_sev.get(sev, []))
        if count:
            parts.append(f"{count} {sev.value}{'s' if count != 1 else ''}")

    summary = ", ".join(parts) if parts else "0 issues"
    return (
        f"Found {result.total_violations} violation(s) "
        f"in {result.files_with_violations} file(s) "
        f"({result.files_scanned} scanned): {summary}"
    )


def _colorize(text: str, style: str, *, color: bool = True) -> str:
    """Apply ANSI color codes."""
    if not color:
        return text
    codes = {
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "bold": "\033[1m",
    }
    reset = "\033[0m"
    code = codes.get(style, "")
    return f"{code}{text}{reset}" if code else text
