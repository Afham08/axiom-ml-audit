import pandas as pd

from .model import Options, Report


def overlap(train: pd.DataFrame, test: pd.DataFrame, opt: Options, r: Report) -> None:
    def record(rule, title, mask, cols, method):
        n = int(mask.sum())
        expected = rule == "identifier" and opt.returning_entities
        r.record(
            "overlap." + rule,
            title,
            "detected" if n and not expected else "passed",
            "high" if n and not expected else "informational",
            evidence={
                "expected_repeated_entities": expected,
                "test_rows": len(test),
                "matching_rows": n,
                "percent": round(100 * n / len(test), 3),
            },
            columns=cols,
            method=method,
            confidence="high",
            correction="Confirm the intended unit of independence before splitting.",
        )

    keys = [c for c in train if c != opt.target]

    def index(df, cols):
        return pd.MultiIndex.from_frame(df[cols])

    if keys:
        hits = index(test, keys).isin(index(train, keys))
        record(
            "features",
            "Test rows with matching feature tuples",
            hits,
            keys,
            "Indexed tuple membership, including missing values.",
        )
        if opt.target and opt.target in test:
            allcols = keys + [opt.target]
            full = index(test, allcols).isin(index(train, allcols))
            record(
                "exact",
                "Test rows with matching features and label",
                full,
                allcols,
                "Indexed full-row membership.",
            )
            labeled = train.dropna(subset=[opt.target])
            ambiguous = (
                labeled.groupby(keys, dropna=False, observed=True)[
                    opt.target
                ].transform("nunique")
                > 1
            )
            known = index(test, keys).isin(index(labeled, keys))
            conflicts = (
                known
                & test[opt.target].notna()
                & (~full | index(test, keys).isin(index(labeled[ambiguous], keys)))
            )
            record(
                "conflict",
                "Matching features with a different training label",
                conflicts,
                keys,
                "Compare nonmissing labels within each shared tuple.",
            )
    for rule, c in [("identifier", opt.identifier), ("group", opt.group)]:
        if c:
            record(
                rule,
                f"Shared {rule} values",
                test[c].notna() & test[c].isin(train[c].dropna()),
                [c],
                "Membership among nonmissing training entities.",
            )
    if opt.time:
        a, b = [
            pd.to_datetime(d[opt.time], utc=True, errors="coerce", format="mixed")
            for d in (train, test)
        ]
        if a.isna().any() or b.isna().any():
            r.record(
                "overlap.time",
                "Unparseable or missing timestamps",
                "skipped",
                method="UTC ordering requires complete timestamps.",
            )
        else:
            record(
                "time",
                "Test timestamps at or before the training cutoff",
                b <= a.max(),
                [opt.time],
                "Compare each timestamp to maximum training time.",
            )
