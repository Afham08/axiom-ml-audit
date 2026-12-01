"""Conservative straight-line provenance tracking. Uploaded code is syntax only."""

import ast
from pathlib import Path

import nbformat

from .model import Options, Report

TRANSFORMS = {
    "StandardScaler",
    "MinMaxScaler",
    "SimpleImputer",
    "PCA",
    "SelectKBest",
    "SelectPercentile",
    "VarianceThreshold",
    "RFE",
}
CV = {"cross_val_score", "cross_validate", "cross_val_predict"}
REMEDIES = {
    "before_split": "Split raw records first and fit the transformation on the training partition.",
    "resample": "Resample only the training partition inside each fold.",
    "test_fit": "Fit on training data and reserve the test set for final evaluation.",
    "test_transform": "Apply the fitted training transform with transform().",
    "training_score": "Compute the reported test metric on held-out inputs and labels.",
    "cv": "Pass an unfitted pipeline and raw inputs to cross-validation.",
    "target_input": "Remove the outcome column before creating the feature matrix.",
    "selection": "Use a validation split or inner cross-validation for parameter selection.",
}


def scan(name: str, data: bytes, opt: Options, r: Report) -> None:
    if len(data) > 512 * 1024:
        raise ValueError("Source exceeds 512 KiB.")
    suffix = Path(name).suffix.lower()
    content = data.decode("utf-8-sig")
    cells: list[tuple[int | None, str]]
    if suffix == ".ipynb":
        try:
            book = nbformat.reads(content, as_version=4)
            cells = [
                (i, c.source)
                for i, c in enumerate(book.cells, 1)
                if c.cell_type == "code"
            ]
        except Exception as exc:
            raise ValueError("Invalid notebook.") from exc
    elif suffix == ".py":
        cells = [(None, content)]
    else:
        raise ValueError("Source must be .py or .ipynb.")
    initial = len(r.findings)
    aliases: dict[str, str] = {}
    roles: dict[str, str] = {}
    origins: dict[str, list[tuple[str, ast.Call, str]]] = {}
    fitted: dict[str, tuple[str, ast.Call, str, str]] = {}
    limit = "Straight-line assignments and recognizable calls only. Notebook cell order may differ from execution order."
    locations: dict[ast.AST, tuple[int | None, str]] = {}
    for cell, code in cells:
        try:
            tree = ast.parse(code)
        except (SyntaxError, RecursionError) as exc:
            if suffix == ".py":
                raise ValueError("Invalid Python syntax or nesting depth.") from exc
            r.record(
                "static.syntax",
                "Cell could not be parsed",
                "skipped",
                evidence={"filename": name, "cell": cell},
                method="Python AST parse.",
                limit=limit,
            )
            continue
        if sum(1 for _ in ast.walk(tree)) > 30000:
            raise ValueError("Source exceeds syntax node limit.")
        lines = code.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Call, ast.Subscript)):
                locations[node] = (cell, lines[node.lineno - 1][:300])

        def emit(rule, node, title, detail):
            r.record(
                "static." + rule,
                title,
                "suspected",
                "high" if rule in ("test_fit", "target_input") else "medium",
                evidence={
                    "filename": name,
                    "line": node.lineno,
                    "cell": locations[node][0],
                    "snippet": locations[node][1],
                    "flow": detail,
                },
                method="AST call and assignment provenance.",
                limit=limit,
                correction=REMEDIES[rule],
            )

        def symbol(node):
            if isinstance(node, ast.Call):
                return symbol(node.func)
            if isinstance(node, ast.Attribute):
                return node.attr
            if isinstance(node, ast.Name):
                return aliases.get(node.id, node.id)
            return ""

        def role(node):
            if not isinstance(node, ast.Name):
                return ""
            return roles.get(
                node.id,
                {
                    "X_test": "test",
                    "y_test": "test",
                    "X_train": "train",
                    "y_train": "train",
                }.get(node.id, ""),
            )

        def visit(stmt, loop=False):
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                return
            if isinstance(stmt, (ast.For, ast.While, ast.If, ast.With)):
                for child in stmt.body + getattr(stmt, "orelse", []):
                    visit(child, loop or isinstance(stmt, (ast.For, ast.While)))
                return
            if isinstance(stmt, ast.ImportFrom):
                for imp in stmt.names:
                    aliases[imp.asname or imp.name] = imp.name
                return
            dest = stmt.targets[0] if isinstance(stmt, ast.Assign) else None
            val = stmt.value if isinstance(stmt, (ast.Assign, ast.Expr)) else None
            if val is None:
                return
            inherited = []
            for call in (n for n in ast.walk(val) if isinstance(n, ast.Call)):
                fn = symbol(call.func)
                args = call.args
                first = args[0] if args else None
                receiver = (
                    call.func.value if isinstance(call.func, ast.Attribute) else None
                )
                owner = symbol(receiver)
                if (
                    fn == "transform"
                    and isinstance(receiver, ast.Name)
                    and isinstance(first, ast.Name)
                ):
                    fit = fitted.get(receiver.id)
                    if fit and fit[3] == first.id:
                        inherited.append(fit[:3])
                if fn == "train_test_split":
                    if isinstance(dest, (ast.Tuple, ast.List)):
                        for i, out in enumerate(dest.elts):
                            if isinstance(out, ast.Name):
                                roles[out.id] = "test" if i % 2 else "train"
                    for arg in args:
                        for rule, node, detail in origins.get(
                            getattr(arg, "id", ""), []
                        ):
                            emit(
                                rule, node, "Full-data operation feeds a split", detail
                            )
                if fn in CV and len(args) > 1:
                    for _, node, detail in origins.get(getattr(args[1], "id", ""), []):
                        emit(
                            "cv",
                            node,
                            "Precomputed transformation feeds cross-validation",
                            detail,
                        )
                if fn == "fit" and any(role(a) == "test" for a in args):
                    emit("test_fit", call, "Test partition used in fit", owner)
                if fn == "fit_transform" and role(first) == "test":
                    emit(
                        "test_transform",
                        call,
                        "Transform fitted on test partition",
                        owner,
                    )
                if (
                    fn == "score"
                    and role(first) == "train"
                    and isinstance(dest, ast.Name)
                    and "test" in dest.id.lower()
                ):
                    emit(
                        "training_score",
                        call,
                        "Training score assigned to test metric",
                        dest.id,
                    )
                if loop and fn == "score" and role(first) == "test":
                    emit("selection", call, "Test scoring inside a loop", owner)
                if (
                    fn == "fit_transform" and owner in TRANSFORMS
                ) or fn == "fit_resample":
                    inherited.append(
                        (
                            "resample" if fn == "fit_resample" else "before_split",
                            call,
                            f"{owner}.{fn}",
                        )
                    )
                if fn == "fit" and owner in TRANSFORMS and isinstance(first, ast.Name):
                    if isinstance(receiver, ast.Name):
                        fitted[receiver.id] = (
                            "before_split",
                            call,
                            f"{owner}.fit on {first.id}",
                            first.id,
                        )
                    origins.setdefault(first.id, []).append(
                        ("before_split", call, f"{owner}.fit on {first.id}")
                    )
            if isinstance(dest, (ast.Tuple, ast.List)) and inherited:
                for out in dest.elts:
                    if isinstance(out, ast.Name):
                        origins[out.id] = list(inherited)
            if isinstance(dest, ast.Name):
                fitted.pop(dest.id, None)
                original = symbol(val)
                provenance = inherited or list(origins.get(getattr(val, "id", ""), []))
                value_role = role(val)
                aliases[dest.id] = original
                roles[dest.id] = value_role
                origins[dest.id] = provenance
                if (
                    opt.target
                    and dest.id.lower() in ("x", "features")
                    and isinstance(val, ast.Subscript)
                    and isinstance(val.slice, ast.List)
                ):
                    if any(
                        isinstance(e, ast.Constant) and e.value == opt.target
                        for e in val.slice.elts
                    ):
                        emit(
                            "target_input",
                            val,
                            "Target explicitly selected among features",
                            opt.target,
                        )

        for stmt in tree.body:
            visit(stmt)
    if len(r.findings) == initial:
        r.record(
            "static.patterns",
            "No supported source pattern matched",
            "passed",
            method="AST scan of module-level statements.",
            limit=limit,
        )
