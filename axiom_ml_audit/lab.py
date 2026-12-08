"""Trusted, deterministic synthetic experiments and fixture-level evaluation."""

import platform
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)

from .engine import audit
from .model import Options

SCENARIOS = {
    "clean": None,
    "target": "target.association",
    "duplicates": "overlap.exact",
    "preprocessing": "static.before_split",
    "selection": "static.before_split",
    "imbalance": "evaluation.imbalance",
    "shift": "shift.distribution",
    "groups": "overlap.group",
    "temporal": "overlap.time",
    "test-misuse": "static.test_fit",
}
RESULT_PATH = Path(__file__).with_name("benchmark-v2.json")
SOURCES = {
    "clean": "X_train,X_test,y_train,y_test=train_test_split(X,y)\nmodel=make_pipeline(StandardScaler(),LogisticRegression())\nmodel.fit(X_train,y_train)\nscore=model.score(X_test,y_test)",
    "preprocessing": "from sklearn.preprocessing import StandardScaler\nfrom sklearn.model_selection import train_test_split\nX = StandardScaler().fit_transform(X)\nX_train,X_test = train_test_split(X)",
    "selection": "from sklearn.feature_selection import SelectKBest\nfrom sklearn.model_selection import train_test_split\nX = SelectKBest().fit_transform(X,y)\nX_train,X_test=train_test_split(X)",
    "test-misuse": "model.fit(X_test,y_test)",
}


def fixture(name):
    if name not in SCENARIOS:
        raise ValueError("Unknown scenario.")
    rng = np.random.default_rng(73)
    x = rng.normal(size=(560, 2))
    df = pd.DataFrame(x, columns=["signal", "noise"])
    df["label"] = (x[:, 0] + rng.normal(size=len(x)) > 0).astype(int)
    train, test = df.iloc[:400].copy(), df.iloc[400:].copy()
    opt = Options(target="label")
    if name == "target":
        for d in (train, test):
            d["final_label"] = d.label
    if name == "duplicates":
        test = pd.concat([train.head(32), test.iloc[32:]])
    if name == "imbalance":
        train["label"] = (np.arange(len(train)) % 50 == 0).astype(int)
    if name == "shift":
        test["noise"] += 3
    if name == "groups":
        opt.group = "site"
        for d in (train, test):
            d["site"] = np.arange(len(d)) % 10
    if name == "temporal":
        opt.time = "date"
        for d in (train, test):
            d["date"] = pd.date_range("2020-01-01", periods=len(d)).astype(str)
    source = ("example.py", SOURCES[name].encode()) if name in SOURCES else None
    return train, test, opt, source


def run_demo(name):
    train, test, opt, src = fixture(name)
    return audit(train, test, opt, src)


def experiments():
    train, test, _, _ = fixture("target")
    metrics = {}
    for name, cols in [
        ("outcome_available", ["signal", "noise", "final_label"]),
        ("prediction_time_only", ["signal", "noise"]),
    ]:
        model = LogisticRegression(random_state=73).fit(train[cols], train.label)
        pred = model.predict(test[cols])
        metrics[name] = dict(
            accuracy=accuracy_score(test.label, pred),
            precision=precision_score(test.label, pred),
            recall=recall_score(test.label, pred),
            f1=f1_score(test.label, pred),
            roc_auc=roc_auc_score(test.label, model.predict_proba(test[cols])[:, 1]),
        )
    rng = np.random.default_rng(19)
    x = rng.normal(size=(500, 1))
    y = 2 * x[:, 0] + rng.normal(size=len(x))
    for name, features in [
        ("regression_proxy", np.column_stack([x, y])),
        ("regression_clean", x),
    ]:
        pred = LinearRegression().fit(features[:350], y[:350]).predict(features[350:])
        metrics[name] = dict(
            mae=mean_absolute_error(y[350:], pred),
            rmse=root_mean_squared_error(y[350:], pred),
        )
    return metrics


def benchmark():
    start = perf_counter()
    cases = []
    rules = sorted({r for r in SCENARIOS.values() if r is not None})

    def score(name, report, labels):
        hits = {
            f.detector for f in report.findings if f.status in ("suspected", "detected")
        }
        for rule, expected in labels.items():
            cases.append(
                dict(
                    scenario=name,
                    detector=rule,
                    expected=expected,
                    observed=rule in hits,
                )
            )

    for name, expected in SCENARIOS.items():
        positives = {expected}
        if name in {"imbalance", "temporal"}:
            positives.add("shift.distribution")
        score(name, run_demo(name), {rule: rule in positives for rule in rules})

    # A prior episode's outcome is legitimately available at prediction time.
    train, _, opt, _ = fixture("clean")
    score(
        "prior_episode_outcome",
        audit(train.rename(columns={"noise": "prior_outcome"}), options=opt),
        {"target.association": False},
    )
    # The test partition crosses a function boundary outside our flow model.
    hidden = b"def update(model, rows, labels):\n    model.fit(rows, labels)\nupdate(model,X_test,y_test)"
    score(
        "wrapped_test_fit",
        audit(source=("wrapper.py", hidden)),
        {"static.test_fit": True},
    )
    tp = sum(c["expected"] and c["observed"] for c in cases)
    fp = sum(not c["expected"] and c["observed"] for c in cases)
    fn = sum(c["expected"] and not c["observed"] for c in cases)
    tn = len(cases) - tp - fp - fn
    return dict(
        seed=73,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        precision=tp / max(tp + fp, 1),
        recall=tp / max(tp + fn, 1),
        f1=2 * tp / max(2 * tp + fp + fn, 1),
        cases=cases,
        experiments=experiments(),
        elapsed_seconds=perf_counter() - start,
        environment=dict(
            python=platform.python_version(),
            platform=platform.platform(),
            packages={
                p: version(p) for p in ["numpy", "pandas", "scipy", "scikit-learn"]
            },
        ),
        limitation="Synthetic labels cover this fixed detector subset only. Results do not estimate real-world accuracy.",
    )
