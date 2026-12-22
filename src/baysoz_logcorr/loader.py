from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .model import LogRecordRef, SpanRef

HEX_32 = 32
HEX_16 = 16


def _is_int_str_or_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _attr_map(attrs: list[Any] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not isinstance(attrs, list):
        return out
    for item in attrs:
        if not isinstance(item, dict):
            continue
        key = item.get("key")
        val = item.get("value")
        if not isinstance(key, str) or not isinstance(val, dict):
            continue
        # OTLP JSON attribute value union: stringValue, intValue, boolValue, doubleValue, etc.
        for field in ("stringValue", "intValue", "boolValue", "doubleValue"):
            if field in val:
                out[key] = str(val[field])
                break
    return out


def _resource_service_name(resource: Any) -> str | None:
    if not isinstance(resource, dict):
        return None
    attrs = _attr_map(resource.get("attributes"))
    name = attrs.get("service.name")
    if name is None or not name.strip():
        return None
    return name.strip()


def _normalize_id(value: Any, expected_len: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        return str(value)
    v = value.strip()
    if v == "":
        return None
    # accept base64-ish or raw hex; OTLP JSON commonly hex
    # but we keep as-is and validate in analyzer.
    if len(v) == expected_len:
        return v.lower()
    return v.lower()


def load_otlp_logs(path: Path) -> list[LogRecordRef]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top-level OTLP logs payload must be an object")
    out: list[LogRecordRef] = []
    resource_logs = data.get("resourceLogs", [])
    if not isinstance(resource_logs, list):
        raise ValueError(f"{path}: resourceLogs must be a list")
    idx = 0
    for r_i, rl in enumerate(resource_logs):
        if not isinstance(rl, dict):
            continue
        service = _resource_service_name(rl.get("resource"))
        scope_logs = rl.get("scopeLogs", [])
        if not isinstance(scope_logs, list):
            continue
        for s_i, sl in enumerate(scope_logs):
            if not isinstance(sl, dict):
                continue
            records = sl.get("logRecords", [])
            if not isinstance(records, list):
                continue
            for lr_i, lr in enumerate(records):
                if not isinstance(lr, dict):
                    continue
                idx += 1
                location = (
                    f"{path}:resourceLogs[{r_i}].scopeLogs[{s_i}].logRecords[{lr_i}]"
                )
                trace_id = _normalize_id(lr.get("traceId"), HEX_32)
                span_id = _normalize_id(lr.get("spanId"), HEX_16)
                sev = lr.get("severityText")
                severity_text = sev.strip() if isinstance(sev, str) else ""
                body = lr.get("body")
                body_present = isinstance(body, dict) and len(body) > 0
                observed = _is_int_str_or_int(lr.get("observedTimeUnixNano"))
                if observed is None:
                    observed = _is_int_str_or_int(lr.get("timeUnixNano"))
                attrs = _attr_map(lr.get("attributes"))
                out.append(
                    LogRecordRef(
                        index=idx,
                        location=location,
                        trace_id=trace_id,
                        span_id=span_id,
                        severity_text=severity_text,
                        body_present=body_present,
                        service_name=service,
                        observed_time_unix_nano=observed,
                        attributes=attrs,
                    )
                )
    return out


def load_otlp_traces(path: Path) -> list[SpanRef]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top-level OTLP traces payload must be an object")
    out: list[SpanRef] = []
    resource_spans = data.get("resourceSpans", [])
    if not isinstance(resource_spans, list):
        raise ValueError(f"{path}: resourceSpans must be a list")
    for r_i, rs in enumerate(resource_spans):
        if not isinstance(rs, dict):
            continue
        service = _resource_service_name(rs.get("resource"))
        scope_spans = rs.get("scopeSpans", [])
        if not isinstance(scope_spans, list):
            continue
        for s_i, ss in enumerate(scope_spans):
            if not isinstance(ss, dict):
                continue
            spans = ss.get("spans", [])
            if not isinstance(spans, list):
                continue
            for sp_i, sp in enumerate(spans):
                if not isinstance(sp, dict):
                    continue
                trace_id = _normalize_id(sp.get("traceId"), HEX_32)
                span_id = _normalize_id(sp.get("spanId"), HEX_16)
                if not trace_id or not span_id:
                    continue
                name = sp.get("name")
                span_name = name if isinstance(name, str) else ""
                out.append(
                    SpanRef(
                        location=(
                            f"{path}:resourceSpans[{r_i}].scopeSpans[{s_i}].spans[{sp_i}]"
                        ),
                        trace_id=trace_id,
                        span_id=span_id,
                        name=span_name,
                        service_name=service,
                        start_time_unix_nano=_is_int_str_or_int(sp.get("startTimeUnixNano")),
                        end_time_unix_nano=_is_int_str_or_int(sp.get("endTimeUnixNano")),
                        kind=sp.get("kind"),
                    )
                )
    return out
