"""Loopback API with request limits applied before multipart parsing."""

import json
import logging
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import UTC, datetime
from pathlib import Path
from threading import BoundedSemaphore
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from starlette.datastructures import Headers
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .engine import audit
from .html_report import render_html
from .ingest import MAX_BYTES, read_table
from .lab import RESULT_PATH, SCENARIOS, experiments, run_demo
from .model import Options
from .static import REMEDIES


@asynccontextmanager
async def lifespan(app):
    # The supported deployment has one API process per database.
    with closing(connect()) as db, db:
        db.execute("UPDATE audits SET status='failed' WHERE status='running'")
    yield


app = FastAPI(
    title="Axiom — Machine Learning Reliability Auditor",
    version="0.1.0",
    lifespan=lifespan,
)
slot = BoundedSemaphore(1)
log = logging.getLogger("axiom_ml_audit")
DETECTORS = {
    "target.association": "Target copies, correlations, deterministic mappings and held-out prediction",
    "profile.identifier": "High-uniqueness identifier candidates",
    "shift.distribution": "Feature and label distributions, missingness, practical effects and adjusted significance",
    "evaluation.reported": "Reconcile supplied predictions with reported accuracy, MAE or RMSE",
    "evaluation.split": "Declared random split with time or entity structure",
    "evaluation.sample": "Small test partition",
    "evaluation.imbalance": "Minority class prevalence",
    "evaluation.metric": "Accuracy under imbalance",
    **{
        "overlap." + k: v
        for k, v in dict(
            features="Feature tuple matches",
            exact="Labeled row matches",
            conflict="Conflicting labels",
            identifier="Shared identifiers",
            group="Shared groups",
            time="Temporal ordering",
        ).items()
    },
    **{"static." + k: v for k, v in REMEDIES.items()},
}


class RequestBoundary:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] in {"POST", "DELETE"}:
            headers = Headers(scope=scope)
            origin = headers.get("origin")
            if origin and origin not in {
                f"http://{host}:{port}"
                for host in ("localhost", "127.0.0.1")
                for port in (5173, 8000)
            }:
                return await JSONResponse({"detail": "Local origin required."}, 403)(
                    scope, receive, send
                )
            if scope["method"] == "POST":
                body = bytearray()
                while True:
                    msg = await receive()
                    if msg["type"] == "http.disconnect":
                        return
                    chunk = msg.get("body", b"")
                    if len(body) + len(chunk) > 17 * 1024**2:
                        return await JSONResponse(
                            {"detail": "Request exceeds 17 MiB."}, 413
                        )(scope, receive, send)
                    body.extend(chunk)
                    if not msg.get("more_body"):
                        break

                sent = False

                async def replay():
                    nonlocal sent
                    if sent:
                        return await receive()
                    sent = True
                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False,
                    }

                return await self.app(scope, replay, send)
        await self.app(scope, receive, send)


app.add_middleware(RequestBoundary)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


def connect():
    path = Path(
        os.environ.get("AXIOM_DB")
        or os.environ.get("DATALEAK_DB")
        or ".local/history.sqlite"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS audits(id TEXT PRIMARY KEY, created TEXT, name TEXT, status TEXT, summary TEXT, report TEXT)"
    )
    return db


def execute(name, operation):
    if not slot.acquire(blocking=False):
        raise HTTPException(429, "An audit is already running.")
    uid = uuid4().hex
    try:
        with closing(connect()) as db, db:
            db.execute(
                "INSERT INTO audits VALUES(?,?,?,?,?,?)",
                (uid, datetime.now(UTC).isoformat(), name, "running", "{}", "{}"),
            )
        try:
            report = operation()
            payload = report.model_dump_json()
            with closing(connect()) as db, db:
                db.execute(
                    "UPDATE audits SET status='completed',summary=?,report=? WHERE id=?",
                    (json.dumps(report.summary), payload, uid),
                )
        except Exception as exc:
            with closing(connect()) as db, db:
                db.execute("UPDATE audits SET status='failed' WHERE id=?", (uid,))
            if isinstance(exc, (ValueError, UnicodeError, RecursionError)):
                raise HTTPException(
                    422,
                    {
                        "message": "Invalid input. Check file format, schema and selected columns.",
                        "audit_id": uid,
                    },
                ) from exc
            log.error("Audit failed: %s", type(exc).__name__)
            raise HTTPException(
                500, {"message": "Audit failed.", "audit_id": uid}
            ) from exc
        return {"id": uid, "status": "completed", "summary": report.summary}
    finally:
        slot.release()


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/detectors")
def detectors():
    return DETECTORS


inspection_slots = BoundedSemaphore(2)


@app.post("/api/datasets/inspect")
def inspect_dataset(dataset: UploadFile = File(...), preview: bool = Form(False)):
    if not inspection_slots.acquire(blocking=False):
        raise HTTPException(429, "Dataset inspection is busy. Please try again.")
    try:
        table = read_table(dataset.filename or "", dataset.file.read(MAX_BYTES + 1))
        if any(not isinstance(c, str) or not c.strip() for c in table.columns):
            raise ValueError("Invalid column names.")
        result = dict(rows=len(table), columns=table.columns.tolist())
        if preview:
            cells = table.iloc[:3, :6].astype("string").fillna("")
            result["preview"] = [
                [value[:80] for value in row]
                for row in cells.itertuples(index=False, name=None)
            ]
        return JSONResponse(result, headers={"Cache-Control": "no-store"})
    except (ValueError, OverflowError, OSError):
        raise HTTPException(
            422,
            "Cannot read this dataset. Use a valid UTF-8 CSV or flat Parquet table within the upload limits.",
        ) from None
    finally:
        inspection_slots.release()


@app.post("/api/audits", status_code=201)
def create(
    train: UploadFile | None = File(None),
    test: UploadFile | None = File(None),
    source: UploadFile | None = File(None),
    options: str = Form("{}"),
):
    try:
        opt = Options.model_validate_json(options)
    except ValueError:
        raise HTTPException(422, "Invalid audit options.") from None

    def analyze():
        tables = []
        for upload in (train, test):
            tables.append(
                read_table(upload.filename or "", upload.file.read(MAX_BYTES + 1))
                if upload
                else None
            )
        src = (
            (
                Path((source.filename or "").replace("\\", "/")).name,
                source.file.read(512 * 1024 + 1),
            )
            if source
            else None
        )
        return audit(tables[0], tables[1], opt, src)

    filenames = [
        Path((upload.filename or "").replace("\\", "/")).name[:160] or "Unnamed file"
        for upload in (train, test, source)
        if upload
    ]
    if train and source:
        kind = "Workflow"
    elif train and test:
        kind = "Comparison"
    elif source:
        kind = "Source"
    else:
        kind = "Dataset"
    name = f"{kind} · " + " + ".join(filenames) if filenames else "Local audit"
    return execute(name, analyze)


@app.get("/api/audits")
def history():
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id,created,name,status,summary FROM audits ORDER BY created DESC LIMIT 100"
        )
        return [dict(dict(row), summary=json.loads(row["summary"])) for row in rows]


def lookup(uid):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM audits WHERE id=?", (uid,)).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown audit.")
    return row


@app.get("/api/audits/{uid}")
def detail(uid: str):
    row = lookup(uid)
    return dict(
        id=uid,
        status=row["status"],
        created=row["created"],
        name=row["name"],
        report=json.loads(row["report"]),
    )


@app.get("/api/audits/{uid}/findings")
def findings(uid: str):
    return detail(uid)["report"].get("findings", [])


@app.get("/api/audits/{uid}/report")
def export(uid: str, format: Literal["json", "html"] = "json"):
    row = lookup(uid)
    if row["status"] != "completed":
        raise HTTPException(409, "Report unavailable.")
    if format == "html":
        return Response(
            render_html(json.loads(row["report"])),
            media_type="text/html",
            headers={"Content-Disposition": f'attachment; filename="audit-{uid}.html"'},
        )
    return Response(
        row["report"],
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="audit-{uid}.json"'},
    )


@app.delete("/api/audits/{uid}", status_code=204)
def delete(uid: str):
    with closing(connect()) as db, db:
        if not db.execute(
            "DELETE FROM audits WHERE id=? AND status!='running'", (uid,)
        ).rowcount:
            if db.execute("SELECT 1 FROM audits WHERE id=?", (uid,)).fetchone():
                raise HTTPException(409, "Audit is running.")
            raise HTTPException(404, "Unknown audit.")
    return Response(status_code=204)


@app.get("/api/demo/scenarios")
def scenarios():
    return list(SCENARIOS)


@app.post("/api/demo/run", status_code=201)
def demo(scenario: str):
    if scenario not in SCENARIOS:
        raise HTTPException(422, "Unknown scenario.")
    return execute("Demo / " + scenario, lambda: run_demo(scenario))


@app.get("/api/demo/experiments")
def comparison():
    return experiments()


@app.get("/api/benchmarks")
def benchmarks():
    if not RESULT_PATH.is_file():
        raise HTTPException(404, "Benchmark snapshot unavailable.")
    return json.loads(RESULT_PATH.read_text(encoding="utf8"))


@app.get("/api/benchmarks/expanded")
def expanded_benchmarks():
    return json.loads(
        RESULT_PATH.with_name("benchmark-expanded.json").read_text(encoding="utf8")
    )
