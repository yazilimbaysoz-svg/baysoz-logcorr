# Market Research — baysoz-logcorr

**Maintainer:** Baysöz Labs <baysozlabs@proton.me>  
**Date:** 2026-12-22  
**Domain:** systems-observability / OpenTelemetry signal correlation

## Problem

Modern observability stacks emit logs, traces, and metrics as separate signals. The practical value appears when they correlate: a log record carries `trace_id` and `span_id` that point to a real span, letting operators pivot from a log line to the exact distributed trace. In production this correlation breaks silently and frequently:

- **Missing IDs**: log SDKs or pipelines drop `trace_id`/`span_id` fields (or emit empty/zero IDs). Error logs become untraceable during incidents.
- **Malformed IDs**: non-hex, wrong-length, or zero IDs pass loose parsers but fail backend joins (OTLP requires 16-byte trace IDs and 8-byte span IDs, non-zero).
- **Orphan references**: logs reference trace/span IDs that do not exist in the sampled/exported trace set, often due to sampling mismatch, clocked-out pipelines, or partial exports.
- **Service identity drift**: log `service.name` disagrees with the span's service, breaking cross-signal filters.
- **Duplicate log records**: retries/exporters emit the same log record twice, inflating error counts and alert noise.

These failures are expensive because they show up only during incidents ("why can't I jump from this error to its trace?") rather than at build time.

## Ecosystem scan (2026)

Searched GitHub for observability correlation/validation tooling (`otel trace sampling`, `otel config validator`, `log trace correlation opentelemetry`, `span links broken opentelemetry`). Findings:

- **OpenTelemetry Collector** has processors (transform, attributes) but no offline CI oracle that validates log-to-trace reference integrity against exported trace payloads.
- **otel-config-validator** (23 stars, JS/WASM) validates collector config syntax, not signal data integrity.
- **SigNoz/Jaeger/Grafana Tempo** provide UI correlation but assume data is well-formed; they do not act as CI gates.
- **Baysöz Labs portfolio** already covers OTLP logs structure (`baysoz-logcanon`), trace skew (`baysoz-traceskew`), trace semantic conventions (`baysoz-semconvproof`), sampling (`baysoz-samplerproof`), exemplars (`baysoz-exemplarproof`), and trace path (`baysoz-tracepath`). **None validate the cross-signal join between log records and trace spans.** That is the gap.

Adjacent pain signals from real repos: orphaned telemetry and sampling/propagation bugs appear repeatedly in collector and instrumentation issue trackers; tail-sampling and correlation mismatches are a known operational class (see OpenTelemetry collector contrib issue volume and sampling-related issues across the ecosystem).

## Why this is needed (not a toy)

- **Incident response blocker**: uncorrelated ERROR logs are the #1 reason "logs <-> traces" pivots fail. Catching it pre-deploy is cheaper than discovering it at 3am.
- **OTLP correctness**: zero/invalid IDs are spec-level violations; backends may drop or misindex them.
- **CI-enforceable**: deterministic, offline, no collector/cluster required. Fits the same gate pattern as existing Baysöz Labs oracles.
- **Complements existing tools**: pairs naturally with `baysoz-logcanon` (log schema) and `baysoz-semconvproof` (trace schema) to form a full signal-integrity chain.

## Scope decision

`baysoz-logcorr` is a focused offline oracle:
- Input: OTLP/JSON log export files (`resourceLogs`) and OTLP/JSON trace export files (`resourceSpans`), or combined.
- Checks: ID shape/zero rules, cross-signal reference existence (trace/span), service.name consistency, uncorrelated error logs, duplicate log signatures.
- Output: human text, JSON, SARIF 2.1.0.
- No network, no DB, no LLM, no heavy services. Python 3.13+ stdlib only.

## Non-goals

- Not a live collector/agent.
- Not a log parser for non-OTLP formats (use logpact/logcanon for that).
- Not a sampling analyzer (use samplerproof).
- No fuzzy "AI" correlation guesses; only deterministic ID/reference checks.
