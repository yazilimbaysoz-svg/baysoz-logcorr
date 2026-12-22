# Plan — baysoz-logcorr

**Baysöz Labs** <baysozlabs@proton.me>

## Goal
Ship an offline OTLP log-to-trace correlation oracle with deterministic CI gates.

## Delivered
- [x] Market research and gap selection (cross-signal log/trace correlation).
- [x] Python 3.13+ stdlib-only package (`baysoz_logcorr`).
- [x] Rule engine LC001-LC012 covering ID validity, orphan refs, service mismatch, uncorrelated errors, duplicates.
- [x] CLI: `check` with `--format text|json|sarif`, `--fail-on`, `--output`.
- [x] SARIF 2.1.0 output with Baysöz Labs tool metadata.
- [x] Tests covering happy path, each rule family, CLI exit codes, SARIF structure.
- [x] Docs: MARKET_RESEARCH, ARCHITECTURE, SECURITY, CHANGELOG, README.
- [x] CI workflow (uv + pytest + ruff + semgrep + CLI smoke).
- [x] Quality gates: pytest, ruff (E,F,W,S,B), semgrep (p/default) all clean.

## Future (non-blocking)
- Optional `--require-traces` mode to fail when logs carry IDs but no traces supplied.
- Support OTLP JSON metrics exemplars correlation (bridge to baysoz-exemplarproof).
- JSON schema validation for OTLP payload shapes.
- Glob input and directory scanning.
