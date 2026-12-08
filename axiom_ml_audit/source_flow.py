"""Bounded abstract interpretation of lexical blocks. No runtime imports or calls."""

import ast
from dataclasses import dataclass
from inspect import Parameter, Signature
from typing import Any

from .model import Options, Report

TRANSFORMS = {
    "StandardScaler",
    "MinMaxScaler",
    "PCA",
    "SimpleImputer",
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
LIMIT = "Functions are inspected as potential workflows. Direct straight-line calls only. Notebook cell order may differ from execution order."


@dataclass(frozen=True)
class Site:
    line: int
    cell: int | None
    snippet: str
    scope: str


@dataclass(frozen=True)
class Origin:
    rule: str
    site: Site
    description: str


@dataclass(frozen=True)
class Wrapper:
    signature: Signature
    fit_inputs: tuple[str, ...]
    site: Site


@dataclass(frozen=True)
class Value:
    symbol: str = ""
    role: str = ""
    origin: Origin | None = None
    wrapper: Wrapper | None = None
    # Aliased objects share their fitted transformation.
    object_id: int = 0


class Flow:
    def __init__(self, name: str, opt: Options, report: Report):
        self.name, self.opt, self.report = name, opt, report
        self.module: dict[str, Value] = {}
        self.fits: dict[int, tuple[Value, Origin]] = {}
        self.notes: dict[str, Site] = {}
        self.scopes = 0
        self.checks = 0
        self.budget = 150_000
        self.serial = 0
        self.lines: list[str] = []
        self.cell: int | None = None
        self.seen: set[tuple[str, Site]] = set()

    def spend(self, n=1):
        self.budget -= n
        if self.budget < 0:
            raise ValueError("Source exceeds analysis work limit.")

    def site(self, node, scope):
        return Site(node.lineno, self.cell, self.lines[node.lineno - 1][:300], scope)

    def note(self, reason, node, scope):
        self.notes.setdefault(reason, self.site(node, scope))

    def emit(self, rule, site, title, detail, callsite=None):
        if (rule, site) in self.seen:
            return
        if len(self.seen) >= 400:
            raise ValueError("Source exceeds finding limit.")
        self.seen.add((rule, site))
        evidence = dict(
            filename=self.name,
            line=site.line,
            cell=site.cell,
            scope=site.scope,
            snippet=site.snippet,
            flow=detail,
        )
        if callsite:
            evidence.update(
                call_line=callsite.line,
                call_scope=callsite.scope,
                call_cell=callsite.cell,
            )
        self.report.record(
            "static." + rule,
            title,
            "suspected",
            "high" if rule in {"test_fit", "target_input"} else "medium",
            evidence=evidence,
            method="Ordered AST expressions and lexical symbol bindings.",
            limit=LIMIT,
            correction=REMEDIES[rule],
        )

    def value(self, node, env, scope, loop=False, dest="") -> Value:
        self.spend()
        if isinstance(node, ast.Name):
            role = {
                "X_test": "test",
                "y_test": "test",
                "X_train": "train",
                "y_train": "train",
            }.get(node.id, "")
            return env.setdefault(node.id, Value(node.id, role))
        if isinstance(node, ast.Attribute):
            return Value(node.attr)
        if isinstance(node, ast.Subscript):
            if (
                self.opt.target
                and dest.lower() in {"features", "x"}
                and isinstance(node.slice, ast.List)
            ):
                if any(
                    isinstance(k, ast.Constant) and k.value == self.opt.target
                    for k in node.slice.elts
                ):
                    self.checks += 1
                    self.emit(
                        "target_input",
                        self.site(node, scope),
                        "Target explicitly selected among features",
                        self.opt.target,
                    )
            return Value()
        if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict)):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.expr):
                    self.value(child, env, scope, loop)
            return Value()
        if not isinstance(node, ast.Call):
            if node is not None and not isinstance(
                node, (ast.Constant, ast.List, ast.Tuple, ast.Dict)
            ):
                self.note("Expression provenance unavailable", node, scope)
            return Value()
        site = self.site(node, scope)
        method = isinstance(node.func, ast.Attribute)
        receiver = (
            self.value(node.func.value, env, scope)
            if isinstance(node.func, ast.Attribute)
            else Value()
        )
        fun = self.value(node.func, env, scope)
        fn = fun.symbol
        args = [self.value(arg, env, scope) for arg in node.args]
        kw = {k.arg: self.value(k.value, env, scope) for k in node.keywords}
        first = args[0] if args else kw.get("X", Value())
        if fun.wrapper and not method:
            wrapper = fun.wrapper
            self.checks += 1
            try:
                if None in kw:
                    raise TypeError
                bound = wrapper.signature.bind(
                    *args, **{k: v for k, v in kw.items() if k is not None}
                ).arguments
            except TypeError:
                self.note("Wrapper arguments unresolved", node, scope)
                return Value()
            if any(bound.get(k, Value()).role == "test" for k in wrapper.fit_inputs):
                self.emit(
                    "test_fit",
                    wrapper.site,
                    "Test partition reaches fit through a wrapper",
                    fn,
                    site,
                )
            return Value()
        if fn == "train_test_split" or fn in CV:
            self.checks += 1
            candidates = (
                args
                if fn == "train_test_split"
                else [args[1] if len(args) > 1 else kw.get("X", Value())]
            )
            # A separate scaler.fit(X) may be followed by splitting the original X.
            # Compare lexical value identities, so a reassignment breaks the link.
            self.spend(len(candidates) * len(self.fits))
            for v in candidates:
                for fitted_input, origin in self.fits.values():
                    if fitted_input is v and fn == "train_test_split":
                        self.emit(
                            "before_split",
                            origin.site,
                            "Transformer fitted on data later split",
                            origin.description,
                            site,
                        )
                if v.origin:
                    origin = v.origin
                    self.emit(
                        origin.rule if fn == "train_test_split" else "cv",
                        origin.site,
                        "Full-data operation feeds a split"
                        if fn == "train_test_split"
                        else "Precomputed transformation feeds cross-validation",
                        origin.description,
                        site,
                    )
            return Value(fn)
        if fn in TRANSFORMS:
            self.serial += 1
            return Value(fn, object_id=self.serial)
        if method and fn in {
            "fit",
            "fit_transform",
            "fit_resample",
            "transform",
            "score",
            "predict",
        }:
            self.checks += 1
            if fn == "fit" and any(
                v.role == "test"
                for v in [
                    *args[:2],
                    *(v for key, v in kw.items() if key in {"X", "x", "y"}),
                ]
            ):
                self.emit(
                    "test_fit", site, "Test partition used in fit", receiver.symbol
                )
            if fn == "fit_transform" and first.role == "test":
                self.emit(
                    "test_transform",
                    site,
                    "Transform fitted on test partition",
                    receiver.symbol,
                )
            if fn == "score" and first.role == "train" and "test" in dest.lower():
                self.emit(
                    "training_score",
                    site,
                    "Training score assigned to test metric",
                    dest,
                )
            if loop and fn == "score" and first.role == "test":
                self.emit(
                    "selection", site, "Test scoring inside a loop", receiver.symbol
                )
            origin = Origin(
                "resample" if fn == "fit_resample" else "before_split",
                site,
                f"{receiver.symbol}.{fn}",
            )
            if fn == "fit_resample" or (
                fn == "fit_transform" and receiver.symbol in TRANSFORMS
            ):
                return Value(role=first.role, origin=origin)
            if fn == "fit" and receiver.object_id:
                self.fits[receiver.object_id] = (first, origin)
                return receiver
            if fn == "transform":
                fit = self.fits.get(receiver.object_id)
                return Value(
                    role=first.role, origin=fit[1] if fit and fit[0] is first else None
                )
            if fn == "fit_transform":
                self.note("Unresolved transformer type", node, scope)
            return Value()
        if fn in {
            "make_pipeline",
            "Pipeline",
            "LogisticRegression",
            "LinearRegression",
        }:
            return Value(fn)
        self.note("Indirect or unmodeled call", node, scope)
        return Value()

    def wrapper(self, node, scope):
        if (
            node.decorator_list
            or node.args.vararg
            or node.args.kwarg
            or node.args.defaults
            or any(default is not None for default in node.args.kw_defaults)
        ):
            return None
        body = [
            s
            for s in node.body
            if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))
        ]
        if len(body) != 1 or not isinstance(body[0], (ast.Expr, ast.Return)):
            return None
        call = body[0].value
        if (
            not isinstance(call, ast.Call)
            or not isinstance(call.func, ast.Attribute)
            or call.func.attr != "fit"
        ):
            return None
        signature = Signature(
            [
                Parameter(a.arg, kind)
                for kind, params in [
                    (Parameter.POSITIONAL_ONLY, node.args.posonlyargs),
                    (Parameter.POSITIONAL_OR_KEYWORD, node.args.args),
                    (Parameter.KEYWORD_ONLY, node.args.kwonlyargs),
                ]
                for a in params
            ]
        )
        params = signature.parameters
        arguments = [
            *call.args[:2],
            *(k.value for k in call.keywords if k.arg in {"X", "x", "y"}),
        ]
        if not all(isinstance(a, ast.Name) and a.id in params for a in arguments):
            return None
        return Wrapper(
            signature,
            tuple(a.id for a in arguments if isinstance(a, ast.Name)),
            self.site(call, scope),
        )

    def block(self, body, env, scope, loop=False, method_parent=None):
        self.scopes += 1
        for stmt in body:
            self.spend()
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                parent = method_parent if method_parent is not None else env
                self.spend(len(parent) + len(self.fits))
                inner = dict(parent)
                nested = scope + "." + stmt.name
                fit_snapshot = self.fits
                self.fits = dict(self.fits)
                if isinstance(stmt, ast.ClassDef):
                    self.block(stmt.body, inner, nested, method_parent=parent)
                    env[stmt.name] = Value()
                else:
                    # Python treats local bindings as local throughout the function.
                    pending: list[ast.AST] = list(stmt.body)
                    while pending:
                        child = pending.pop()
                        self.spend()
                        if isinstance(
                            child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                        ):
                            inner[child.name] = Value()
                        elif isinstance(child, ast.Name) and isinstance(
                            child.ctx, ast.Store
                        ):
                            inner[child.id] = Value()
                        else:
                            pending.extend(ast.iter_child_nodes(child))
                    for arg in [
                        *stmt.args.posonlyargs,
                        *stmt.args.args,
                        *stmt.args.kwonlyargs,
                    ]:
                        inner[arg.arg] = Value()
                    self.block(stmt.body, inner, nested)
                    env[stmt.name] = Value(
                        stmt.name, wrapper=self.wrapper(stmt, nested)
                    )
                    if stmt.decorator_list:
                        self.note("Decorator behavior unresolved", stmt, scope)
                self.fits = fit_snapshot
                continue
            if isinstance(stmt, (ast.ImportFrom, ast.Import)):
                for imp in stmt.names:
                    env[imp.asname or imp.name] = Value(imp.name)
                continue
            if isinstance(
                stmt, (ast.For, ast.While, ast.If, ast.Try, ast.With, ast.Match)
            ):
                self.note("Control-flow paths unresolved", stmt, scope)
                # Inspect loop scoring locally. Never propagate conditional writes.
                if isinstance(stmt, (ast.For, ast.While)):
                    self.spend(len(env) + len(self.fits))
                    old = self.fits
                    self.fits = dict(old)
                    local = dict(env)
                    if isinstance(stmt, ast.For) and isinstance(stmt.target, ast.Name):
                        local[stmt.target.id] = Value()
                    self.block(stmt.body, local, scope, loop=True)
                    self.fits = old
                # Later statements may depend on any conditional mutation.
                break
            if isinstance(
                stmt, (ast.Pass, ast.Expr, ast.Assign, ast.AnnAssign, ast.Return)
            ):
                if isinstance(stmt, ast.Pass):
                    continue
                targets = (
                    stmt.targets
                    if isinstance(stmt, ast.Assign)
                    else [stmt.target]
                    if isinstance(stmt, ast.AnnAssign)
                    else []
                )
                dest = (
                    targets[0].id
                    if targets and isinstance(targets[0], ast.Name)
                    else ""
                )
                val = self.value(stmt.value, env, scope, loop, dest)
                for target in targets:
                    if isinstance(target, ast.Name):
                        env[target.id] = val
                    elif isinstance(target, (ast.Tuple, ast.List)):
                        for i, out in enumerate(target.elts):
                            if isinstance(out, ast.Name):
                                env[out.id] = (
                                    Value(role="test" if i % 2 else "train")
                                    if val.symbol == "train_test_split"
                                    else val
                                )
                    else:
                        self.note(
                            "Attribute or subscript assignment unresolved", stmt, scope
                        )
                if isinstance(stmt, ast.Return):
                    break
            else:
                self.note("Unsupported statement", stmt, scope)
                break

    def coverage(self) -> dict[str, Any]:
        return dict(
            state="partial"
            if self.notes and self.checks
            else "unsupported"
            if not self.checks
            else "analyzed",
            recognized_calls=self.checks,
            blocks=self.scopes,
            reasons=[
                dict(reason=key, line=v.line, cell=v.cell, scope=v.scope)
                for key, v in self.notes.items()
            ],
        )
