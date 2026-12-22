from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .analyzer import analyze
from .model import AnalysisResult
from .sarif import to_sarif

BANNER = "Baysöz Labs <baysozlabs@proton.me> (https://github.com/yazilimbaysoz-svg)"


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="baysoz-logcorr",
        description=(
            "Offline OTLP log-to-trace correlation oracle with deterministic text, JSON, and "
            "SARIF 2.1.0 CI gates. Built by Baysöz Labs <baysozlabs@proton.me>."
        ),
        epilog=f"Maintained by {BANNER}",
    )
    p.add_argument(
        "--version",
        action="version",
        version=f"baysoz-logcorr {__version__} — {BANNER}",
    )
    sub = p.add_subparsers(dest="command", required=True)

    check = sub.add_parser(
        "check",
        help="Check OTLP JSON logs (and optional traces) for correlation integrity.",
        description=(
            "Validate OTLP log/trace correlation and emit deterministic findings. "
            "Built by Baysöz Labs."
        ),
    )
    check.add_argument(
        "paths",
        nargs="+",
        help="OTLP JSON file(s): log payloads, trace payloads, or combined.",
    )
    check.add_argument(
        "--format",
        choices=["text", "json", "sarif"],
        default="text",
        help="Output format (default: text).",
    )
    check.add_argument(
        "--fail-on",
        choices=["error", "warning", "never"],
        default="error",
        help="Exit non-zero on this severity or higher (default: error).",
    )
    check.add_argument("--output", "-o", help="Write report to file instead of stdout.")
    check.add_argument(
        "--max-findings",
        type=int,
        default=500,
        help="Cap printed findings (default: 500).",
    )
    return p


def _should_fail(result: AnalysisResult, fail_on: str) -> bool:
    if fail_on == "never":
        return False
    if fail_on == "warning":
        return any(f.severity in ("error", "warning") for f in result.findings)
    return any(f.severity == "error" for f in result.findings)


def _render_text(result: AnalysisResult, max_findings: int) -> str:
    lines: list[str] = []
    lines.append("baysoz-logcorr — OTLP log-to-trace correlation oracle")
    lines.append(f"Maintainer: {BANNER}")
    lines.append("")
    lines.append(f"Files scanned:   {len(result.files_scanned)}")
    lines.append(f"Logs seen:       {result.logs_seen}")
    lines.append(f"Spans seen:      {result.spans_seen}")
    lines.append(f"Correlated logs: {result.correlated_logs}")
    lines.append(f"Orphan logs:     {result.orphan_logs}")
    lines.append(f"Findings:        {len(result.findings)}")
    lines.append("")
    if not result.findings:
        lines.append("OK: no correlation findings. (Baysöz Labs)")
        return "\n".join(lines)

    shown = result.findings[: max(0, max_findings)]
    for f in shown:
        lines.append(f"[{f.severity.upper()}] {f.rule_id} {f.location}")
        lines.append(f"  {f.message}")
        if f.evidence:
            ev = json.dumps(f.evidence, sort_keys=True, ensure_ascii=False)
            lines.append(f"  evidence: {ev}")
    if len(result.findings) > len(shown):
        remaining = len(result.findings) - len(shown)
        lines.append(f"... {remaining} more finding(s) truncated")
    lines.append("")
    lines.append(
        "FAIL: correlation issues detected."
        if _should_fail(result, "error")
        else "WARN: findings detected."
    )
    return "\n".join(lines)


def _emit(text: str, output: str | None) -> None:
    if output:
        Path(output).write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        paths = [Path(p) for p in args.paths]
        missing = [str(p) for p in paths if not p.exists()]
        if missing:
            sys.stderr.write(
                "baysoz-logcorr: missing input file(s): " + ", ".join(missing) + "\n"
            )
            return 2
        try:
            result = analyze(paths)
        except Exception as exc:  # noqa: BLE001 - CLI boundary
            sys.stderr.write(f"baysoz-logcorr: error: {exc}\n")
            return 2

        if args.format == "json":
            payload = json.dumps(
                result.to_dict(), indent=2, ensure_ascii=False, sort_keys=False
            )
        elif args.format == "sarif":
            payload = json.dumps(to_sarif(result), indent=2, ensure_ascii=False)
        else:
            payload = _render_text(result, args.max_findings)

        _emit(payload, args.output)
        return 1 if _should_fail(result, args.fail_on) else 0

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
