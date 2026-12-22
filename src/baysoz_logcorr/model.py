from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SEVERITY_ORDER = {"error": 0, "warning": 1, "note": 2}


@dataclass(frozen=True, slots=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    location: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "message": self.message,
            "location": self.location,
            "evidence": self.evidence,
        }


@dataclass(slots=True)
class LogRecordRef:
    index: int
    location: str
    trace_id: str | None
    span_id: str | None
    severity_text: str
    body_present: bool
    service_name: str | None
    observed_time_unix_nano: int | None
    attributes: dict[str, str]


@dataclass(slots=True)
class SpanRef:
    location: str
    trace_id: str
    span_id: str
    name: str
    service_name: str | None
    start_time_unix_nano: int | None
    end_time_unix_nano: int | None
    kind: int | str | None


@dataclass(slots=True)
class AnalysisResult:
    findings: list[Finding]
    logs_seen: int
    spans_seen: int
    correlated_logs: int
    orphan_logs: int
    files_scanned: list[str]

    def to_dict(self) -> dict[str, Any]:
        sev = {"error": 0, "warning": 0, "note": 0}
        for f in self.findings:
            sev[f.severity] = sev.get(f.severity, 0) + 1
        return {
            "tool": "baysoz-logcorr",
            "maintainer": "Baysöz Labs <baysozlabs@proton.me>",
            "version": "0.1.0",
            "ok": len(self.findings) == 0,
            "summary": {
                "files_scanned": len(self.files_scanned),
                "logs_seen": self.logs_seen,
                "spans_seen": self.spans_seen,
                "correlated_logs": self.correlated_logs,
                "orphan_logs": self.orphan_logs,
                "findings": len(self.findings),
                "errors": sev["error"],
                "warnings": sev["warning"],
                "notes": sev["note"],
            },
            "files": self.files_scanned,
            "findings": [f.to_dict() for f in self.findings],
        }
