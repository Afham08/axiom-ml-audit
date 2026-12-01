# Development record
Started from an empty workspace. Local interpreter is Python 3.14 on Windows. See the verification ledger below for release evidence.


## Handover — 2026-12-01

| Milestone | Implementation and verification |
|---|---|
| 1. Functional core | CSV/flat Parquet ingestion, profiles, indexed overlap, target associations, shift, evaluation evidence, typed reports and terminal commands implemented. Unit and CLI tests passed. |
| 2. Static auditor | Python/notebook parsing, role and assignment tracking, original line/cell evidence and conservative scikit-learn rules implemented. Tested positive cases, clean code, unrelated transforms, inert source and cross-cell origins. |
| 3. Laboratory | Ten demo scenarios, two challenge cases, two model comparisons, a fixture exporter, benchmark command and measured JSON snapshot. Repeated execution matched every saved classification and experiment metric. |
| 4. Local web app | SQLite audit lifecycle, bounded multipart API, report retrieval/deletion and seven dashboard views implemented. Browser tests used live endpoints and real uploaded fixtures. |
| 5. Release engineering | MIT license, uv/npm locks, editable installation, built wheel, CI and optional Compose configuration, walkthrough and study guides. Native Windows verified. Hosted CI and containers remain unexecuted. |

## Verification ledger

- Python 3.12.16 on Windows. Final Pytest run: **54 passed in 7.46 s**. One upstream FastAPI/Starlette test-client deprecation warning concerning httpx.
- Final Playwright run: **3 passed in 13.0 s** in headless Edge. Uploaded, inspected and deleted audits at 390px and 1280px; checked horizontal overflow; launched a target demo, expanded evidence and opened benchmark results.
- Ruff passed. mypy passed across 13 package source files. Strict TypeScript compilation and Vite production build passed.
- The locked editable installation and package entry point worked. Offline wheel construction succeeded and included the benchmark JSON. The Python lock consistency check passed.
- Saved synthetic result: 82 pairs, 11 TP, 1 FP, 69 TN, 1 FN. Precision/recall/F1 each 0.9167. Independent rerun in the same environment reproduced labels and model metrics.
- Both executable preprocessing examples returned balanced accuracy 0.928571 on their shared fixture. Pre-split scaling remains methodologically questionable even though the reported scores coincide.
- Backend and frontend started on loopback with the prepared environment. Dashboard returned HTTP 200 and its proxied health endpoint returned ok. Browser tests use a separate database from the running workspace.
- Use README.md for fresh installation and ALGORITHMS.md for thresholds and assumptions. Raw user uploads are not retained as project artifacts.

## Remaining work and boundaries

Docker is unavailable on this machine. GitHub Actions is configured; no remote was created or pushed. Light theme only. History displays the most recent 100 records. CSV inference, abbreviated category summaries, exact-only duplicate detection, limited AST scope and sparse-data statistics constrain interpretation. Source-only audits cannot recover dataset properties. The random single-feature probe skips declared time/group designs. The benchmark covers selected detector IDs, and most scenarios show detector evidence without separate fitted-model comparisons.

For a next validation milestone, collect an independently labeled corpus of real ML workflows with feature availability and split intent recorded before inspecting alerts. Evaluate abstentions and false positives per detector and domain. Add group-aware and forward-only predictive probes with dedicated negative controls.
