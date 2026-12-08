import pandas as pd
import pytest

from axiom_ml_audit.engine import audit
from axiom_ml_audit.model import Options


@pytest.mark.parametrize(
    "metric,task,reported,expected",
    [
        ("accuracy", "classification", 1, "detected"),
        ("accuracy", "classification", 0.5, "passed"),
        ("mae", "regression", 0.5, "passed"),
        ("rmse", "regression", 1, "detected"),
        ("f1", "classification", 0.5, "skipped"),
    ],
)
def test_reconcile_predictions(metric, task, reported, expected):
    train = pd.DataFrame({"feature": [2, 3], "y": [1, 0]})
    test = train.assign(guess=[1, 1])
    r = audit(
        train,
        test,
        Options(
            target="y", task=task, reported=reported, prediction="guess", metric=metric
        ),
    )
    assert (
        next(f.status for f in r.findings if f.detector == "evaluation.reported")
        == expected
    )
    assert "guess" not in r.profiles["test"]["columns"]


def test_split_design():
    train = pd.DataFrame({"patient": [1, 2], "y": [2, 3]})
    r = audit(train, options=Options(group="patient", split="random"))
    assert any(
        f.detector == "evaluation.split" and f.status == "suspected" for f in r.findings
    )
