# Architecture — baysoz-logcorr

**Baysöz Labs** <baysozlabs@proton.me>

## Overview

`baysoz-logcorr` is a single-process, offline CLI/library that validates correlation integrity between OTLP JSON log records and OTLP JSON trace spans.

```
OTLP JSON files
  (logs + traces)
        |
        v
+-----------------+
|    loader.py    |  parse resourceLogs/resourceSpans, extract refs
+-----------------+
        |
        v
+-----------------+
|   analyzer.py   |  deterministic rule engine (LC001-LC012)
+-----------------+
        |
        v
+-----------------+     +-----------+     +-----------+
|    model.py     |---->|  cli.py   |---->|  text     |
| (Finding/Result)|     |  (argparse)     |  json     |
+-----------------+     +-----------+     |  sarif    |
        |                     |           +-----------+
        v                     v
+-----------------+     +-----------+
|    rules.py     |     | sarif.py  |  SARIF 2.1.0 (rules + results)
+-----------------+     +-----------+
```

## Modules

- `model.py` — immutable `Finding`, `LogRecordRef`, `SpanRef`, `AnalysisResult` dataclasses. No I/O.
- `rules.py` — rule registry (id, name, severity, description). Single source of truth used by analyzer and SARIF.
- `loader.py` — tolerant OTLP JSON loader. Extracts service.name, trace/span IDs, severity, timestamps. Accepts files containing `resourceLogs`, `resourceSpans`, or both.
- `analyzer.py` — pure analysis: ID-shape checks, cross-signal index (traceId set, (traceId,spanId) map), correlation/orphan detection, quality checks, duplicate signature detection. Deterministic sort.
- `sarif.py` — emits SARIF 2.1.0 with tool driver metadata attributing Baysöz Labs.
- `cli.py` — argparse CLI (`check` subcommand), format selection, fail-on policy, file output.

## Data flow

1. CLI resolves paths and reads JSON.
2. Loader normalizes IDs (lowercase) and extracts structured refs.
3. Analyzer builds span indexes, evaluates each log record against rules, emits findings.
4. CLI renders text/JSON/SARIF and exits with gate code (`0` pass, `1` findings per `--fail-on`, `2` usage/input error).

## Determinism

- No network, no clock dependence in analysis, no randomness.
- Findings sorted by (severity, rule_id, location, message).
- Duplicate detection uses a stable signature tuple.
- SARIF rule ordering follows registry declaration order.

## Trust boundaries

- Input is untrusted JSON: loader validates types defensively and raises `ValueError` on malformed top-level shapes.
- No code execution, no YAML unsafe load, no shelling out.
- Output is plain text/JSON written to stdout or a user-specified path.

## Extension points

- Add rules by extending `rules.py` and a corresponding check in `analyzer.py`.
- New input formats can be added as loaders that produce `LogRecordRef`/`SpanRef` without touching the rule engine.
