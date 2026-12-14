"""Configuration loading from .ailint.yml files."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class AilintConfig:
    """Parsed ailint configuration."""

    select: list[str] = field(default_factory=list)
    ignore: list[str] = field(default_factory=list)
    per_file_ignores: dict[str, list[str]] = field(default_factory=dict)
    target_providers: list[str] = field(default_factory=lambda: ["openai", "anthropic", "google"])
    max_line_length: int = 120

    def should_run_rule(self, rule_code: str) -> bool:
        """Check if a rule should be run based on select/ignore config."""
        if rule_code in self.ignore:
            return False

        if not self.select:
            return True

        category = self._extract_category(rule_code)
        return rule_code in self.select or category in self.select

    def should_ignore_for_file(self, rule_code: str, file_path: str) -> bool:
        """Check if a rule should be ignored for a specific file."""
        for pattern, ignored_rules in self.per_file_ignores.items():
            if fnmatch.fnmatch(file_path, pattern):
                if rule_code in ignored_rules:
                    return True
                category = self._extract_category(rule_code)
                if category in ignored_rules:
                    return True
        return False

    @staticmethod
    def _extract_category(rule_code: str) -> str:
        """Extract category prefix from a rule code like SEC001 -> SEC."""
        for i, ch in enumerate(rule_code):
            if ch.isdigit():
                return rule_code[:i]
        return rule_code


def load_config(config_path: str | Path | None = None) -> AilintConfig:
    """Load configuration from a YAML file.

    If no path is given, looks for .ailint.yml in the current directory.
    Returns a default config if no file is found.
    """
    if config_path is None:
        default_path = Path(".ailint.yml")
        if default_path.exists():
            config_path = default_path
        else:
            return AilintConfig()

    path = Path(config_path)
    if not path.exists():
        return AilintConfig()

    with open(path) as f:
        raw: dict[str, Any] = yaml.safe_load(f) or {}

    return AilintConfig(
        select=raw.get("select", []),
        ignore=raw.get("ignore", []),
        per_file_ignores=_parse_per_file_ignores(raw.get("per-file-ignores", {})),
        target_providers=raw.get("target-providers", ["openai", "anthropic", "google"]),
        max_line_length=raw.get("max-line-length", 120),
    )


def _parse_per_file_ignores(raw: dict[str, Any]) -> dict[str, list[str]]:
    """Parse per-file-ignores from config."""
    result: dict[str, list[str]] = {}
    if not isinstance(raw, dict):
        return result
    for pattern, rules in raw.items():
        if isinstance(rules, list):
            result[pattern] = [str(r) for r in rules]
        elif isinstance(rules, str):
            result[pattern] = [r.strip() for r in rules.split(",")]
    return result
