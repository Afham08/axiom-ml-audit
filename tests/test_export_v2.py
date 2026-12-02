from fastapi.testclient import TestClient

from dataleak.api import app
from dataleak.html_report import render_html
from dataleak.model import Report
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
    monkeypatch.setenv("DATALEAK_DB", str(tmp_path / "test.sqlite"))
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
