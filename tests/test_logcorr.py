from __future__ import annotations

import json
from pathlib import Path

from baysoz_logcorr.analyzer import analyze
from baysoz_logcorr.cli import main
from baysoz_logcorr.sarif import to_sarif


def _write(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _trace(
    trace_id: str = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    span_id: str = "1111111111111111",
    service: str = "svc",
) -> dict:
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [{"key": "service.name", "value": {"stringValue": service}}]
                },
                "scopeSpans": [
                {
                    "scope": {"name": "s"},
                    "spans": [{"traceId": trace_id, "spanId": span_id, "name": "op"}],
                }
            ],
            }
        ]
    }


def _logs(records: list[dict], service: str | None = "svc") -> dict:
    attrs = (
        [{"key": "service.name", "value": {"stringValue": service}}]
        if service is not None
        else []
    )
    return {
        "resourceLogs": [
            {
                "resource": {"attributes": attrs},
                "scopeLogs": [{"scope": {"name": "a"}, "logRecords": records}],
            }
        ]
    }


def _record(**kw) -> dict:
    base = {
        "timeUnixNano": "1710000000000000000",
        "severityText": "INFO",
        "body": {"stringValue": "hello"},
        "traceId": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "spanId": "1111111111111111",
    }
    base.update(kw)
    return base


def test_valid_correlation(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record()]))
    r = analyze([log_p, t])
    assert r.logs_seen == 1
    assert r.spans_seen == 1
    assert r.correlated_logs == 1
    assert r.orphan_logs == 0
    assert r.findings == []


def test_invalid_hex_trace_id(tmp_path: Path) -> None:
    log_p = _write(tmp_path / "l.json", _logs([_record(traceId="ZZZZ")]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC001" for f in r.findings)


def test_invalid_hex_span_id(tmp_path: Path) -> None:
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="BAD!")]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC002" for f in r.findings)


def test_zero_trace_id(tmp_path: Path) -> None:
    log_p = _write(
        tmp_path / "l.json",
        _logs([_record(traceId="0" * 32, spanId="1111111111111111")]),
    )
    r = analyze([log_p])
    assert any(f.rule_id == "LC003" for f in r.findings)


def test_zero_span_id(tmp_path: Path) -> None:
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="0" * 16)]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC004" for f in r.findings)


def test_trace_without_span(tmp_path: Path) -> None:
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="")]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC005" for f in r.findings)


def test_span_without_trace(tmp_path: Path) -> None:
    log_p = _write(tmp_path / "l.json", _logs([_record(traceId="", spanId="1111111111111111")]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC006" for f in r.findings)


def test_orphan_trace(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(
        tmp_path / "l.json",
        _logs([_record(traceId="bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb", spanId="1111111111111111")]),
    )
    r = analyze([log_p, t])
    assert any(f.rule_id == "LC007" for f in r.findings)


def test_orphan_span(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="9999999999999999")]))
    r = analyze([log_p, t])
    assert any(f.rule_id == "LC008" for f in r.findings)
    assert r.orphan_logs == 1


def test_service_mismatch(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace(service="api"))
    log_p = _write(tmp_path / "l.json", _logs([_record()], service="worker"))
    r = analyze([log_p, t])
    assert any(f.rule_id == "LC009" for f in r.findings)


def test_missing_service_name(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record()], service=None))
    r = analyze([log_p, t])
    assert any(f.rule_id == "LC010" for f in r.findings)


def test_uncorrelated_error_log(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(
        tmp_path / "l.json",
        _logs([_record(severityText="ERROR", traceId="", spanId="")], service="svc"),
    )
    r = analyze([log_p, t])
    assert any(f.rule_id == "LC011" for f in r.findings)


def test_duplicate_log(tmp_path: Path) -> None:
    rec = _record()
    log_p = _write(tmp_path / "l.json", _logs([rec, rec]))
    r = analyze([log_p])
    assert any(f.rule_id == "LC012" for f in r.findings)


def test_cli_text_exit_code(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="9999999999999999")]))
    code = main(["check", str(log_p), str(t), "--format", "text"])
    assert code == 1


def test_cli_json_ok(tmp_path: Path, capsys) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record()]))
    code = main(["check", str(log_p), str(t), "--format", "json"])
    assert code == 0
    out = capsys.readouterr().out
    payload = json.loads(out)
    assert payload["ok"] is True
    assert payload["maintainer"] == "Baysöz Labs <baysozlabs@proton.me>"


def test_cli_sarif_structure(tmp_path: Path, capsys) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="9999999999999999")]))
    code = main(["check", str(log_p), str(t), "--format", "sarif"])
    assert code == 1
    sarif = json.loads(capsys.readouterr().out)
    assert sarif["version"] == "2.1.0"
    run = sarif["runs"][0]
    assert run["tool"]["driver"]["name"] == "baysoz-logcorr"
    assert run["tool"]["driver"]["organization"] == "Baysöz Labs"
    assert run["results"][0]["ruleId"].startswith("LC")


def test_sarif_contains_rules(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record()]))
    result = analyze([log_p, t])
    sarif = to_sarif(result)
    rules = sarif["runs"][0]["tool"]["driver"]["rules"]
    ids = {r["id"] for r in rules}
    assert "LC001" in ids and "LC012" in ids


def test_fail_on_never(tmp_path: Path) -> None:
    t = _write(tmp_path / "t.json", _trace())
    log_p = _write(tmp_path / "l.json", _logs([_record(spanId="9999999999999999")]))
    code = main(["check", str(log_p), str(t), "--fail-on", "never"])
    assert code == 0


def test_missing_file(tmp_path: Path) -> None:
    code = main(["check", str(tmp_path / "nope.json")])
    assert code == 2


def test_combined_file(tmp_path: Path) -> None:
    # one file with both resourceLogs and resourceSpans
    data = {}
    data.update(_trace())
    data.update(_logs([_record()]))
    p = _write(tmp_path / "combined.json", data)
    r = analyze([p])
    assert r.logs_seen == 1
    assert r.spans_seen == 1
    assert r.correlated_logs == 1
