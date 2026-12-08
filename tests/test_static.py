import nbformat
import pytest

from axiom_ml_audit.engine import audit
from axiom_ml_audit.model import Options


def hits(code):
    return [
        f
        for f in audit(
            options=Options(target="label"), source=("sample.py", code.encode())
        ).findings
        if f.status == "suspected"
    ]


@pytest.mark.parametrize(
    "transform",
    ["StandardScaler", "MinMaxScaler", "PCA", "SimpleImputer", "SelectKBest"],
)
def test_presplit_alias_flow(transform):
    code = f"from sklearn.preprocessing import {transform} as T\ns=T()\nfeatures=s.fit_transform(raw)\ncopy=features\na,b=train_test_split(copy)"
    f = hits(code)[0]
    assert f.detector == "static.before_split" and f.evidence["line"] == 3


@pytest.mark.parametrize(
    "src,rule",
    [
        ("x=smote.fit_resample(X,y)\na,b=train_test_split(x)", "resample"),
        ("a,b=train_test_split(features)\nmodel.fit(b,y)", "test_fit"),
        ("scaler.fit_transform(X_test)", "test_transform"),
        ("test_acc = clf.score(X_train, y_train)", "training_score"),
        ("z=PCA().fit_transform(X)\ncross_val_score(model,z,y)", "cv"),
        ("X=df[['x','label']]", "target_input"),
        ("for p in params:\n    score=model.score(X_test,y_test)", "selection"),
    ],
)
def test_rule(src, rule):
    assert "static." + rule in {f.detector for f in hits(src)}


@pytest.mark.parametrize(
    "src",
    [
        "from sklearn.pipeline import make_pipeline\np=make_pipeline(StandardScaler(),model)\ncross_val_score(p,X,y)",
        "a,b=train_test_split(X)\ns=StandardScaler()\ns.fit(a)\ns.transform(b)",
        "a=StandardScaler().fit_transform(unrelated)\nc,d=train_test_split(X)",
        "clf.fit(X_train,y_train)\ntest_score=clf.score(X_test,y_test)",
        "z=StandardScaler().fit_transform(X)\nz=other\na,b=train_test_split(z)",
    ],
)
def test_negative(src):
    assert hits(src) == []


def test_notebook_source_order():
    nb = nbformat.v4.new_notebook(
        cells=[
            nbformat.v4.new_code_cell("a,b=train_test_split(data)"),
            nbformat.v4.new_code_cell("model.fit(b,y)"),
        ]
    )
    r = audit(source=("case.ipynb", nbformat.writes(nb).encode()))
    f = next(f for f in r.findings if f.status == "suspected")
    assert (
        f.evidence["cell"] == 2 and f.evidence["line"] == 1 and "order" in f.limitations
    )


def test_untrusted_code_is_inert(tmp_path):
    marker = tmp_path / "executed"
    hits(f"open({str(marker)!r},'w').close()")
    assert not marker.exists()


def test_separate_fit_transform():
    src = "s=StandardScaler()\ns.fit(X)\nz=s.transform(X)\na,b=train_test_split(z)"
    assert hits(src)[0].evidence["line"] == 2


def test_cross_cell_location():
    cells = [
        nbformat.v4.new_code_cell("# first cell\n\nz=PCA().fit_transform(X)"),
        nbformat.v4.new_code_cell("a,b=train_test_split(z)"),
    ]
    src = nbformat.writes(nbformat.v4.new_notebook(cells=cells)).encode()
    f = next(
        f for f in audit(source=("x.ipynb", src)).findings if f.status == "suspected"
    )
    assert (f.evidence["cell"], f.evidence["line"], f.evidence["snippet"]) == (
        1,
        3,
        "z=PCA().fit_transform(X)",
    )


def test_independent_function():
    from pathlib import Path

    source = (
        Path(__file__).parents[1] / "examples/independent_preprocessing.py"
    ).read_text()
    assert [(f.detector, f.evidence["line"]) for f in hits(source)] == [
        ("static.before_split", 7)
    ]
