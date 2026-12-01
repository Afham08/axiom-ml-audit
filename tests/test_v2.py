import pytest

from dataleak.engine import audit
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
