"""Offline release evaluation. Inputs are parsed as text, never imported."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

from axiom_ml_audit.engine import audit

CASES = Path(__file__).with_name("release") / "cases.json"


def summarize(rows):
    counts = {
        key: sum(r["outcome"] == key for r in rows)
        for key in ("tp", "fp", "tn", "fn", "abstained")
    }
    tp, fp, fn = (counts[k] for k in ("tp", "fp", "fn"))

    def ratio(n, d):
        return n / d if d else None

    return dict(
        **counts,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
    )


def run():
    start = perf_counter()
    rows = []
    groups = defaultdict(list)
    for c in json.loads(CASES.read_text(encoding="utf8")):
        r = audit(source=(c["name"] + ".py", c["source"].encode()))
        coverage = r.coverage["source"]["state"]
        hit = any(
            f.detector == c["rule"] and f.status in {"detected", "suspected"}
            for f in r.findings
        )
        positive = c["label"] in {"suspected", "definite"}
        outcome = (
            "abstained"
            if c["label"] == "ambiguous" or coverage == "unsupported"
            else ("tp" if positive else "fp")
            if hit
            else ("fn" if positive else "tn")
        )
        row = dict(
            case=c["name"],
            rule=c["rule"],
            label=c["label"],
            coverage=coverage,
            alert=hit,
            outcome=outcome,
        )
        rows.append(row)
        groups[c["rule"]].append(row)
    return dict(
        manifest_sha256=hashlib.sha256(
            CASES.read_text(encoding="utf8").encode()
        ).hexdigest(),
        overall=summarize(rows),
        by_detector={k: summarize(v) for k, v in groups.items()},
        cases=rows,
        seconds=perf_counter() - start,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    result = run()
    parser.parse_args().output.write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result["overall"]))
