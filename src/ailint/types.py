"""Data classes for ailint violations, severities, and rule metadata."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field


class Severity(enum.Enum):
    """Violation severity levels."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

    def __str__(self) -> str:
        return self.value


class Category(enum.Enum):
    """Rule categories."""

    SECURITY = "SEC"
    RELIABILITY = "REL"
    COST = "COST"
    DEPRECATION = "DEP"
    BEST_PRACTICE = "BP"

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class RuleInfo:
    """Metadata about a single lint rule."""

    code: str
    name: str
    description: str
    category: Category
    severity: Severity
    rationale: str = ""
    fix_suggestion: str = ""

    @property
    def full_description(self) -> str:
        parts = [f"{self.code}: {self.name}", f"  {self.description}"]
        if self.rationale:
            parts.append(f"  Rationale: {self.rationale}")
        if self.fix_suggestion:
            parts.append(f"  Fix: {self.fix_suggestion}")
        return "\n".join(parts)


@dataclass(frozen=True)
class Violation:
    """A single lint violation found in source code."""

    rule: RuleInfo
    file_path: str
    line: int
    col: int
    message: str
    end_line: int | None = None
    end_col: int | None = None
    snippet: str = ""

    @property
    def code(self) -> str:
        return self.rule.code

    @property
    def severity(self) -> Severity:
        return self.rule.severity

    def format_short(self) -> str:
        return f"{self.file_path}:{self.line}:{self.col}: {self.code} {self.message}"


@dataclass
class LintResult:
    """Aggregated results from linting one or more files."""

    violations: list[Violation] = field(default_factory=list)
    files_scanned: int = 0
    files_with_violations: int = 0

    @property
    def total_violations(self) -> int:
        return len(self.violations)

    def violations_by_severity(self) -> dict[Severity, list[Violation]]:
        result: dict[Severity, list[Violation]] = {}
        for v in self.violations:
            result.setdefault(v.severity, []).append(v)
        return result

    def violations_by_category(self) -> dict[Category, list[Violation]]:
        result: dict[Category, list[Violation]] = {}
        for v in self.violations:
            result.setdefault(v.rule.category, []).append(v)
        return result

    def merge(self, other: LintResult) -> None:
        self.violations.extend(other.violations)
        self.files_scanned += other.files_scanned
        self.files_with_violations += other.files_with_violations
