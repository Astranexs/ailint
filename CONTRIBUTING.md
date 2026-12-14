# Contributing to ailint

Thank you for considering contributing to ailint! This document provides guidelines and instructions for contributing.

## Development Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/Astranexs/ailint.git
   cd ailint
   ```

2. Install in development mode:
   ```bash
   pip install -e ".[dev]"
   ```

3. Run the test suite:
   ```bash
   python -m pytest tests/ -v
   ```

4. Run the linter on itself:
   ```bash
   ruff check src/ tests/
   ```

## Adding a New Rule

1. **Choose a category and code**: Follow the naming convention (e.g., `SEC006`, `REL006`)

2. **Create the rule class** in the appropriate file under `src/ailint/rules/`:
   ```python
   @register_rule
   class SEC006YourRule(BaseRule):
       rule_info = RuleInfo(
           code="SEC006",
           name="your-rule-name",
           description="Short description",
           category=Category.SECURITY,
           severity=Severity.WARNING,
           rationale="Why this matters...",
           fix_suggestion="How to fix it...",
       )

       def check(self) -> list[Violation]:
           violations = []
           # Your AST analysis logic here
           return violations
   ```

3. **Write tests** in the corresponding test file:
   ```python
   class TestSEC006YourRule:
       def test_detects_the_pattern(self) -> None:
           source = '''
   # Code that should trigger the rule
   '''
           assert_violation_found(source, "SEC006")

       def test_ignores_safe_code(self) -> None:
           source = '''
   # Code that should NOT trigger the rule
   '''
           assert_no_violation(source, "SEC006")
   ```

4. **Update the README** with the new rule in the rules table

5. **Run the full test suite** to make sure nothing broke

## Code Style

- Use type annotations for all function signatures
- Follow the existing patterns in the codebase
- Run `ruff check` before submitting
- Write docstrings for all public classes and functions

## Pull Request Process

1. Fork the repository
2. Create a feature branch from `main`
3. Make your changes with tests
4. Ensure all tests pass and ruff reports no errors
5. Submit a pull request with a clear description

## Reporting Issues

When reporting a bug, please include:
- Python version
- ailint version
- Minimal code example that reproduces the issue
- Expected behavior vs actual behavior

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
