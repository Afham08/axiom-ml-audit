import argparse
import json
import sys
from pathlib import Path

from .engine import audit
from .ingest import MAX_BYTES, read_table
from .lab import SCENARIOS, benchmark, run_demo
from .model import Options


def read(path, limit):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("File exceeds size limit.")
    return data


def main():
    parser = argparse.ArgumentParser(prog="axiom-audit")
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("audit")
    for key in (
        "train",
        "test",
        "source",
        "target",
        "group",
        "identifier",
        "time",
        "metric",
        "prediction",
    ):
        a.add_argument("--" + key)
    a.add_argument(
        "--split",
        choices=["unspecified", "random", "chronological", "grouped"],
        default="unspecified",
    )
    a.add_argument("--returning-entities", action="store_true")
    a.add_argument("--available-at-prediction", action="append", default=[])
    a.add_argument("--reported", type=float)
    for option in ("alpha", "association", "shift_effect"):
        a.add_argument(
            "--" + option.replace("_", "-"),
            dest=option,
            type=float,
            default=argparse.SUPPRESS,
        )
    a.add_argument("--exclude", action="append", default=[])
    a.add_argument(
        "--task", choices=["classification", "regression"], default="classification"
    )
    s = sub.add_parser("audit-code")
    s.add_argument("source")
    s.add_argument("--target")
    d = sub.add_parser("demo")
    d.add_argument("scenario", choices=list(SCENARIOS), nargs="?", default="target")
    b = sub.add_parser("benchmark")
    b.add_argument("--output", type=Path)
    for sp in (a, s, d, b):
        sp.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "benchmark":
            result = benchmark()
            if args.output:
                args.output.write_text(
                    json.dumps(result, indent=2, allow_nan=False), encoding="utf8"
                )
            print(
                json.dumps(
                    result
                    if args.json
                    else {k: v for k, v in result.items() if k != "cases"},
                    indent=2,
                )
            )
            return 0
        if args.command == "demo":
            report = run_demo(args.scenario)
        else:
            opt = Options(
                **{k: v for k, v in vars(args).items() if k in Options.model_fields}
            )
            tables = [
                read_table(p, read(p, MAX_BYTES))
                if (p := getattr(args, k, None))
                else None
                for k in ("train", "test")
            ]
            source = (
                (Path(args.source).name, read(args.source, 512 * 1024))
                if args.source
                else None
            )
            report = audit(tables[0], tables[1], opt, source)
        if args.json:
            print(report.model_dump_json(indent=2))
        else:
            print(
                f"{report.summary['completed']} checks completed, {report.summary['skipped']} skipped"
            )
            if source_coverage := report.coverage.get("source"):
                print(
                    f"Source coverage: {source_coverage['state']}, {source_coverage['recognized_calls']} recognized calls"
                )
            for f in report.findings:
                if f.status in ("suspected", "detected"):
                    print(
                        f"[{f.severity}] {f.title} {', '.join(f.columns)} ({f.detector})"
                    )
            print(report.limitations)
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
