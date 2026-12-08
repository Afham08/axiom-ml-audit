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

## V2 handover — 2026-12-02

Starting point: clean checkout at dc23ae4. Reproduced 54 Python tests, 3 desktop/mobile browser workflows and 11 TP, 69 TN, 1 FP, 1 FN before modifying the detector. The independently supplied function was saved verbatim in examples/independent_preprocessing.py. The regression test first failed with an empty findings list. V1 returned immediately on function/class definitions and then reported a successful no-match check.

The revised scanner tracks ordered lexical bindings and original evidence locations, checks function/method bodies, and summarizes simple direct fit wrappers. Unsupported flow and partial analysis have explicit coverage. Prediction-time declarations, descriptive name hints and returning-entity intent augment the dataset checks. Old saved reports and the historical benchmark remain readable.

The V2 UI presents structured evidence, highlighted source, missingness and overlap bars, per-feature profiles, measured demo comparisons, expanded validation, clean states and coverage. Corrected literal mojibake in React source was the encoding fix. The API and downloaded JSON retained valid Unicode. The standalone HTML export escapes untrusted text and includes a sensitivity notice.

Final verification on Windows/Python 3.12.16:
- 76 Python tests passed in 5.71 seconds. One upstream test-client deprecation warning remains.
- Six Edge workflows passed in 20.8 seconds at 390px and 1280px. A preceding run lost its local test server during concurrent build/verification; the isolated rerun passed without changing an assertion.
- Ruff and mypy passed across the analysis package. TypeScript/Vite built successfully. uv verified the lock and built an offline wheel. Wheel inspection confirmed both revised snapshots, the historical snapshot and the report/analyzer modules.
- The unchanged original suite scored 12 TP, 70 TN, 0 FP, 0 FN. Expanded evaluation scored 10 TP, 9 TN, 1 FP and 0 FN with four abstentions. Both per-case ledgers reproduced on the final code.
- CLI verification of the reported example returned static.before_split, four recognized source calls and three skipped dataset families. The final dashboard returned HTTP 200, its proxied health check returned ok, and the expanded benchmark endpoint returned the measured counts.
- Docker was unavailable. CI configuration remains in the checkout; hosted CI was not executed. Publication, remote pushes and independent human labeling remain outside this local verification.

Before publication, independently review labels on additional real workflows, include examples that exercise abstention, and run the packaged Docker and CI workflows on supported runners. BENCHMARKS.md documents the external tutorial, metrics and denominators. ALGORITHMS.md documents unsupported analysis and resource bounds.

## Initial release candidate

V2 baseline reproduced at 63b4cab. Release cases were frozen at 65550fb before scoring. Two previously missed source cases and additional input, privacy and numerical defects received regression coverage. The final Windows gate passed 96 Python tests and 9 browser tests. See [the release audit](RELEASE_AUDIT.md) for measurements, scope and open verification items.

## Axiom migration · 2026-12-08

The former DataLeak product now uses Axiom branding, the axiom_ml_audit package and the axiom-audit CLI. The workspace directory stayed in place. The earlier release audit records the previous name and measurements.

| Local regression gate | Before | After |
|---|---:|---:|
| Python tests | 96 | 97 |
| Edge browser tests | 9 | 9 |
| Original benchmark TP / TN / FP / FN | 12 / 70 / 0 / 0 | 12 / 70 / 0 / 0 |
| Expanded benchmark TP / TN / FP / FN, unsupported | 10 / 9 / 1 / 0, 4 | 10 / 9 / 1 / 0, 4 |
| Frozen source regression TP / TN / FP / FN, abstained | 8 / 5 / 0 / 0, 1 | 8 / 5 / 0 / 0, 1 |

The case ledgers matched after excluding runtime. The extra Python test covers legacy database selection, precedence of the new setting and exact retrieval of stored JSON. A read-only comparison across all columns of the seven original SQLite rows matched before and after startup. Edge opened all seven reports and their JSON endpoints, then checked the five dashboard routes without observed console or HTTP errors. Mobile and desktop automation exercised upload, finding evidence, exports and deletion using a separate test database.

Ruff, mypy, TypeScript, Vite and the wheel build passed. An isolated wheel install exposed the new CLI and all three packaged benchmark snapshots. The standalone CLI identified the independent example at line 7. The Windows development environment now has a single active project distribution. Docker execution was unavailable and hosted Actions were not run.

## Guided analysis

Reproduced 97 Python and 9 Edge tests before editing. The guided interface passed 101 Python tests and 12 Edge tests, including optional target selection, drag-and-drop, separate format and size limits, preview privacy, comparison and complete-workflow uploads. Ruff, mypy, TypeScript and Vite passed. Original, expanded and frozen source benchmark outputs matched baseline after excluding timings. The home and upload screenshots in docs/images use synthetic data.
