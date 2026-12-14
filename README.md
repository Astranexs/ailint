# ailint

[![CI](https://github.com/Astranexs/ailint/actions/workflows/ci.yml/badge.svg)](https://github.com/Astranexs/ailint/actions/workflows/ci.yml)
[![PyPI version](https://badge.fury.io/py/ailint.svg)](https://badge.fury.io/py/ailint)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**A static analysis linter for LLM API usage patterns in Python.**

Like [ruff](https://github.com/astral-sh/ruff) or ESLint, but for how you call OpenAI, Anthropic, and Google AI APIs. Catches security issues, reliability problems, cost inefficiencies, deprecations, and best practice violations using Python AST analysis.

## Why ailint?

LLM APIs are powerful but easy to misuse. Common mistakes include:

- Hardcoding API keys in source code
- Making API calls without error handling or timeouts
- Using deprecated models without knowing it
- Passing user input directly into prompts (prompt injection risk)
- Using expensive models for tasks where cheaper ones suffice
- Making the same API call repeatedly without caching

**ailint** catches these patterns automatically, before they reach production.

## Installation

```bash
pip install ailint
```

## Quick Start

```bash
# Scan current directory
ailint .

# Scan a specific file
ailint app.py

# Output as JSON
ailint . --format json

# Only security rules
ailint . --select SEC

# Ignore specific rules
ailint . --ignore REL002,COST001

# Show all available rules
ailint --list-rules

# Explain a specific rule
ailint --explain SEC001
```

## Example Output

```
app.py
  12:0  E  SEC001  Hardcoded API key assigned to 'api_key'
    > api_key = "sk-abc123..."
  25:4  W  REL001  'client.chat.completions.create' called without try/except error handling
    > response = client.chat.completions.create(
  25:4  W  REL003  'client.chat.completions.create' called without a timeout parameter
    > response = client.chat.completions.create(
  31:4  W  DEP001  Model 'gpt-3.5-turbo-0613' is deprecated; use 'gpt-4o-mini' instead
    > model="gpt-3.5-turbo-0613",

Found 4 violation(s) in 1 file(s) (1 scanned): 1 error, 3 warnings
```

## Rules

ailint includes **18 rules** across 5 categories:

### Security (SEC)

| Rule | Name | Description | Severity |
|------|------|-------------|----------|
| SEC001 | hardcoded-api-key | Hardcoded API key detected in source code | Error |
| SEC002 | unsanitized-user-input | User input passed directly into prompt without sanitization | Warning |
| SEC003 | no-output-validation | API response used without output validation | Info |
| SEC004 | api-key-in-fstring | API key variable used in string formatting or f-string | Error |
| SEC005 | sensitive-data-in-prompt | Potential sensitive data (email, SSN, etc.) in prompt template | Warning |

### Reliability (REL)

| Rule | Name | Description | Severity |
|------|------|-------------|----------|
| REL001 | no-error-handling | LLM API call without try/except error handling | Warning |
| REL002 | no-retry-logic | LLM API call without retry logic for transient failures | Info |
| REL003 | no-timeout | LLM API call without timeout parameter | Warning |
| REL004 | no-rate-limiting | API calls in a loop without rate limiting or delays | Warning |
| REL005 | unbounded-tokens | API call without max_tokens parameter | Info |

### Cost (COST)

| Rule | Name | Description | Severity |
|------|------|-------------|----------|
| COST001 | expensive-model | Expensive model used; consider cheaper alternative | Info |
| COST002 | high-max-tokens | max_tokens set very high (>4096) | Info |
| COST003 | no-streaming | Large max_tokens without streaming enabled | Info |
| COST004 | repeated-identical-calls | Identical API call made multiple times; consider caching | Warning |

### Deprecation (DEP)

| Rule | Name | Description | Severity |
|------|------|-------------|----------|
| DEP001 | deprecated-model | Deprecated model name used in API call | Warning |
| DEP002 | deprecated-api-pattern | Deprecated API call pattern (pre-v1 SDK) | Warning |
| DEP003 | deprecated-parameter | Deprecated parameter used in API call | Warning |

### Best Practice (BP)

| Rule | Name | Description | Severity |
|------|------|-------------|----------|
| BP001 | missing-system-message | Chat completion call without a system message | Info |
| BP002 | high-temperature | Temperature > 1.5, producing very random output | Info |
| BP003 | json-mode-without-prompt | JSON mode requested but 'json' not in prompt | Warning |
| BP004 | function-calling-no-schema | Function calling used without schema validation | Info |
| BP005 | no-model-fallback | No model fallback strategy for API calls | Info |

## Configuration

Create a `.ailint.yml` file in your project root:

```yaml
# Select which rule categories to run
select:
  - SEC
  - REL
  - COST

# Ignore specific rules
ignore:
  - COST003
  - BP002

# Per-file rule ignores (glob patterns)
per-file-ignores:
  tests/*:
    - SEC001
    - REL001
  scripts/*:
    - COST001

# Which providers to check for
target-providers:
  - openai
  - anthropic
  - google
```

### CLI Options

| Option | Description |
|--------|-------------|
| `--format {text,json,sarif}` | Output format (default: text) |
| `--select RULES` | Only run specified rules/categories (comma-separated) |
| `--ignore RULES` | Skip specified rules (comma-separated) |
| `--config PATH` | Path to config file (default: .ailint.yml) |
| `--explain RULE` | Show detailed explanation of a rule |
| `--list-rules` | List all available rules |
| `--no-color` | Disable colored output |

## How It Works

ailint uses Python's built-in `ast` module to parse your code into an Abstract Syntax Tree. It then walks the tree to find:

1. **Import statements** identifying which LLM SDKs are used
2. **API call patterns** like `client.chat.completions.create()`
3. **Variable assignments** with API keys or model names
4. **String formatting** that might include sensitive data
5. **Control flow** (try/except, loops) around API calls

This is true static analysis -- no code is executed, no imports are needed, and it works on incomplete files.

## Supported Providers

| Provider | SDK | Detected Patterns |
|----------|-----|-------------------|
| OpenAI | `openai` | `client.chat.completions.create()`, `client.completions.create()`, legacy `openai.ChatCompletion.create()` |
| Anthropic | `anthropic` | `client.messages.create()` |
| Google | `google.generativeai` | `model.generate_content()` |

## CI/CD Integration

### GitHub Actions

```yaml
- name: Run ailint
  run: |
    pip install ailint
    ailint . --format sarif > results.sarif

- name: Upload SARIF
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: results.sarif
```

### Pre-commit

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/Astranexs/ailint
    rev: v0.1.0
    hooks:
      - id: ailint
```

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT License. See [LICENSE](LICENSE) for details.
