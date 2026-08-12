"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .audit import audit_benchmark
from .data import load_policy, load_records
from .report import write_html


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="benchmark-firewall", description="Audit benchmark contamination against a known corpus.")
    parser.add_argument("corpus", type=Path, help="training or retrieval corpus JSONL")
    parser.add_argument("evaluation", type=Path, help="evaluation set JSONL")
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("-o", "--output", type=Path, default=Path("benchmark-report.html"))
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--title", default="Benchmark Firewall")
    parser.add_argument("--no-fail", action="store_true")
    parser.add_argument("--version", action="version", version="benchmark-firewall 0.1.0")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = audit_benchmark(load_records(args.corpus, evaluation=False),
                                 load_records(args.evaluation, evaluation=True), load_policy(args.policy))
        report = write_html(result, args.output, title=args.title).resolve()
        if args.json_output:
            args.json_output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        summary = result["summary"]
        optimism = "n/a" if summary["optimism_gap"] is None else f"{summary['optimism_gap']:+.1%}"
        print(f"{result['verdict']} | contamination={summary['contamination_rate']:.1%} | optimism={optimism} | report={report}")
        return 0 if args.no_fail or result["verdict"] == "PASS" else 2
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
