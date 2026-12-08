import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon
from scipy.stats import chi2_contingency, ks_2samp, wasserstein_distance

from .model import Options, Report
from .profile import numeric


def compare(train: pd.DataFrame, test: pd.DataFrame, opt: Options, r: Report) -> None:
    stats = []
    for c in test:
        left, right = train[c], test[c]
        a, b = left.dropna(), right.dropna()
        item = dict(
            column=c,
            missing_delta=float(right.isna().mean() - left.isna().mean()),
            n_train=len(a),
            n_test=len(b),
        )
        if min(len(a), len(b)) >= 5:
            if (
                numeric(a)
                and numeric(b)
                and not (c == opt.target and opt.task == "classification")
            ):
                ks = ks_2samp(a, b, method="asymp")
                cuts = np.unique(np.quantile(a, np.linspace(0, 1, 11))[1:-1])
                bins = np.r_[-np.inf, cuts, np.inf]
                p, q = [np.histogram(s, bins)[0] + 0.5 for s in (a, b)]
                p, q = p / p.sum(), q / q.sum()
                item.update(
                    effect=float(ks.statistic),
                    p=float(ks.pvalue),
                    ks=float(ks.statistic),
                    wasserstein=float(wasserstein_distance(a, b)),
                    psi=float(((p - q) * np.log(p / q)).sum()),
                )
            else:
                levels = a.value_counts().index.union(
                    b.value_counts().index, sort=False
                )
                table = np.array(
                    [s.value_counts().reindex(levels, fill_value=0) for s in (a, b)]
                )
                js = float(jensenshannon(*table, base=2) ** 2)
                item.update(
                    effect=js,
                    js_divergence=js,
                    unseen_fraction=float((~b.isin(a)).mean()),
                )
                if len(levels) > 1:
                    expected = (
                        np.outer(table.sum(axis=1), table.sum(axis=0)) / table.sum()
                    )
                    if expected.min() >= 5:
                        item["p"] = float(
                            chi2_contingency(table, correction=False).pvalue
                        )
        stats.append(item)
    tested = sorted((i for i in stats if "p" in i), key=lambda i: i["p"])
    qmin = 1.0
    for rank in range(len(tested), 0, -1):
        i = tested[rank - 1]
        qmin = min(qmin, i["p"] * len(tested) / rank)
        i["q"] = qmin
    for i in stats:
        alert = abs(i["missing_delta"]) >= opt.shift_effect or (
            i.get("effect", 0) >= opt.shift_effect and i.get("q", 0) <= opt.alpha
        )
        status = "suspected" if alert else "passed" if "effect" in i else "skipped"
        r.record(
            "shift.distribution",
            "Distribution change" if alert else "Distribution comparison",
            status,
            "medium" if alert else "informational",
            columns=[i["column"]],
            evidence=i,
            method="KS or categorical JS divergence, missing-rate difference and BH-adjusted p where available.",
            limit="Sparse categorical tables use descriptive effect alone. Five observed values per side required for distribution statistics.",
            correction="Check collection, cohort composition and predictive performance by period.",
        )
    r.comparisons = stats
