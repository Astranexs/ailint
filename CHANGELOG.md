# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2024-12-13

### Added

- Initial release of ailint
- **18 lint rules** across 5 categories:
  - Security (SEC001-SEC005): hardcoded API keys, unsanitized input, output validation, key exposure, sensitive data
  - Reliability (REL001-REL005): error handling, retry logic, timeouts, rate limiting, unbounded tokens
  - Cost (COST001-COST004): expensive models, high max_tokens, missing streaming, repeated calls
  - Deprecation (DEP001-DEP003): deprecated models, API patterns, parameters
  - Best Practice (BP001-BP005): system messages, temperature, JSON mode, function calling, model fallback
- Python AST-based analysis (no code execution required)
- Support for OpenAI, Anthropic, and Google AI SDKs
- CLI with text, JSON, and SARIF output formats
- YAML configuration file support (`.ailint.yml`)
- Per-file rule ignores with glob patterns
- Rule explanation system (`--explain`)
- Comprehensive test suite (89 tests)
