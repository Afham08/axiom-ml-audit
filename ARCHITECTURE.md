# Architecture

One Python package serves two entry points. The CLI uses the engine directly. The API adds transport, persistence and lifecycle control. Detectors neither read HTTP requests nor query SQLite.

```mermaid
flowchart LR
    UI[React console] -->|same-origin /api| API[FastAPI]
    API -->|bounded file bytes| Read[read_table / source parser]
    CLI[CLI] --> Read
    Read --> Engine[engine.audit]
    Engine --> Tables[profile / overlap / target / shift / evaluation]
    Engine --> AST[static.scan]
    Tables --> Report[Pydantic Report]
    AST --> Report
    Report --> CLI
    Report --> API
    API --> DB[(SQLite)]
    DB --> UI
    Lab[Seeded fixtures] --> Engine
```

The DB-to-UI arrow represents a report read through the API. See `frontend/src/types.ts::api` for the common fetch/error path.

## Contracts

`Options` validates roles, task, thresholds and the metric declaration. `audit(train, test, options, source)` accepts DataFrames and an optional (filename, bytes) pair. `read_table` owns file-level validation. The engine validates cross-table schemas, removes excluded columns and converts nonfinite inputs to missing values before feature analysis. A prediction column is reserved for metric reconciliation and removed from feature analysis.

Detector functions append to the same `Report` using `Report.record`. Each record has a unique ID and stable detector key. Category, column and source-location evidence support grouping. Severity and confidence capture distinct judgments. Completed counts count records, including per-column tests. Skips can summarize a whole unavailable family. The aggregate is a coverage inventory, not a fixed-denominator checklist.

## Request and storage lifecycle

1. Vite proxies same-origin requests to the local FastAPI service. `RequestBoundary` checks browser mutation origins and bounds request bytes before multipart parsing.
2. `create` parses the options. `execute` reserves the single analysis slot and inserts a running row in a short transaction. Under concurrent analysis the second request receives HTTP 429.
3. FastAPI runs the synchronous analysis in a worker thread. A completed report and summary are written together. Validation failures produce an HTTP error and a failed history entry. The raw upload is released when the request ends.
4. The browser fetches the audit by UUID. Filters and explorer tabs operate on that same report. Downloads return the stored JSON with an attachment header.
5. `DELETE /api/audits/{id}` removes the row containing both metadata and report. Startup marks abandoned running rows failed. Use one API process per database.

SQLite has one table, `audits(id PRIMARY KEY, created, name, status, summary, report)`. Dates are UTC. JSON storage keeps evidence with its originating report and makes deletion atomic. The history query returns the 100 most recent entries. The benchmark snapshot is versioned package data, shared by all users of that installation.

## API surface

GET health, detectors and benchmarks return operational status, a detector catalog and the saved fixture result. POST audits takes multipart train/test/source fields and an options JSON string. GET audits lists history. GET audit detail, findings and report retrieve different views. GET demo/scenarios lists fixture names and POST demo/run accepts a scenario query parameter. GET demo/experiments recomputes two trusted model comparisons. Route definitions and exact response behavior are in `axiom_ml_audit/api.py`.

The API processes an audit within the POST request. Other clients can inspect running or failed history while it works. There is no distributed task queue. Scale, background cancellation and authentication would require a different deployment design.

## Source coverage and exports in V2

`static.scan` owns decoding, bounded parsing and notebook ordering. `source_flow.Flow` owns ordered lexical environments, origin sites, fitted transformer identities and simple direct-call summaries. Its coverage object records recognized calls, inspected blocks and reasons for incomplete analysis. A notebook parse error, an unsupported scope and a missing data input have distinct representations. The engine's summary counts finding records; one record can represent a family of structural checks.

`GET /api/audits/{id}/report` retains JSON semantics. The optional `?format=html` renders a standalone escaped document from the stored report. No database migration is needed. The React report reads coverage optionally for earlier records. `GET /api/benchmarks/expanded` serves the separate labeled validation snapshot. Both benchmark endpoints are read-only.
