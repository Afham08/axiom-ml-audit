import json

import numpy as np
import pandas as pd
import pytest

from axiom_ml_audit.engine import audit
from axiom_ml_audit.ingest import MAX_BYTES, read_table
from axiom_ml_audit.lab import fixture
from axiom_ml_audit.model import Options


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"a,b\n",
        b"a,a\n1,2\n",
        b"a,b\n1\n",
        b'a\n"open',
        b"\xff",
        pytest.param(b"x" * (MAX_BYTES + 1), id="oversized"),
    ],
)
def test_invalid_csv(data):
    with pytest.raises(ValueError):
        read_table("file.csv", data)


def test_flat_parquet_and_csv():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", "y"]})
    assert read_table("x.parquet", df.to_parquet(index=False)).to_dict() == df.to_dict()
    assert (
        read_table("x.csv", df.to_csv(index=False).encode()).to_dict() == df.to_dict()
    )


@pytest.mark.parametrize("filename", ["x.pkl", "x.joblib", "file.py"])
def test_reject_formats(filename):
    with pytest.raises(ValueError):
        read_table(filename, b"abc")


def test_overlap_counts_and_missing_labels():
    a = pd.DataFrame({"x": [1, 1, 2, np.nan], "label": [0, 1, 0, 1]})
    b = pd.DataFrame({"x": [1, 2, 2, np.nan], "label": [1, 1, None, 1]})
    r = audit(a, b, Options(target="label"))
    counts = {
        f.detector: f.evidence["matching_rows"]
        for f in r.findings
        if f.category == "overlap"
    }
    assert counts == {"overlap.exact": 2, "overlap.features": 4, "overlap.conflict": 2}
    assert r.profiles["test"]["columns"]["label"]["missing"] == 1


def test_unlabeled_test():
    a, b, opt, _ = fixture("target")
    r = audit(a, b.drop(columns="label"), opt)
    assert any(
        f.detector == "target.association"
        and f.columns == ["final_label"]
        and f.status == "suspected"
        for f in r.findings
    )
    assert all(f.detector != "overlap.exact" for f in r.findings)
    json.loads(r.model_dump_json())


def test_exclusions_and_invalid_options():
    a, b, opt, _ = fixture("target")
    with pytest.raises(ValueError):
        audit(a, b.drop(columns="noise"), opt)
    with pytest.raises(ValueError):
        audit(a, options=Options(target="nope"))
    with pytest.raises(ValueError):
        audit(a, options=Options(target="label", exclude=["label"]))
    r = audit(a, options=Options(exclude=["noise", "final_label"]))
    assert "noise" not in r.profiles["train"]["columns"]


def test_shift_effect_independent_of_significance():
    a = pd.DataFrame({"x": np.arange(5000)})
    b = a + 10
    f = next(f for f in audit(a, b).findings if f.category == "shift")
    assert f.status == "passed"
    r = audit(a, b + 10000)
    assert r.comparisons[0]["q"] <= 0.05
    assert r.comparisons[0]["wasserstein"] == pytest.approx(10010)


def test_sparse_categorical_missing_delta():
    a = pd.DataFrame({"cat": list("abcdefghijkl")})
    b = pd.DataFrame({"cat": ["z"] * 6 + [None] * 6})
    i = audit(a, b).comparisons[0]
    assert (
        i["missing_delta"] == 0.5
        and "p" not in i
        and i["js_divergence"] == pytest.approx(1)
    )


def test_time_failure_and_monotonic_pass():
    a = pd.DataFrame({"date": ["2024-01-01"] * 12})
    for values, status in [
        (["bad"], "skipped"),
        (["2024-02-01"], "passed"),
        (["2023-12-31"], "detected"),
    ]:
        r = audit(a, pd.DataFrame({"date": values}), Options(time="date"))
        assert (
            next(f.status for f in r.findings if f.detector == "overlap.time") == status
        )


def test_regression_and_constants():
    a = pd.DataFrame({"x": np.arange(200), "constant": 1, "y": np.arange(200) * -2.0})
    r = audit(a, options=Options(target="y", task="regression"))
    assert r.profiles["train"]["columns"]["constant"]["constant"]
    assert any(f.evidence.get("spearman", 0) < -0.99 for f in r.findings)
    assert (
        next(f.status for f in r.findings if f.detector == "evaluation.imbalance")
        == "skipped"
    )
