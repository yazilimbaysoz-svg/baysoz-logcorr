from __future__ import annotations

from pathlib import Path

from .loader import load_otlp_logs, load_otlp_traces
from .model import AnalysisResult, Finding, LogRecordRef, SpanRef
from .rules import RULES

HEX_CHARS = set("0123456789abcdef")
ERROR_SEVERITIES = {"ERROR", "FATAL", "CRITICAL"}


def _is_hex(value: str, length: int) -> bool:
    return len(value) == length and all(c in HEX_CHARS for c in value)


def _is_zero_id(value: str) -> bool:
    return bool(value) and all(c == "0" for c in value)


def _make(rule_id: str, location: str, message: str, evidence: dict[str, object]) -> Finding:
    return Finding(
        rule_id=rule_id,
        severity=RULES[rule_id]["severity"],
        message=message,
        location=location,
        evidence=evidence,
    )


def _check_id_shapes(record: LogRecordRef) -> list[Finding]:
    findings: list[Finding] = []
    t = record.trace_id
    s = record.span_id

    if t is not None:
        if not _is_hex(t, 32):
            findings.append(
                _make(
                    "LC001",
                    record.location,
                    f"traceId is not valid 32-char hex: {t!r}",
                    {"trace_id": t},
                )
            )
        elif _is_zero_id(t):
            findings.append(
                _make("LC003", record.location, "traceId is all-zero", {"trace_id": t})
            )

    if s is not None:
        if not _is_hex(s, 16):
            findings.append(
                _make(
                    "LC002",
                    record.location,
                    f"spanId is not valid 16-char hex: {s!r}",
                    {"span_id": s},
                )
            )
        elif _is_zero_id(s):
            findings.append(
                _make("LC004", record.location, "spanId is all-zero", {"span_id": s})
            )

    # presence mismatch
    has_valid_t = t is not None and _is_hex(t, 32) and not _is_zero_id(t)
    has_valid_s = s is not None and _is_hex(s, 16) and not _is_zero_id(s)
    if has_valid_t and not s:
        findings.append(
            _make(
                "LC005",
                record.location,
                "traceId present but spanId missing",
                {"trace_id": t},
            )
        )
    if has_valid_s and not t:
        findings.append(
            _make(
                "LC006",
                record.location,
                "spanId present but traceId missing",
                {"span_id": s},
            )
        )
    # also catch case where span present but trace invalid (already reported) - skip

    return findings


def _build_span_indexes(spans: list[SpanRef]) -> tuple[set[str], dict[tuple[str, str], SpanRef]]:
    trace_ids: set[str] = set()
    by_pair: dict[tuple[str, str], SpanRef] = {}
    for sp in spans:
        trace_ids.add(sp.trace_id)
        by_pair[(sp.trace_id, sp.span_id)] = sp
    return trace_ids, by_pair


def _correlation_findings(
    record: LogRecordRef,
    trace_ids: set[str],
    span_pairs: dict[tuple[str, str], SpanRef],
    has_trace_data: bool,
) -> tuple[list[Finding], bool]:
    findings: list[Finding] = []
    t = record.trace_id
    s = record.span_id
    has_valid_t = t is not None and _is_hex(t, 32) and not _is_zero_id(t)
    has_valid_s = s is not None and _is_hex(s, 16) and not _is_zero_id(s)

    correlated = False
    if has_valid_t and has_trace_data:
        if t not in trace_ids:
            findings.append(
                _make(
                    "LC007",
                    record.location,
                    f"traceId {t} not found in supplied traces",
                    {"trace_id": t},
                )
            )
        elif has_valid_s:
            span = span_pairs.get((t, s))  # type: ignore[arg-type]
            if span is None:
                findings.append(
                    _make(
                        "LC008",
                        record.location,
                        f"spanId {s} not found under traceId {t}",
                        {"trace_id": t, "span_id": s},
                    )
                )
            else:
                correlated = True
                if (
                    record.service_name
                    and span.service_name
                    and record.service_name != span.service_name
                ):
                    findings.append(
                        _make(
                            "LC009",
                            record.location,
                            "log service.name does not match correlated span service.name",
                            {
                                "trace_id": t,
                                "span_id": s,
                                "log_service": record.service_name,
                                "span_service": span.service_name,
                                "span_location": span.location,
                            },
                        )
                    )
        else:
            # trace exists but no span id - coarse correlation
            correlated = t in trace_ids and not s
    return findings, correlated


def _quality_findings(record: LogRecordRef, correlated: bool) -> list[Finding]:
    findings: list[Finding] = []
    if not record.service_name:
        findings.append(
            _make(
                "LC010",
                record.location,
                "missing resource attribute service.name",
                {"log_index": record.index},
            )
        )
    sev = record.severity_text.upper().strip()
    if sev in ERROR_SEVERITIES:
        has_any_corr = (
            record.trace_id is not None
            and _is_hex(record.trace_id, 32)
            and not _is_zero_id(record.trace_id)
        )
        if not has_any_corr:
            findings.append(
                _make(
                    "LC011",
                    record.location,
                    f"{record.severity_text} log record has no traceId correlation",
                    {"severity_text": record.severity_text, "log_index": record.index},
                )
            )
    return findings


def _duplicate_findings(records: list[LogRecordRef]) -> list[Finding]:
    findings: list[Finding] = []
    seen: dict[tuple[object, ...], LogRecordRef] = {}
    for r in records:
        # signature: trace/span/severity/body-present/observed bucket
        sig = (
            r.trace_id,
            r.span_id,
            r.severity_text.upper(),
            r.body_present,
            r.observed_time_unix_nano,
            r.service_name,
        )
        if sig in seen:
            first = seen[sig]
            findings.append(
                _make(
                    "LC012",
                    r.location,
                    "potential duplicate log record "
                    "(same correlation/time/severity/body signature)",
                    {
                        "first_location": first.location,
                        "duplicate_location": r.location,
                        "trace_id": r.trace_id,
                        "span_id": r.span_id,
                        "observed_time_unix_nano": r.observed_time_unix_nano,
                    },
                )
            )
        else:
            seen[sig] = r
    return findings


def analyze(paths: list[Path]) -> AnalysisResult:
    logs: list[LogRecordRef] = []
    spans: list[SpanRef] = []
    scanned: list[str] = []
    for p in paths:
        scanned.append(str(p))
        name = p.name.lower()
        if name.endswith(".json"):
            text = p.read_text(encoding="utf-8")
            # heuristic: detect by top-level key
            if '"resourceLogs"' in text:
                logs.extend(load_otlp_logs(p))
            if '"resourceSpans"' in text:
                spans.extend(load_otlp_traces(p))
            # support combined file containing both
        else:
            # try as json anyway
            text = p.read_text(encoding="utf-8")
            if '"resourceLogs"' in text:
                logs.extend(load_otlp_logs(p))
            if '"resourceSpans"' in text:
                spans.extend(load_otlp_traces(p))

    trace_ids, span_pairs = _build_span_indexes(spans)
    has_trace_data = len(spans) > 0

    findings: list[Finding] = []
    correlated_count = 0
    orphan_count = 0

    for rec in logs:
        findings.extend(_check_id_shapes(rec))
        corr_findings, correlated = _correlation_findings(
            rec, trace_ids, span_pairs, has_trace_data
        )
        findings.extend(corr_findings)
        if correlated:
            correlated_count += 1
        # orphan counting: has valid trace/span but not correlated when trace data present
        has_valid_t = (
            rec.trace_id is not None
            and _is_hex(rec.trace_id, 32)
            and not _is_zero_id(rec.trace_id)
        )
        has_valid_s = (
            rec.span_id is not None
            and _is_hex(rec.span_id, 16)
            and not _is_zero_id(rec.span_id)
        )
        if has_trace_data and has_valid_t and has_valid_s and not correlated:
            orphan_count += 1
        findings.extend(_quality_findings(rec, correlated))

    findings.extend(_duplicate_findings(logs))

    # deterministic ordering
    severity_rank = {"error": 0, "warning": 1, "note": 2}
    findings.sort(
        key=lambda f: (severity_rank.get(f.severity, 9), f.rule_id, f.location, f.message)
    )

    return AnalysisResult(
        findings=findings,
        logs_seen=len(logs),
        spans_seen=len(spans),
        correlated_logs=correlated_count,
        orphan_logs=orphan_count,
        files_scanned=scanned,
    )
