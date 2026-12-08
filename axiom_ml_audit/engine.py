from collections import Counter

import numpy as np
import pandas as pd

from .evaluation import verify_score
from .ingest import bounds
from .model import Options, Report
from .overlap import overlap
from .profile import numeric, profile
from .shift import compare
from .target import associations


def audit(
    train: pd.DataFrame | None = None,
    test: pd.DataFrame | None = None,
    options: Options | None = None,
    source: tuple[str, bytes] | None = None,
) -> Report:
    opt = options or Options()
    r = Report()
    if train is None and source is None:
        raise ValueError("Supply a training table or source file.")
    if test is not None and train is None:
        raise ValueError("Testing data requires training data.")
    if train is not None:
        for df in (train, test):
            if df is None:
                continue
            bounds(*df.shape)
            if any(not isinstance(c, str) or not c.strip() for c in df.columns):
                raise ValueError("Expected named string columns.")
            # Guard covariance, squared-error and distance calculations against overflow.
            for _, series in df.select_dtypes(include="number").items():
                if not numeric(series):
                    continue
                magnitude = series.replace([np.inf, -np.inf], np.nan).abs().max()
                if pd.notna(magnitude) and magnitude > 1e100:
                    raise ValueError(
                        "Numeric magnitude exceeds supported range. Rescale before auditing."
                    )
            if df.empty or not df.columns.is_unique:
                raise ValueError("Tables need rows and unique column names.")
        roles = {c for c in [opt.target, opt.identifier, opt.group, opt.time] if c}
        if roles.intersection(opt.exclude) or (
            roles | set(opt.exclude) | set(opt.available_at_prediction)
        ) - set(train):
            raise ValueError("Unknown column or excluded audit role.")
        if opt.prediction and (
            opt.prediction in roles
            or opt.prediction in opt.exclude
            or test is None
            or opt.prediction not in test
        ):
            raise ValueError(
                "Prediction must be a separate column in the testing table."
            )
        verify_score(test, opt, r)
        if opt.prediction:
            train = train.drop(columns=[opt.prediction], errors="ignore")
            if test is not None:
                test = test.drop(columns=[opt.prediction])
        train = train.drop(columns=opt.exclude).replace([np.inf, -np.inf], np.nan)
        if train.shape[1] == 0:
            raise ValueError("At least one retained column is required.")
        if opt.task == "regression" and opt.target and not numeric(train[opt.target]):
            raise ValueError("Regression requires a numeric target.")
        if test is not None:
            test = test.drop(columns=opt.exclude, errors="ignore").replace(
                [np.inf, -np.inf], np.nan
            )
            if set(train) - {opt.target} != set(test) - {opt.target}:
                raise ValueError("Training and test feature names must match.")
        for key, frame in [("train", train), ("test", test)]:
            if frame is not None:
                r.profiles[key] = profile(frame, opt)
        for c, info in r.profiles["train"]["columns"].items():
            if info["identifier_like"]:
                r.record(
                    "profile.identifier",
                    "Identifier-like feature",
                    "suspected",
                    "low",
                    columns=[c],
                    method="All values unique and name contains id token or values are nonnumeric.",
                    correction="Check whether the feature generalizes to new entities.",
                )
        if opt.split == "random" and (opt.group or opt.time):
            r.record(
                "evaluation.split",
                "Random split with declared group or time structure",
                "suspected",
                "medium",
                columns=[c for c in (opt.group, opt.time) if c],
                method="Compare declared random split with supplied evaluation roles.",
                correction="Evaluate unseen groups or later records if that matches deployment.",
            )
        if opt.target:
            associations(train, opt, r)
        if (
            opt.target
            and opt.task == "classification"
            and train[opt.target].notna().any()
        ):
            frac = float(train[opt.target].value_counts(normalize=True).min())
            single = train[opt.target].nunique() == 1
            r.record(
                "evaluation.imbalance",
                "Only one training class observed"
                if single
                else "Minority class prevalence",
                "detected" if single or frac < 0.05 else "passed",
                "medium" if single or frac < 0.05 else "informational",
                evidence={"minimum_share": frac, "metric": opt.metric},
                method="Smallest observed training class share below 5%.",
                correction="Report per-class recall and macro F1 alongside accuracy.",
            )
            if frac < 0.05 and opt.metric == "accuracy":
                r.record(
                    "evaluation.metric",
                    "Accuracy can obscure minority errors",
                    "suspected",
                    "medium",
                    method="Accuracy requested with minority share below 5%.",
                    correction="Inspect per-class precision and recall.",
                )
        else:
            r.record(
                "evaluation.imbalance",
                "Class prevalence unavailable",
                "skipped",
                method="Requires a nonmissing classification label.",
            )
        if test is not None:
            overlap(train, test, opt, r)
            compare(train, test, opt, r)
            r.record(
                "evaluation.sample",
                "Evaluation sample size",
                "suspected" if len(test) < 30 else "passed",
                "low" if len(test) < 30 else "informational",
                evidence={"rows": len(test)},
                method="Flag fewer than 30 test records.",
                correction="Use uncertainty intervals and repeated appropriate splits.",
            )
    if source:
        from .static import scan

        scan(source[0], source[1], opt, r)
    categories = {f.category for f in r.findings}
    for category in ("target", "overlap", "shift", "static"):
        if category not in categories:
            r.record(
                category + ".coverage",
                "Required input or applicable features absent",
                "skipped",
                method="Check input availability.",
            )
    r.coverage["missing_inputs"] = [
        f.category
        for f in r.findings
        if f.detector.endswith(".coverage") and f.status == "skipped"
    ]
    counts = Counter(f.status for f in r.findings)
    r.summary = dict(
        completed=sum(counts[s] for s in ("detected", "suspected", "passed")),
        skipped=counts["skipped"],
        unsupported=counts["unsupported"],
        errors=counts["error"],
        by_status=dict(counts),
        by_severity=dict(
            Counter(
                f.severity for f in r.findings if f.status in ("suspected", "detected")
            )
        ),
    )
    return r
