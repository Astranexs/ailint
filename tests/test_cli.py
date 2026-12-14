"""Tests for CLI interface."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ailint.cli import main

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestCLIExitCodes:
    """Test CLI exit codes."""

    def test_no_args_returns_2(self) -> None:
        assert main([]) == 2

    def test_nonexistent_path_returns_2(self) -> None:
        assert main(["/nonexistent/path"]) == 2

    def test_clean_file_returns_0(self) -> None:
        result = main([str(FIXTURES_DIR / "secure.py")])
        assert result == 0

    def test_violations_returns_1(self) -> None:
        result = main([str(FIXTURES_DIR / "unreliable.py")])
        assert result == 1


class TestCLIOptions:
    """Test CLI command-line options."""

    def test_version(self, capsys: pytest.CaptureFixture[str]) -> None:
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "0.1.0" in captured.out

    def test_list_rules(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main(["--list-rules"])
        assert result == 0
        captured = capsys.readouterr()
        assert "SEC001" in captured.out
        assert "REL001" in captured.out
        assert "COST001" in captured.out

    def test_explain_rule(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main(["--explain", "SEC001"])
        assert result == 0
        captured = capsys.readouterr()
        assert "SEC001" in captured.out
        assert "hardcoded" in captured.out.lower()

    def test_explain_unknown_rule(self) -> None:
        result = main(["--explain", "FAKE999"])
        assert result == 2

    def test_json_format(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main([str(FIXTURES_DIR / "unreliable.py"), "--format", "json"])
        assert result == 1
        captured = capsys.readouterr()
        assert '"violations"' in captured.out

    def test_sarif_format(self, capsys: pytest.CaptureFixture[str]) -> None:
        result = main([str(FIXTURES_DIR / "unreliable.py"), "--format", "sarif"])
        assert result == 1
        captured = capsys.readouterr()
        assert '"version": "2.1.0"' in captured.out

    def test_select_category(self) -> None:
        result = main([str(FIXTURES_DIR / "unreliable.py"), "--select", "COST"])
        # unreliable.py has mainly REL violations, so selecting COST only should
        # find fewer or no violations depending on the code
        assert result in (0, 1)

    def test_ignore_rule(self) -> None:
        # Ignoring all rules should give 0
        result = main(
            [
                str(FIXTURES_DIR / "unreliable.py"),
                "--ignore",
                "SEC001,REL001,REL002,REL003,REL004,REL005,COST001,COST002,COST003,COST004,"
                "DEP001,DEP002,DEP003,BP001,BP002,BP003,BP004,BP005",
            ]
        )
        assert result == 0


class TestCLIAsModule:
    """Test running ailint as a module."""

    def test_python_m_ailint(self) -> None:
        result = subprocess.run(
            [sys.executable, "-m", "ailint", "--version"],
            capture_output=True,
            text=True,
            cwd=str(Path(__file__).parent.parent),
        )
        assert result.returncode == 0
        assert "0.1.0" in result.stdout
