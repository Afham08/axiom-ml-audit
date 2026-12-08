import json
import sqlite3

from fastapi.testclient import TestClient

from axiom_ml_audit.api import app
from axiom_ml_audit.html_report import render_html
from axiom_ml_audit.model import Report
from validation.run import evaluate


def test_html_text_and_legacy_coverage():
    r = Report()
    r.record(
        "demo.test", "Text <example>", "passed", method="test", evidence={"a": "A & B"}
    )
    data = r.model_dump()
    del data["coverage"]
    document = render_html(data)
    assert "Text &lt;example&gt;" in document and "A &amp; B" in document
    assert "Detailed coverage unavailable" in document and "<script" not in document


def test_exports_agree(tmp_path, monkeypatch):
    monkeypatch.setenv("AXIOM_DB", str(tmp_path / "test.sqlite"))
    with TestClient(app) as client:
        uid = client.post(
            "/api/audits", files={"source": ("x.py", b"model.fit(X_test,y)")}
        ).json()["id"]
        path = f"/api/audits/{uid}/report"
        assert client.get(path).json()["coverage"]["source"]["recognized_calls"] == 1
        html = client.get(path + "?format=html")
        assert html.status_code == 200 and "static.test_fit" in html.text
        assert html.headers["content-disposition"].endswith('.html"')


def test_expanded_result_ledger():
    result = evaluate()
    assert result["overall"]["scored"] + result["overall"]["unsupported"] == len(
        result["cases"]
    )
    assert result["overall"]["fp"] == 1
    assert result["per_detector"]["target.association"]["tp"] == 1


def test_legacy_database_and_report(tmp_path, monkeypatch):
    original = tmp_path / "original.sqlite"
    monkeypatch.delenv("AXIOM_DB", raising=False)
    monkeypatch.setenv("DATALEAK_DB", str(original))
    report = json.dumps({"product": "DataLeak", "findings": [], "summary": {}})
    with sqlite3.connect(original) as db:
        db.execute(
            "CREATE TABLE audits(id TEXT PRIMARY KEY, created TEXT, name TEXT, status TEXT, summary TEXT, report TEXT)"
        )
        db.execute(
            "INSERT INTO audits VALUES(?,?,?,?,?,?)",
            ("saved", "2026-12-04", "previous", "completed", "{}", report),
        )
    with TestClient(app) as client:
        assert client.get("/api/audits").json()[0]["id"] == "saved"
        assert client.get("/api/audits/saved/report").text == report
        assert (
            "Axiom audit report"
            in client.get("/api/audits/saved/report?format=html").text
        )
    monkeypatch.setenv("AXIOM_DB", str(tmp_path / "other.sqlite"))
    with TestClient(app) as client:
        assert client.get("/api/audits").json() == []
