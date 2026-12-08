import json

import numpy as np
import pandas as pd
import pytest

from axiom_ml_audit.engine import audit
from axiom_ml_audit.ingest import read_table
from axiom_ml_audit.model import Options
from axiom_ml_audit.profile import counts
from validation.release_score import CASES


@pytest.mark.parametrize(
    "case", json.loads(CASES.read_text(encoding="utf8")), ids=lambda c: c["name"]
)
def test_frozen_workflow(case):
    r = audit(source=("workflow.py", case["source"].encode()))
    if case["label"] == "ambiguous":
        assert r.coverage["source"]["state"] == "unsupported"
    else:
        hits = [
            f
            for f in r.findings
            if f.detector == case["rule"] and f.status == "suspected"
        ]
        assert bool(hits) == (case["label"] != "clean")
        for f in hits:
            assert (
                f.evidence["snippet"]
                == case["source"].splitlines()[f.evidence["line"] - 1]
            )
            assert f.evidence["scope"].startswith("module")


def test_extreme_finite_features_and_single_class():
    x = np.arange(80) * 1e50
    r = audit(
        pd.DataFrame({"x": x, "y": x > np.median(x)}), options=Options(target="y")
    )
    f = next(f for f in r.findings if f.detector == "target.association")
    assert f.evidence["heldout_balanced_accuracy"] > 0.9
    # Include a single outlier in a known held-out row of the seeded sample.
    from sklearn.model_selection import train_test_split

    frame = pd.DataFrame({"x": np.arange(80, dtype=float), "y": np.arange(80) % 2})
    sampled = frame.sample(n=len(frame), random_state=17)
    _, heldout = train_test_split(
        sampled.index, test_size=0.3, random_state=17, stratify=pd.factorize(sampled.y)[0]
    )
    frame.loc[heldout[0], "x"] = 1e90
    audited = audit(frame, options=Options(target="y"))
    assert any("heldout_balanced_accuracy" in f.evidence for f in audited.findings)
    with pytest.raises(ValueError, match="Rescale"):
        audit(pd.DataFrame({"x": [1e307]}))
    r = audit(pd.DataFrame({"x": [None], "y": [1]}), options=Options(target="y"))
    assert any(
        f.detector == "evaluation.imbalance" and f.status == "detected"
        for f in r.findings
    )


def test_labels_counts_and_private_identifier():
    assert sorted(
        counts(pd.Series(["x" * 100 + "1"] * 2 + ["x" * 100 + "2"])).values()
    ) == [1, 2]
    r = audit(
        pd.DataFrame(
            {
                "id": ["private-account-A", "private-account-B"],
                "x": pd.Series([None, None], dtype="Int64"),
            }
        ),
        options=Options(identifier="id"),
    )
    assert "private-account" not in r.model_dump_json()


def test_nonfinite_prediction_and_excluded_prediction():
    df = pd.DataFrame({"x": [1, 2], "y": [1.0, 3.0]})
    test = df.assign(pred=[float("inf"), 3.0])
    opt = Options(target="y", prediction="pred", task="regression", reported=0)
    assert (
        next(
            f.status
            for f in audit(df, test, opt).findings
            if f.detector == "evaluation.reported"
        )
        == "skipped"
    )
    with pytest.raises(ValueError):
        audit(df, test, opt.model_copy(update={"exclude": ["pred"]}))


def test_multiclass_unequal_partitions_and_shift():
    train = pd.DataFrame(
        {"x": np.arange(120), "category": ["a", "b"] * 60, "y": np.arange(120) % 3}
    )
    test = train.iloc[:15].copy()
    test["category"] = "new"
    r = audit(train, test, Options(target="y"))
    c = next(c for c in r.comparisons if c["column"] == "category")
    assert c["js_divergence"] == pytest.approx(1)
    assert c["unseen_fraction"] == 1 and c["n_test"] == 15
    assert r.profiles["train"]["classes"] == {"0": 40, "1": 40, "2": 40}


def test_disguised_parquet():
    with pytest.raises(ValueError):
        read_table("x.parquet", b"a,b\n1,2\n")


def test_invalid_notebook_does_not_log_cell_content(caplog):
    marker = "private-synthetic-value"
    invalid = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {},
        "cells": [
            {
                "id": "example",
                "cell_type": "code",
                "source": marker,
                "metadata": {},
                "outputs": "invalid",
                "execution_count": None,
            }
        ],
    }
    with pytest.raises(ValueError, match="Invalid notebook"):
        audit(source=("input.ipynb", json.dumps(invalid).encode()))
    assert marker not in caplog.text
