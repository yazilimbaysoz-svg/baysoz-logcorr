# Changelog

All notable changes to `baysoz-logcorr` are documented here.

Maintained by **Baysöz Labs** <baysozlabs@proton.me>.

## [0.1.0] - 2026-12-22

### Added
- Initial release of `baysoz-logcorr` by Baysöz Labs.
- OTLP JSON loader for `resourceLogs` and `resourceSpans` (including combined files).
- Deterministic correlation rules LC001-LC012:
  - LC001/LC002 invalid hex trace/span IDs
  - LC003/LC004 all-zero trace/span IDs
  - LC005 traceId without spanId
  - LC006 spanId without traceId
  - LC007 orphan traceId (not found in supplied traces)
  - LC008 orphan spanId (trace exists, span missing)
  - LC009 log/span service.name mismatch
  - LC010 missing service.name on log resource
  - LC011 uncorrelated ERROR/FATAL/CRITICAL log
  - LC012 duplicate log record signature
- CLI (`baysoz-logcorr check`) with text, JSON, and SARIF 2.1.0 output.
- `--fail-on` gate mode (`error`, `warning`, `never`).
- Pytest suite, Ruff config, Semgrep-compatible clean code.
- GitHub Actions CI workflow.
- Project docs: market research, architecture, security, plan, README.
