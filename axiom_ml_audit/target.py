from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif, mutual_info_regression
from sklearn.metrics import balanced_accuracy_score, r2_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from .model import Options, Report
from .profile import numeric


def associations(df: pd.DataFrame, opt: Options, r: Report) -> None:
    if opt.target is None:
        return
    for c in df:
        if c == opt.target:
            continue
        complete = df[[c, opt.target]].dropna()
        pair = complete.sample(n=min(len(complete), 2048), random_state=17)
        x, t = pair[c], pair[opt.target]
        evidence: dict[str, Any] = {}
        reasons = []
        if c in opt.available_at_prediction:
            evidence["availability"] = "Declared available at prediction time"
        if (
            opt.target.lower() in c.lower().split("_")
            or (len(opt.target) >= 4 and opt.target.lower() in c.lower())
            or "outcome" in c.lower()
        ):
            evidence["name_hint"] = (
                "Check when this feature becomes available relative to the prediction."
            )
        if len(x) < 12 or x.nunique() < 2 or t.nunique() < 2:
            r.record(
                "target.association",
                "Insufficient varying paired values",
                "skipped",
                columns=[c],
                method="Require 12 complete pairs and variation.",
            )
            continue
        identical = float((x.astype(str).values == t.astype(str).values).mean())
        if numeric(x) and numeric(t):
            identical = float((x.values == t.values).mean())
            evidence.update(
                pearson=float(x.corr(t)), spearman=float(x.corr(t, method="spearman"))
            )
            if (
                max(abs(evidence["pearson"]), abs(evidence["spearman"]))
                >= opt.association
            ):
                reasons.append("strong correlation")
        evidence.update(equal_fraction=identical, paired_sample=len(pair))
        if identical >= opt.association:
            reasons.append("target copy or near-copy")
        if (
            x.nunique() <= len(x) // 4
            and pair.groupby(c, observed=True)[opt.target].nunique().max() == 1
        ):
            reasons.append("repeated values map to a single label")
        encoded = x.to_numpy() if numeric(x) else pd.factorize(x)[0]
        label = pd.factorize(t)[0] if opt.task == "classification" else t.to_numpy()
        classify = opt.task == "classification"
        if opt.time or opt.group:
            evidence["predictive_check"] = (
                "skipped: random holdout unsuitable for declared groups or time"
            )
        elif classify and (t.value_counts().min() < 4 or t.nunique() > len(t) // 5):
            evidence["predictive_check"] = "skipped: sparse classes"
        else:
            mi = mutual_info_classif if classify else mutual_info_regression
            evidence["mutual_information_nats"] = (
                float(
                    mi(
                        encoded.reshape(-1, 1),
                        label,
                        discrete_features=not numeric(x),
                        random_state=17,
                    )[0]
                )
                if numeric(x) or x.nunique() < len(x) // 2
                else None
            )
            a, b = train_test_split(
                np.arange(len(t)),
                test_size=0.3,
                random_state=17,
                stratify=label if classify else None,
            )
            if numeric(x):
                model = (
                    DecisionTreeClassifier(max_depth=4, random_state=17)
                    if classify
                    else DecisionTreeRegressor(max_depth=4, random_state=17)
                )
                # Trees internally convert features to float32. Fit scaling on training rows.
                scale = float(np.max(np.abs(encoded[a].astype(float))))
                if scale > 1e30:
                    encoded = encoded.astype(float) / scale
                model.fit(encoded[a, None], label[a])
                # All tree thresholds lie inside the training range. Clipping held-out
                # values preserves their leaf while keeping the float32 conversion finite.
                heldout = np.clip(encoded[b], encoded[a].min(), encoded[a].max())
                pred = model.predict(heldout[:, None])
            else:
                training = pd.DataFrame({"x": encoded[a], "y": label[a]})
                grouped = training.groupby("x").y
                mapping = (
                    grouped.agg(lambda s: s.mode().iloc[0])
                    if classify
                    else grouped.mean()
                )
                fallback = training.y.mode().iloc[0] if classify else training.y.mean()
                pred = pd.Series(encoded[b]).map(mapping).fillna(fallback).values
            score = float(
                balanced_accuracy_score(label[b], pred)
                if classify
                else r2_score(label[b], pred)
            )
            evidence["heldout_balanced_accuracy" if classify else "heldout_r2"] = score
            if len(b) >= 20 and score >= opt.association:
                reasons.append("strong held-out prediction")
        evidence["signals"] = reasons
        r.record(
            "target.association",
            "Potential target proxy" if reasons else "Feature association examined",
            "suspected" if reasons else "passed",
            "high"
            if identical >= opt.association
            else "medium"
            if reasons
            else "informational",
            columns=[c],
            evidence=evidence,
            method="Seeded complete-pair sample, association statistics and 70/30 single-feature evaluation.",
            correction="Verify when this feature becomes available relative to the prediction.",
            limit="Association cannot establish provenance. Random holdout assumes independent rows.",
            confidence="medium",
        )
