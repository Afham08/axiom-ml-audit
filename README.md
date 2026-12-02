# DataLeak

DataLeak audits the evidence behind a machine learning evaluation. Give it a training table, an optional test table, Python source, a notebook, or a combination. It runs locally and produces a structured report that can be inspected in a browser or consumed from the terminal.

A model can score well because it learned a generalizable relationship, saw the same records during training, or received information available only after prediction time. DataLeak measures overlap, examines feature relationships and traces recognizable source patterns. A person with knowledge of the collection process must interpret the evidence.

## Start on Windows

Use PowerShell in the repository root. The locked setup requires uv and Node.js 24 with npm. If uv is missing, install it with `py -m pip install uv` and reopen PowerShell if necessary. uv can install the requested Python interpreter. The normal setup creates an editable installation in `.venv`.

```powershell
uv sync --locked --python 3.12 --extra dev
npm.cmd --prefix frontend ci
.\.venv\Scripts\python -m uvicorn dataleak.api:app --host 127.0.0.1 --port 8000 --limit-concurrency 16
```

In a second terminal in the repository root:

```powershell
npm.cmd --prefix frontend run dev
```

Open [the dashboard](http://127.0.0.1:5173). Start with **Demo laboratory → Target Leakage → Run demo**. Expand the proxy finding and inspect its held-out score and equal-value fraction. Switch to Dataset explorer to compare the partitions. The JSON report link exports the same evidence displayed by the console. API routes and schemas are available in [OpenAPI](http://127.0.0.1:8000/openapi.json).

**Prepared workspace on this machine.** The verified 3.12 environment is already in `.local\venv312`. For immediate use, replace `.\.venv\Scripts\` with `.\.local\venv312\Scripts\` in the commands. The bootstrap environment in `.venv` uses the machine's original Python 3.14. Running the locked setup above may replace that disposable environment.

## Terminal workflows

```powershell
.\.venv\Scripts\dataleak --help
.\.venv\Scripts\dataleak demo target
.\.venv\Scripts\dataleak audit-code examples/preprocessing_before_split.py --json
.\.venv\Scripts\python examples/export_fixture.py duplicates .local/duplicates
.\.venv\Scripts\dataleak audit --train .local/duplicates/train.csv --test .local/duplicates/test.csv --target label
.\.venv\Scripts\dataleak benchmark --output .local/benchmark.json
```

Use `--task regression` for numerical outcomes, `--group`, `--identifier` and `--time` to declare evaluation roles, and repeat `--exclude` to remove columns before profiling. For a reported test accuracy, add `--metric accuracy --reported 0.97 --prediction predicted_label`. Supply the prediction column in the test table. Threshold controls include `--association`, `--alpha` and `--shift-effect`. A completed audit exits 0 even when it finds issues. Invalid input or arguments exit 2. The CLI operates independently of SQLite and the web service.

Without uv, Python 3.12 users can create a venv and install `python -m pip install -e ".[dev]"`. This fallback resolves versions within the project ranges. Use uv.lock for reproducible development.

## What runs

| Area | Implemented checks and outputs |
|---|---|
| Profile | Dimensions, types, missingness, duplicates, uniqueness, dominance, cardinality, possible identifiers, top categories, class counts, numerical summaries, IQR outliers and correlation matrix |
| Contamination | Matching feature tuples, labeled rows, conflicting outcomes, shared identifiers/groups and UTC cutoff violations |
| Target association | Equality, strong Pearson/Spearman relationships, repeated deterministic mappings, name hints, MI estimates and one-feature holdout performance |
| Shift | KS statistic, Wasserstein distance, smoothed PSI, categorical JS divergence, conditional chi-square, missingness and target shift, BH correction |
| Evaluation | Class imbalance, accuracy under imbalance, small test cohorts, declared random splits with group/time roles, reported accuracy/MAE/RMSE reconciliation |
| Source | Pre-split transforms and selection, resampling, test fit/fit_transform, training scores labeled as test, test scoring in loops, explicit target selection and transformed inputs to CV |
| Lab | Ten seeded scenarios, two hard benchmark cases, paired classification and regression experiments |
| Interface | History, upload, severity-grouped evidence, dataset explorer, experiments, benchmarks, documentation and JSON/standalone HTML exports |

## Verification and benchmark

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\ruff check dataleak tests
.\.venv\Scripts\mypy dataleak
npm.cmd --prefix frontend run build
$env:DATALEAK_PYTHON = ".venv\Scripts\python.exe"
$env:BROWSER_CHANNEL = "msedge"
npm.cmd --prefix frontend test
```

Browser tests start their own local servers and use a separate SQLite file. Stop any instances on ports 8000 and 5173 first. On systems without Edge, install Playwright Chromium from the frontend directory using `npx playwright install chromium` and omit BROWSER_CHANNEL.

The original 82 labeled pairs now produce 12 true positives and 70 true negatives. The separate expanded suite has 20 scored cases (10 TP, 9 TN, 1 FP, 0 FN) and four abstentions. One attributed external tutorial contributes a full-file case and an excerpt. Labels were assigned by the implementation agent. [Results and denominators](BENCHMARKS.md)

### Verify the reported function regression

Upload `examples/independent_preprocessing.py` under **New audit → Python or notebook**, or use the prepared interpreter from PowerShell:

```powershell
.\.local\venv312\Scripts\dataleak audit-code examples/independent_preprocessing.py --json
.\.local\venv312\Scripts\python -m validation.run --output .local/expanded.json
```

Expand **Full-data operation feeds a split**. The evidence points to line 7 inside `module.train_model`; the later split uses the transformed matrix. Source coverage appears alongside the three unavailable dataset families. Existing saved reports remain readable and carry their original results.

Use `--available-at-prediction COLUMN` to record known feature availability, and `--returning-entities` when shared identifiers are expected in the test cohort. Strong statistical signals still require interpretation. The report page supports JSON and script-free HTML exports.

## Docker

From the root, run `docker compose up --build`. Open the same dashboard URL. API and Vite ports are published on loopback. A named volume retains history across restarts. Stop both services with `docker compose down`. Docker configuration was supplied but could not be executed on the development machine.

## Structure and study materials

```text
dataleak/             engine, statistical checks, AST scanner, API, CLI, experiment snapshot
examples/             runnable workflows and fixture export
tests/                engine, parser, API, CLI and laboratory tests
frontend/src/         typed React pages and shared components
frontend/tests/       Playwright workflows
.github/workflows/    Windows/Linux checks and browser build
```

Read [the walkthrough](CODEBASE_WALKTHROUGH.md) alongside [the learning guide](LEARNING_GUIDE.md). [Architecture](ARCHITECTURE.md), [algorithm notes](ALGORITHMS.md), [design decisions](DECISIONS.md) and [interview preparation](INTERVIEW_PREPARATION.md) explain implementation choices. [Progress](PROGRESS.md) records verification and outstanding work.

## Scope and privacy

The API is designed for a single trusted local user. The analysis path requires no network calls or credentials. Source files are parsed as syntax. Saved reports contain aggregate statistics, category labels, column names and selected code snippets that can be sensitive. Dataset previews, fuzzy duplicate search, general cross-function analysis and general model evaluation are outside this release. Group/time metadata limits the single-feature holdout. Absence of findings leaves untested risks. [Security model](SECURITY.md)

Original project code is available under the [MIT license](LICENSE). NumPy, Pandas, SciPy, scikit-learn, PyArrow, nbformat, Pydantic, FastAPI, React and the other dependencies retain their respective licenses.
