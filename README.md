# baysoz-logcorr

[![CI](https://github.com/yazilimbaysoz-svg/baysoz-logcorr/actions/workflows/ci.yml/badge.svg)](https://github.com/yazilimbaysoz-svg/baysoz-logcorr/actions/workflows/ci.yml)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-3776AB)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![SARIF 2.1.0](https://img.shields.io/badge/SARIF-2.1.0-blue)](https://sarifweb.azurewebsites.net/)

**Offline OTLP log-to-trace correlation oracle with deterministic text, JSON, and SARIF 2.1.0 CI gates.**

Built and maintained by **Baysöz Labs** — [baysozlabs@proton.me](mailto:baysozlabs@proton.me) — <https://github.com/yazilimbaysoz-svg>

`baysoz-logcorr` validates the join between OpenTelemetry log records and trace spans before telemetry reaches production. It catches broken/zero IDs, orphan span references, service-name drift, uncorrelated error logs, and duplicate records — offline, with no collector, no backend, and no LLM.

## Why

The most useful observability pivot is "this ERROR log -> the exact trace span." That pivot fails silently when log `trace_id`/`span_id` fields are missing, malformed, zero, or point to spans that were never exported. `baysoz-logcorr` makes those failures deterministic CI errors.

See [docs/MARKET_RESEARCH.md](docs/MARKET_RESEARCH.md) for ecosystem analysis and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for design.

## Install

```bash
uv venv
uv pip install -e .
```

Dev tools:

```bash
uv pip install -e ".[dev]"
```

## Usage

```bash
# check logs + traces
baysoz-logcorr check examples/valid_logs.json examples/valid_traces.json

# JSON report
baysoz-logcorr check logs.json traces.json --format json

# SARIF 2.1.0 for CI/code scanning
baysoz-logcorr check logs.json traces.json --format sarif --output logcorr.sarif

# fail build on warnings too
baysoz-logcorr check logs.json traces.json --fail-on warning
```

## Real CLI output

```text
$ baysoz-logcorr --version
baysoz-logcorr 0.1.0 — Baysöz Labs <baysozlabs@proton.me> (https://github.com/yazilimbaysoz-svg)

$ baysoz-logcorr check examples/valid_logs.json examples/valid_traces.json
baysoz-logcorr — OTLP log-to-trace correlation oracle
Maintainer: Baysöz Labs <baysozlabs@proton.me> (https://github.com/yazilimbaysoz-svg)

Files scanned:   2
Logs seen:       2
Spans seen:      2
Correlated logs: 2
Orphan logs:     0
Findings:        0

OK: no correlation findings. (Baysöz Labs)

$ baysoz-logcorr check examples/bad_logs.json examples/valid_traces.json
baysoz-logcorr — OTLP log-to-trace correlation oracle
Maintainer: Baysöz Labs <baysozlabs@proton.me> (https://github.com/yazilimbaysoz-svg)

Files scanned:   2
Logs seen:       4
Spans seen:      2
Correlated logs: 0
Orphan logs:     2
Findings:        6

[ERROR] LC003 examples/bad_logs.json:resourceLogs[0].scopeLogs[0].logRecords[0]
  traceId is all-zero
  evidence: {"trace_id": "00000000000000000000000000000000"}
[ERROR] LC008 examples/bad_logs.json:resourceLogs[0].scopeLogs[0].logRecords[2]
  spanId 9999999999999999 not found under traceId aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
  evidence: {"span_id": "9999999999999999", "trace_id": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}
[WARNING] LC007 examples/bad_logs.json:resourceLogs[1].scopeLogs[0].logRecords[0]
  traceId bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb not found in supplied traces
  evidence: {"trace_id": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}
[WARNING] LC010 examples/bad_logs.json:resourceLogs[1].scopeLogs[0].logRecords[0]
  missing resource attribute service.name
  evidence: {"log_index": 4}
[WARNING] LC011 examples/bad_logs.json:resourceLogs[0].scopeLogs[0].logRecords[0]
  ERROR log record has no traceId correlation
  evidence: {"log_index": 1, "severity_text": "ERROR"}
[WARNING] LC011 examples/bad_logs.json:resourceLogs[0].scopeLogs[0].logRecords[1]
  ERROR log record has no traceId correlation
  evidence: {"log_index": 2, "severity_text": "ERROR"}

FAIL: correlation issues detected.
```

## Rules

| ID | Severity | Meaning |
|---|---|---|
| LC001 | error | traceId not valid 32-char lowercase hex |
| LC002 | error | spanId not valid 16-char lowercase hex |
| LC003 | error | all-zero traceId |
| LC004 | error | all-zero spanId |
| LC005 | warning | traceId present but spanId missing |
| LC006 | error | spanId present but traceId missing |
| LC007 | warning | traceId not found in supplied traces |
| LC008 | error | spanId not found under referenced trace |
| LC009 | warning | log/span service.name mismatch |
| LC010 | warning | missing service.name on log resource |
| LC011 | warning | ERROR/FATAL/CRITICAL log has no trace correlation |
| LC012 | warning | duplicate log record signature |

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```mermaid
flowchart LR
  A[OTLP JSON logs/traces] --> B[loader]
  B --> C[analyzer + rules]
  C --> D[text / JSON / SARIF 2.1.0]
  D --> E[CI gate]
```

## Quality gates

```bash
uv venv
uv pip install -e ".[dev]"
uv run pytest -q
uv run ruff check --select E,F,W,S,B .
uv run semgrep --config p/default --error .
```

## License

MIT — Copyright (c) 2026 Baysöz Labs <baysozlabs@proton.me>.

See [LICENSE](LICENSE).
