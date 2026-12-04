import numpy as np
import pandas as pd


def numeric(s):
    return pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)


def counts(s):
    result = {}
    for k, v in s.value_counts().head(12).items():
        base = str(k)[:100]
        label = base
        suffix = 1
        while label in result:
            suffix += 1
            label = f"{base} [{suffix}]"
        result[label] = int(v)
    return result


def profile(df, opt):
    columns = {}
    for name, s in df.items():
        valid = s.dropna()
        unique = int(valid.nunique())
        freq = valid.value_counts()
        top = float(freq.iloc[0] / len(valid)) if len(valid) else None
        item = dict(
            dtype=str(s.dtype),
            missing=int(s.isna().sum()),
            unique=unique,
            constant=unique <= 1,
            near_constant=bool(top and top >= 0.98),
            high_cardinality=unique >= 20 and unique / len(s) > 0.8,
            identifier_like=unique == len(s)
            and ("id" in name.lower().split("_") or not numeric(s)),
        )
        if numeric(s) and len(x := valid.replace([np.inf, -np.inf], np.nan).dropna()):
            q1, q3 = x.quantile([0.25, 0.75])
            spread = q3 - q1
            item.update(
                mean=float(x.mean()),
                median=float(x.median()),
                min=float(x.min()),
                max=float(x.max()),
                outliers=int(((x < q1 - 1.5 * spread) | (x > q3 + 1.5 * spread)).sum()),
            )
        elif (
            name != opt.identifier
            and not item["identifier_like"]
            and not item["high_cardinality"]
        ):
            item["top_categories"] = counts(s)
        columns[name] = item
    names = [c for c in df if numeric(df[c])][:16]
    corr = df[names].corr(min_periods=3).round(3)
    return dict(
        rows=len(df),
        width=len(df.columns),
        duplicates=int(df.duplicated().sum()),
        columns=columns,
        correlations={
            c: {k: float(v) for k, v in corr[c].dropna().items()} for c in names
        },
        classes=counts(df[opt.target])
        if opt.task == "classification" and opt.target in df
        else {},
    )
