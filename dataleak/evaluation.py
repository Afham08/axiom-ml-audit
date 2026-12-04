"""Reconcile reported metrics with supplied, row-aligned test predictions."""

import numpy as np
import pandas as pd

from .model import Options, Report


def verify_score(test: pd.DataFrame | None, opt: Options, r: Report) -> None:
    rule = "evaluation.reported"
    if opt.reported is None:
        return
    metric = opt.metric or ("accuracy" if opt.task == "classification" else "rmse")
    if (
        test is None
        or not opt.target
        or opt.target not in test
        or not opt.prediction
        or opt.prediction not in test
        or (
            metric
            not in ({"accuracy"} if opt.task == "classification" else {"mae", "rmse"})
        )
    ):
        r.record(
            rule,
            "Reported metric could not be recomputed",
            "skipped",
            method="Requires matching metric, test labels and predictions.",
        )
        return
    pair = test[[opt.target, opt.prediction]]
    if pair.replace([np.inf, -np.inf], np.nan).isna().any().any():
        r.record(
            rule,
            "Incomplete test labels or predictions",
            "skipped",
            method="Recompute only on a fully observed evaluation cohort.",
        )
        return
    a, b = pair.iloc[:, 0], pair.iloc[:, 1]
    if metric == "accuracy":
        measured = float((a == b).mean())
    else:
        delta = pd.to_numeric(a, errors="raise").astype(float) - pd.to_numeric(
            b, errors="raise"
        ).astype(float)
        measured = float(
            delta.abs().mean() if metric == "mae" else np.sqrt((delta**2).mean())
        )
    different = abs(measured - opt.reported) > 0.005000001
    r.record(
        rule,
        "Reported metric compared with supplied predictions",
        "detected" if different else "passed",
        "high" if different else "informational",
        columns=[opt.target, opt.prediction],
        evidence={
            "metric": metric,
            "reported": opt.reported,
            "recomputed": measured,
            "rows": len(pair),
        },
        method="Direct recomputation on aligned test rows, absolute rounding tolerance 0.005.",
        correction="Check cohort, row alignment, metric definition and reporting precision.",
        limit="Agreement depends on the authenticity of the supplied predictions and labels.",
    )
