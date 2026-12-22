from __future__ import annotations

RULES: dict[str, dict[str, str]] = {
    "LC001": {
        "name": "invalid-hex-trace-id",
        "severity": "error",
        "description": (
            "Log record traceId is not a valid 32-char lowercase hex OTLP trace identifier."
        ),
    },
    "LC002": {
        "name": "invalid-hex-span-id",
        "severity": "error",
        "description": (
            "Log record spanId is not a valid 16-char lowercase hex OTLP span identifier."
        ),
    },
    "LC003": {
        "name": "zero-trace-id",
        "severity": "error",
        "description": "Log record carries all-zero traceId which is invalid in OTLP.",
    },
    "LC004": {
        "name": "zero-span-id",
        "severity": "error",
        "description": "Log record carries all-zero spanId which is invalid in OTLP.",
    },
    "LC005": {
        "name": "trace-id-without-span-id",
        "severity": "warning",
        "description": (
            "Log record has traceId but missing spanId; correlation is coarse and often unintended."
        ),
    },
    "LC006": {
        "name": "span-id-without-trace-id",
        "severity": "error",
        "description": "Log record has spanId but missing traceId; correlation is impossible.",
    },
    "LC007": {
        "name": "orphan-trace-id",
        "severity": "warning",
        "description": "Log record references a traceId not present in supplied trace data.",
    },
    "LC008": {
        "name": "orphan-span-id",
        "severity": "error",
        "description": (
            "Log record references a traceId+spanId pair not present in supplied trace data."
        ),
    },
    "LC009": {
        "name": "trace-span-service-mismatch",
        "severity": "warning",
        "description": (
            "Log record service.name disagrees with the correlated span's service.name."
        ),
    },
    "LC010": {
        "name": "missing-service-name",
        "severity": "warning",
        "description": (
            "Log record is missing service.name resource attribute; cross-signal joins degrade."
        ),
    },
    "LC011": {
        "name": "error-log-uncorrelated",
        "severity": "warning",
        "description": (
            "Error/critical log record has no trace correlation; "
            "incident debugging will be blind."
        ),
    },
    "LC012": {
        "name": "duplicate-log-record",
        "severity": "warning",
        "description": (
            "Potential duplicate log record detected "
            "(same trace/span/time/body/severity signature)."
        ),
    },
}
