import json

import pytest
from fastapi.testclient import TestClient

from axiom_ml_audit.api import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AXIOM_DB", str(tmp_path / "history.sqlite"))
    return TestClient(app)


def test_upload_lifecycle(client, tmp_path):
    response = client.post(
        "/api/audits",
        files={"train": ("../../intruder.csv", b"f,label\n1,0\n2,1\n")},
        data={"options": '{"target":"label"}'},
    )
    assert response.status_code == 201, response.text
    uid = response.json()["id"]
    assert client.get("/api/audits").json()[0]["status"] == "completed"
    path = "/api/audits/" + uid
    assert client.get(path + "/findings").json()
    assert (
        json.loads(client.get(path + "/report").content)["profiles"]["train"]["rows"]
        == 2
    )
    assert (
        client.delete(path).status_code == 204 and client.get(path).status_code == 404
    )
    assert {p.name for p in tmp_path.iterdir()} == {"history.sqlite"}


@pytest.mark.parametrize(
    "files",
    [
        {"source": ("x.py", b"if :")},
        {"train": ("x.pkl", b"abc")},
        {"test": ("x.csv", b"x\n1\n")},
        {"source": ("a.ipynb", b"{}")},
    ],
)
def test_invalid_input_saved_failure(client, files):
    assert client.post("/api/audits", files=files).status_code == 422
    assert client.get("/api/audits").json()[0]["status"] == "failed"


def test_boundaries(client):
    assert (
        client.post(
            "/api/demo/run?scenario=clean",
            headers={"origin": "https://untrusted.example"},
        ).status_code
        == 403
    )
    assert (
        client.get("/api/health", headers={"host": "other.invalid"}).status_code == 400
    )
    assert (
        client.post("/api/audits", content=b"a" * (17 * 1024**2 + 1)).status_code == 413
    )
    assert client.post("/api/audits", data={"options": "[]"}).status_code == 422


def test_lab_and_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/api/detectors").json()["static.cv"]
    assert len(client.get("/api/demo/scenarios").json()) == 10
    assert client.post("/api/demo/run?scenario=target").status_code == 201
    assert client.post("/api/demo/run?scenario=unknown").status_code == 422
    assert client.get("/api/benchmarks").json()["cases"]


def test_inspection_is_private_and_bounded(client):
    files = {
        "dataset": ("example.CSV", b"feature,answer\nprivate,yes\n2,no\n3,no\n4,yes\n")
    }
    response = client.post("/api/datasets/inspect", files=files)
    assert response.json() == {"rows": 4, "columns": ["feature", "answer"]}
    assert response.headers["cache-control"] == "no-store"
    preview = client.post(
        "/api/datasets/inspect", files=files, data={"preview": "true"}
    ).json()
    assert preview["preview"] == [["private", "yes"], ["2", "no"], ["3", "no"]]
    assert client.get("/api/audits").json() == []


@pytest.mark.parametrize(
    "name,content",
    [
        ("script.py", b"x=1"),
        ("bad.parquet", b"bad"),
        ("big.csv", b"x" * (8 * 1024**2 + 1)),
    ],
)
def test_inspection_rejects_invalid_dataset(client, name, content):
    assert (
        client.post(
            "/api/datasets/inspect", files={"dataset": (name, content)}
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "parts,expected",
    [
        ({"train": ("folder/train.csv", b"x\n1\n")}, "Dataset · train.csv"),
        ({"source": ("folder/review.py", b"x = 1")}, "Source · review.py"),
        (
            {"train": ("a.csv", b"x\n1\n"), "test": ("b.csv", b"x\n3\n")},
            "Comparison · a.csv + b.csv",
        ),
    ],
)
def test_upload_name_in_history_and_detail(client, parts, expected):
    response = client.post("/api/audits", files=parts)
    assert response.status_code == 201
    uid = response.json()["id"]
    assert client.get(f"/api/audits/{uid}").json()["name"] == expected
    assert client.get("/api/audits").json()[0]["name"] == expected
