"""Evaluate fixed labels. Third-party source is only ever read as UTF-8 text."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from axiom_ml_audit.engine import audit
from axiom_ml_audit.model import Options

ROOT = Path(__file__).parent
# (case, rule, expected alert, rationale, source)
SOURCE = [
    (
        "function-leak",
        "before_split",
        True,
        "The scaler reads every row before the split.",
        "def build(X):\n s=StandardScaler()\n z=s.fit_transform(X)\n a,b=train_test_split(z)",
    ),
    (
        "clean-function",
        "before_split",
        False,
        "Only training rows fit the transformer.",
        "def build(X):\n a,b=train_test_split(X)\n s=StandardScaler()\n s.fit(a)\n s.transform(b)",
    ),
    (
        "clean-method",
        "test_fit",
        False,
        "The estimator receives the training output.",
        "class Trainer:\n def run(self,X):\n  a,b=train_test_split(X)\n  model.fit(a)",
    ),
    (
        "method-leak",
        "test_fit",
        True,
        "The second split output is held out.",
        "class Trainer:\n def run(self,X):\n  a,b=train_test_split(X)\n  model.fit(b)",
    ),
    (
        "aliased-selector",
        "before_split",
        True,
        "Alias and copy preserve selection lineage.",
        "from sklearn.feature_selection import SelectKBest as Pick\ns=Pick()\nf=s.fit_transform(raw,y)\ng=f\na,b=train_test_split(g)",
    ),
    (
        "overwrite",
        "before_split",
        False,
        "The split uses an unrelated replacement.",
        "f=PCA().fit_transform(raw)\nf=unrelated\na,b=train_test_split(f)",
    ),
    (
        "separate-locals",
        "before_split",
        False,
        "Identical spellings belong to different functions.",
        "def left(raw):\n z=PCA().fit_transform(raw)\ndef right(z):\n a,b=train_test_split(z)",
    ),
    (
        "pipeline",
        "cv",
        False,
        "CV receives the pipeline and raw inputs.",
        "m=make_pipeline(StandardScaler(),LogisticRegression())\ncross_val_score(m,X,y)",
    ),
    (
        "precomputed-cv",
        "cv",
        True,
        "All CV folds share an already fitted PCA.",
        "Z=PCA().fit_transform(X)\ncross_val_score(m,Z,y)",
    ),
    (
        "nested",
        "test_transform",
        True,
        "A nested function transforms a held-out split with fit_transform.",
        "def outer():\n def inner(X):\n  a,b=train_test_split(X)\n  s=StandardScaler()\n  s.fit_transform(b)",
    ),
    (
        "wrapper",
        "test_fit",
        True,
        "A direct wrapper binds the holdout to the estimator fit input.",
        "def update(est,rows):\n return est.fit(rows)\na,b=train_test_split(X)\nupdate(clf,rows=b)",
    ),
    (
        "dynamic",
        "test_fit",
        None,
        "Runtime-selected attribute cannot establish a fit.",
        "getattr(model,operation)(rows)",
    ),
    (
        "conditional",
        "test_fit",
        None,
        "Which branch supplies the training data is unknown.",
        "if flag:\n rows=X_test\nelse:\n rows=X_train\nmodel.fit(rows)",
    ),
]


def ratio(a, b):
    return a / b if b else None


def metrics(rows):
    scored = [
        r for r in rows if r["expected"] is not None and r["coverage"] != "unsupported"
    ]
    tp = sum(r["expected"] and r["observed"] for r in scored)
    fp = sum(not r["expected"] and r["observed"] for r in scored)
    fn = sum(r["expected"] and not r["observed"] for r in scored)
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=len(scored) - tp - fp - fn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        unsupported=sum(r["coverage"] == "unsupported" for r in rows),
        scored=len(scored),
    )


def evaluate():
    start = perf_counter()
    rows = []

    def score(name, rule, expected, why, r, origin="agent-labeled development"):
        findings = [f for f in r.findings if f.detector == rule]
        coverage = r.coverage.get("source", {}).get("state", "analyzed")
        if findings and all(f.status == "skipped" for f in findings):
            coverage = "unsupported"
        rows.append(
            dict(
                case=name,
                detector=rule,
                expected=expected,
                observed=any(f.status in {"detected", "suspected"} for f in findings),
                coverage=coverage,
                rationale=why,
                origin=origin,
            )
        )

    for name, rule, expected, why, source in SOURCE:
        score(
            name,
            "static." + rule,
            expected,
            why,
            audit(source=("fixture.py", source.encode())),
        )
    upstream = (ROOT / "upstream/digits.py.txt").read_text(encoding="utf8")
    for name, source in [
        ("digits-full", upstream),
        (
            "digits-fit-excerpt",
            upstream[
                upstream.index("X_train, X_test, y_train, y_test =") : upstream.index(
                    "predicted = clf.predict(X_test)"
                )
                + len("predicted = clf.predict(X_test)")
            ],
        ),
    ]:
        score(
            name,
            "static.test_fit",
            False,
            "Direct inspection: clf.fit uses X_train and y_train. X_test goes to predict.",
            audit(source=("digits.py", source.encode())),
            "external tutorial; agent-labeled",
        )
    rng = np.random.default_rng(113)
    frame = pd.DataFrame(
        {"prior_outcome": rng.normal(size=240), "y": rng.integers(2, size=240)}
    )
    for name, data, label, why in [
        (
            "history",
            frame,
            False,
            "The simulated prior event is available before prediction.",
        ),
        (
            "target-copy",
            frame.assign(prior_outcome=frame.y),
            True,
            "A copied outcome remains a proxy even under an availability declaration.",
        ),
        (
            "legitimate-predictor",
            frame.assign(y=(frame.prior_outcome > 0).astype(int)),
            False,
            "The known-at-inference measurement defines the outcome by threshold; high predictive power is legitimate.",
        ),
    ]:
        score(
            name,
            "target.association",
            label,
            why,
            audit(
                data,
                options=Options(target="y", available_at_prediction=["prior_outcome"]),
            ),
        )
    a = pd.DataFrame(
        {
            "id": [1, 2, 3],
            "x": [0.0, None, 3.0],
            "date": ["2024-01-01"] * 3,
            "y": [0, 1, 0],
        }
    )
    b = a.assign(x=[11.0, 12.0, 13.0], date="2024-02-01")
    for name, rule, opt, test, expected, why in [
        (
            "group-overlap",
            "group",
            Options(group="id"),
            b,
            True,
            "Declared grouping units recur in test.",
        ),
        (
            "returning-entities",
            "identifier",
            Options(identifier="id", returning_entities=True),
            b,
            False,
            "Returning entities are the intended cohort.",
        ),
        (
            "duplicates",
            "exact",
            Options(target="y"),
            a,
            True,
            "All three labeled test rows match, including a missing feature.",
        ),
        (
            "later",
            "time",
            Options(time="date"),
            b,
            False,
            "All test records postdate the training cutoff.",
        ),
        (
            "concurrent",
            "time",
            Options(time="date"),
            a,
            True,
            "Tests coincide with the training cutoff.",
        ),
        (
            "missing-dates",
            "time",
            Options(time="date"),
            b.assign(date=None),
            None,
            "Missing dates cannot establish ordering.",
        ),
    ]:
        score(name, "overlap." + rule, expected, why, audit(a, test, opt))
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["detector"]].append(row)
    return dict(
        overall=metrics(rows),
        per_detector={k: metrics(v) for k, v in grouped.items()},
        cases=rows,
        elapsed_seconds=perf_counter() - start,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    result = evaluate()
    if args.output:
        args.output.write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result["overall"], indent=2))
