# Security and privacy model

Run one API process on a trusted local machine. Keep Uvicorn and Vite bound to loopback. The Compose configuration binds published ports to 127.0.0.1. Local processes with API access can read or delete audits. This release has no authentication, encryption at rest, tenant isolation or public-service hardening.

**Input boundary.** CSV input is decoded as UTF-8, checked for NUL bytes, duplicate/empty headers, malformed quoting and inconsistent record widths, then parsed by Pandas. Flat scalar Parquet is inspected with PyArrow before table conversion. Metadata limits apply to rows, columns, declared decoded bytes and Thrift structures. Limits are 8 MiB per table, 100,000 rows, 128 columns, one million cells and 32 MiB declared uncompressed Parquet data. Source is limited to 512 KiB and 30,000 AST nodes per complete source upload. The whole POST body is limited to 17 MiB. Upload preflight, parser libraries and in-process compute still consume memory. These bounds do not provide OS-level resource isolation.

**Uploaded content.** Python and notebook code are never imported or executed. Only code-cell text enters the AST scanner. Notebook outputs and HTML are ignored. Filename suffixes select a parser; actual parse and schema checks must also succeed. Pickle, joblib and executable models have no input route. Only built-in experiment functions can train a model. User filenames never determine a storage destination. Multipart parsing can spool files temporarily under framework control, then closes them at the end of the request.

**Browser boundary.** React renders evidence and snippets as escaped text. Local Host and browser Origin checks protect the API. Uploads use a same-origin Vite proxy. Browser requests from other origins receive no permissive CORS headers. Use the packaged dashboard and JSON OpenAPI endpoint for offline use. FastAPI's optional Swagger/ReDoc pages use upstream CDN assets. No analysis operation sends records, telemetry or source to a third party.

**Retention.** History lives under `.local/history.sqlite` unless AXIOM_DB is set. Reports include category names, class labels, column names, ranges and source snippets. A report can disclose sensitive information even without raw rows. Deletion removes the logical SQLite row. SQLite pages, backups and downloaded reports can outlive logical deletion. Logs avoid record values, and server-side failures log exception type. An interrupted audit is marked failed at the next supported single-process startup.

**Remaining risks.** Binary parsers and their native dependencies are part of the trusted computing base. Metadata limits depend partly on file declarations. There is no per-detector hard timeout or isolated worker. The CLI accepts paths from its local caller, including an explicit report destination. Do not expose this application as a multiuser upload endpoint; that use case needs authentication, per-user isolation, hard process limits and a separate threat review.

## V2 boundaries

Token count per logical statement, AST depth, scope-copy work and distinct source findings have separate caps. Unsupported branches and runtime dispatch may result in abstention. The external validation tutorial is packaged as inert text in the repository. Its license is retained beside it. HTML exports escape every user-derived string, use a restrictive content-security policy, contain no scripts and load no external resources. Review columns and code snippets before sharing. These checks still run in the trusted local API process.

## Release review

Malformed notebook schema errors return a generic validation message. A regression test checks that the cell content stays out of application logs. Top-category lists omit declared identifiers and columns flagged as identifier-like or high-cardinality. Other aggregates, class labels and source excerpts still warrant review before export. Dependency scan scope and residual risks are recorded in [the release audit](RELEASE_AUDIT.md).

## Guided dataset inspection

POST /api/datasets/inspect uses the same upload-size, table-shape and parser checks as analysis. At most two inspection calls parse tables concurrently. The default response contains row count and column names. The optional sample returns at most three rows by six columns with 80 characters per value. Responses use Cache-Control: no-store. The inspector does not write rows, previews or filenames to SQLite. A user viewing the preview can see sensitive values on screen.
