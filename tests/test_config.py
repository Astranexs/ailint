"""Tests for configuration loading."""

from __future__ import annotations

import tempfile
from pathlib import Path

from ailint.config import AilintConfig, load_config


class TestAilintConfig:
    """Test AilintConfig behavior."""

    def test_should_run_rule_all_enabled(self) -> None:
        config = AilintConfig()
        assert config.should_run_rule("SEC001")
        assert config.should_run_rule("REL003")
        assert config.should_run_rule("COST001")

    def test_should_run_rule_with_select(self) -> None:
        config = AilintConfig(select=["SEC"])
        assert config.should_run_rule("SEC001")
        assert config.should_run_rule("SEC005")
        assert not config.should_run_rule("REL001")
        assert not config.should_run_rule("COST001")

    def test_should_run_rule_with_ignore(self) -> None:
        config = AilintConfig(ignore=["SEC001", "REL002"])
        assert not config.should_run_rule("SEC001")
        assert not config.should_run_rule("REL002")
        assert config.should_run_rule("SEC002")
        assert config.should_run_rule("REL001")

    def test_should_run_rule_select_specific(self) -> None:
        config = AilintConfig(select=["SEC001", "REL001"])
        assert config.should_run_rule("SEC001")
        assert config.should_run_rule("REL001")
        assert not config.should_run_rule("SEC002")

    def test_per_file_ignores(self) -> None:
        config = AilintConfig(
            per_file_ignores={"tests/*": ["SEC001", "REL001"]}
        )
        assert config.should_ignore_for_file("SEC001", "tests/test_foo.py")
        assert config.should_ignore_for_file("REL001", "tests/test_bar.py")
        assert not config.should_ignore_for_file("SEC001", "src/app.py")
        assert not config.should_ignore_for_file("COST001", "tests/test_foo.py")


class TestLoadConfig:
    """Test config file loading."""

    def test_load_missing_file_returns_default(self) -> None:
        config = load_config("/nonexistent/.ailint.yml")
        assert config.select == []
        assert config.ignore == []

    def test_load_yaml_config(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yml", delete=False
        ) as f:
            f.write("""
select:
  - SEC
  - REL
ignore:
  - COST003
  - BP002
per-file-ignores:
  tests/*:
    - SEC001
    - REL001
target-providers:
  - openai
  - anthropic
max-line-length: 100
""")
            f.flush()
            config = load_config(f.name)

        assert config.select == ["SEC", "REL"]
        assert config.ignore == ["COST003", "BP002"]
        assert config.per_file_ignores == {"tests/*": ["SEC001", "REL001"]}
        assert config.target_providers == ["openai", "anthropic"]
        assert config.max_line_length == 100

        # Cleanup
        Path(f.name).unlink()

    def test_load_empty_yaml(self) -> None:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yml", delete=False
        ) as f:
            f.write("")
            f.flush()
            config = load_config(f.name)

        assert config.select == []
        assert config.ignore == []
        Path(f.name).unlink()
