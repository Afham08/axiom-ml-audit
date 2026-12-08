"""Standalone, script-free export. Every dynamic value is emitted as escaped text."""

from html import escape
from typing import Any


def render_value(value: Any) -> str:
    if isinstance(value, dict):
        return (
            "<dl>"
            + "".join(
                "<dt>"
                + escape(str(k).replace("_", " "))
                + "</dt><dd>"
                + render_value(v)
                + "</dd>"
                for k, v in value.items()
            )
            + "</dl>"
        )
    if isinstance(value, list):
        return (
            "<ul>"
            + "".join("<li>" + render_value(v) + "</li>" for v in value)
            + "</ul>"
        )
    return escape(str(value)) if value is not None else "Unavailable"


_PRINT_STYLE = """
:root{color:#19252b;background:#f5f7f8;font:15px/1.55 system-ui}
body{max-width:64rem;margin:auto;padding:2rem}
main{background:white;padding:clamp(1rem,4vw,3rem);border-top:5px solid #142d2d}
h1,h2,h3{line-height:1.22}h2{margin-top:2rem;border-bottom:1px solid #cbd5d5;padding-bottom:.5rem}
section{border-left:3px solid #287d77;padding:.5rem 1rem;margin:1rem 0}
dl{margin:.5rem 0}dt{font-weight:650}dd{margin:0 0 .5rem 1rem;overflow-wrap:anywhere}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eff3f3;padding:.8rem}
.badge{display:inline-block;border:1px solid #9bafac;padding:.1rem .5rem;margin-right:.3rem;font-size:.85rem}
@media print{:root,main{background:white}body,main{max-width:none;padding:0;border:0}h2,h3,summary{break-after:avoid}pre{border:1px solid #aaa}}
"""


def render_html(report: dict) -> str:
    content = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><meta name="application-name" content="Axiom"><title>Axiom audit report</title><style>'
        + _PRINT_STYLE
        + "</style><main><header><strong>AXIOM</strong><h1>Machine learning reliability audit</h1></header><p>Reports may contain sensitive column names, labels and source snippets. Review before sharing.</p>"
    ]
    for title, data in [
        ("Executive summary", report.get("summary", {})),
        (
            "Coverage",
            report.get(
                "coverage",
                {"source": "Detailed coverage unavailable in this saved report."},
            ),
        ),
    ]:
        content.extend(["<h2>", title, "</h2>", render_value(data)])
    content.extend(
        [
            "<p>",
            render_value(report.get("limitations", "")),
            "</p><h2>Checks and findings</h2>",
        ]
    )
    levels = ["critical", "high", "medium", "low", "informational"]
    for f in sorted(
        report.get("findings", []),
        key=lambda f: (
            levels.index(f["severity"]) if f.get("severity") in levels else len(levels)
        ),
    ):
        content.extend(
            [
                "<section><span class='badge'>",
                render_value(f.get("severity")),
                "</span><span class='badge'>",
                render_value(f.get("status")),
                "</span>",
            ]
        )
        evidence = f.get("evidence", {})
        if "snippet" in evidence:
            content.extend(
                [
                    "<pre><code>",
                    render_value(evidence.get("filename")),
                    " · line ",
                    render_value(evidence.get("line")),
                ]
            )
            if evidence.get("cell") is not None:
                content.extend([" · cell ", render_value(evidence["cell"])])
            content.extend(["\n", render_value(evidence["snippet"]), "</code></pre>"])
        content.extend(
            [
                "<h3>",
                render_value(f["title"]),
                "</h3>",
                render_value(
                    {
                        k: f[k]
                        for k in (
                            "detector",
                            "status",
                            "severity",
                            "confidence",
                            "columns",
                        )
                    }
                ),
                "<p>",
                render_value(f.get("description", "")),
                "</p><details open><summary>Evidence</summary>",
                render_value(f.get("evidence", {})),
                "</details>",
                render_value(
                    {k: f[k] for k in ("methodology", "correction", "limitations")}
                ),
                "</section>",
            ]
        )
    for label, key in [
        ("Dataset profiles", "profiles"),
        ("Distribution comparisons", "comparisons"),
    ]:
        if report.get(key):
            content.extend(["<h2>", label, "</h2>", render_value(report[key])])
    return "".join(content) + "</main></html>"
