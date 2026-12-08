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


def render_html(report: dict) -> str:
    content = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><meta name="application-name" content="Axiom"><title>Axiom audit report</title><style>body{max-width:58rem;margin:2rem auto;padding:0 1rem;font:16px/1.5 system-ui;color:#193630}section{border-top:1px solid #b9cec4;padding:1rem 0}dt{font-weight:650}dd{margin:0 0 .35rem 1rem;overflow-wrap:anywhere}summary{cursor:pointer}</style><main><h1>Axiom audit report</h1><p>Reports may contain sensitive column names, labels and source snippets. Review before sharing.</p>'
    ]
    for title, data in [
        ("Summary", report.get("summary", {})),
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
    for f in report.get("findings", []):
        content.extend(
            [
                "<section><h3>",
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
    return "".join(content) + "</main></html>"
