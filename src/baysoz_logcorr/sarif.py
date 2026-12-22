from __future__ import annotations

from pathlib import Path
from typing import Any

from .model import AnalysisResult
from .rules import RULES

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
SARIF_VERSION = "2.1.0"


def _level(severity: str) -> str:
    if severity == "error":
        return "error"
    if severity == "warning":
        return "warning"
    return "note"


def to_sarif(result: AnalysisResult) -> dict[str, Any]:
    rules = []
    for rule_id, meta in RULES.items():
        rules.append(
            {
                "id": rule_id,
                "name": meta["name"],
                "shortDescription": {"text": meta["description"]},
                "fullDescription": {"text": meta["description"]},
                "defaultConfiguration": {"level": _level(meta["severity"])},
                "properties": {
                    "precision": "very-high",
                    "tags": ["observability", "opentelemetry", "logs", "traces"],
                },
            }
        )

    results = []
    for f in result.findings:
        # split location "path:jsonpath" best-effort
        file_part = f.location
        logical = f.location
        if ":" in f.location:
            # Linux paths: split at first known OTLP marker.
            for marker in (":resourceLogs", ":resourceSpans"):
                if marker in f.location:
                    idx = f.location.index(marker)
                    file_part = f.location[:idx]
                    logical = f.location[idx + 1 :]
                    break
        results.append(
            {
                "ruleId": f.rule_id,
                "level": _level(f.severity),
                "message": {"text": f.message},
                "locations": [
                    {
                        "physicalLocation": {"artifactLocation": {"uri": Path(file_part).name}},
                        "logicalLocations": [{"name": logical, "kind": "object"}],
                    }
                ],
                "properties": {"evidence": f.evidence, "location": f.location},
            }
        )

    return {
        "$schema": SARIF_SCHEMA,
        "version": SARIF_VERSION,
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "baysoz-logcorr",
                        "informationUri": "https://github.com/yazilimbaysoz-svg/baysoz-logcorr",
                        "version": "0.1.0",
                        "semanticVersion": "0.1.0",
                        "organization": "Baysöz Labs",
                        "contact": {"email": "baysozlabs@proton.me"},
                        "rules": rules,
                    }
                },
                "invocations": [{"executionSuccessful": True}],
                "results": results,
            }
        ],
    }
