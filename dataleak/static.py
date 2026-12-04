"""Conservative straight-line provenance tracking. Uploaded code is syntax only."""

import ast
import io
import tokenize
from pathlib import Path

from .model import Options, Report
from .source_flow import LIMIT, Flow
from .source_flow import REMEDIES as REMEDIES


def scan(name: str, data: bytes, opt: Options, r: Report) -> None:
    if len(data) > 512 * 1024:
        raise ValueError("Source exceeds 512 KiB.")
    suffix = Path(name).suffix.lower()
    content = data.decode("utf-8-sig")
    cells: list[tuple[int | None, str]]
    if suffix == ".ipynb":
        try:
            import nbformat

            # The convenience reads() logs validation errors containing cell content.
            book = nbformat.reader.reads(content)
            if next(nbformat.validator.iter_validate(book), None) is not None:
                raise ValueError("Invalid notebook.")
            book = nbformat.convert(book, 4)
            cells = [
                (i, c.source)
                for i, c in enumerate(book.cells, 1)
                if c.cell_type == "code"
            ]
        except Exception:
            raise ValueError("Invalid notebook.") from None
    elif suffix == ".py":
        cells = [(None, content)]
    else:
        raise ValueError("Source must be .py or .ipynb.")
    flow = Flow(name, opt, r)
    total = 0
    for cell, code in cells:
        try:
            # Bound expression length before the CPython AST builder recurses.
            length = 0
            for token in tokenize.generate_tokens(io.StringIO(code).readline):
                length = 0 if token.type == tokenize.NEWLINE else length + 1
                if length > 500:
                    raise ValueError("Source exceeds logical statement length limit.")
            tree = ast.parse(code)
        except (SyntaxError, RecursionError, tokenize.TokenError) as exc:
            if suffix == ".py":
                raise ValueError("Invalid Python syntax or nesting depth.") from exc
            r.record(
                "static.syntax",
                "Cell could not be parsed",
                "error",
                evidence={"filename": name, "cell": cell},
                method="AST parsing",
                limit=LIMIT,
            )
            continue
        stack: list[tuple[ast.AST, int]] = [(tree, 0)]
        while stack:
            node, depth = stack.pop()
            total += 1
            if total > 30000 or depth > 80:
                raise ValueError("Source exceeds syntax node or depth limit.")
            stack.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
        flow.cell = cell
        flow.lines = code.splitlines()
        flow.block(tree.body, flow.module, "module")
    coverage = flow.coverage()
    if any(f.detector == "static.syntax" for f in r.findings):
        coverage["state"] = "partial" if flow.checks else "error"
    r.coverage["source"] = coverage
    if coverage["state"] in {"partial", "unsupported", "error"}:
        r.record(
            "static.coverage",
            "Source analysis coverage",
            "unsupported",
            evidence=coverage,
            method="Scope and call inventory.",
            limit=LIMIT,
        )
    if flow.checks and not flow.seen:
        r.record(
            "static.patterns",
            "No supported source pattern matched",
            "passed",
            method="Ordered lexical-scope analysis.",
            limit=LIMIT,
        )
