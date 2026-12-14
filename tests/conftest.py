"""Shared test fixtures for ailint tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from ailint.analyzer import analyze_source
from ailint.config import AilintConfig

if TYPE_CHECKING:
    from ailint.types import Violation


@pytest.fixture
def default_config() -> AilintConfig:
    """Return a default configuration with all rules enabled."""
    return AilintConfig()


def find_violations(source: str, rule_code: str) -> list[Violation]:
    """Analyze source and return only violations for a specific rule code."""
    all_violations = analyze_source(source)
    return [v for v in all_violations if v.code == rule_code]


def assert_violation_found(source: str, rule_code: str, *, min_count: int = 1) -> list[Violation]:
    """Assert that at least min_count violations are found for the given rule."""
    violations = find_violations(source, rule_code)
    assert len(violations) >= min_count, (
        f"Expected at least {min_count} {rule_code} violation(s), "
        f"got {len(violations)}"
    )
    return violations


def assert_no_violation(source: str, rule_code: str) -> None:
    """Assert that no violations are found for the given rule."""
    violations = find_violations(source, rule_code)
    assert len(violations) == 0, (
        f"Expected 0 {rule_code} violations, got {len(violations)}: "
        f"{[v.message for v in violations]}"
    )
