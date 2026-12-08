import pytest

from axiom_ml_audit.engine import audit
from validation.run import SOURCE


@pytest.mark.parametrize(
    "name,rule,expected,rationale,code", SOURCE, ids=[x[0] for x in SOURCE]
)
def test_labeled_source(name, rule, expected, rationale, code):
    r = audit(source=("workflow.py", code.encode()))
    if expected is None:
        assert r.coverage["source"]["state"] in {"unsupported", "partial"}
        assert not any(
            f.status == "passed" for f in r.findings if f.category == "static"
        )
    else:
        assert (
            any(
                f.detector == "static." + rule and f.status == "suspected"
                for f in r.findings
            )
            == expected
        )


def test_depth_bound():
    with pytest.raises(ValueError, match="depth"):
        audit(source=("depth.py", ("z=" + "a+" * 110 + "b").encode()))


def test_wrapped_fit_train_negative():
    r = audit(
        source=(
            "safe.py",
            b"def train(m,rows):\n m.fit(rows)\na,b=train_test_split(X)\ntrain(model,a)",
        )
    )
    assert all(f.status != "suspected" for f in r.findings)


def test_partial_has_completed_and_unsupported_records():
    report = audit(source=("part.py", b"m.fit(X_train, y_train)\ncustom_callback()"))
    assert report.coverage["source"]["state"] == "partial"
    assert {(f.detector, f.status) for f in report.findings} >= {
        ("static.patterns", "passed"),
        ("static.coverage", "unsupported"),
    }


def test_logical_statement_limit():
    with pytest.raises(ValueError, match="statement length"):
        audit(source=("large.py", ("x=[" + "1," * 300 + "]").encode()))


def test_full_fit_then_split_of_original_input():
    report = audit(
        source=(
            "original.py",
            b"def build(X):\n s=StandardScaler()\n s.fit(X)\n a,b=train_test_split(X)\n s.transform(b)",
        )
    )
    assert [
        f.evidence["line"]
        for f in report.findings
        if f.detector == "static.before_split"
    ] == [3]
