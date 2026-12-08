# AXIOM — Machine Learning Reliability Auditor

**Reliable models begin with reliable foundations.**

The repository and Python distribution use `axiom-ml-audit`, imports use `axiom_ml_audit`, and the command is `axiom-audit`. Run from the same workspace root to retain the default history. Use `AXIOM_DB` to select a custom history database. Existing reports and identifiers remain readable.

Axiom audits the evidence behind a machine learning evaluation. Give it a training table, an optional test table, Python source, a notebook, or a combination. It runs locally and produces a structured report that can be inspected in a browser or consumed from the terminal.

A model can score well because it learned a generalizable relationship, saw the same records during training, or received information available only after prediction time. Axiom measures overlap, examines feature relationships and traces recognizable source patterns. A person with knowledge of the collection process must interpret the evidence.

![A distribution-shift finding expanded in the running local dashboard, using synthetic data](docs/images/shift-report.png)

## Guided analysis

Choose a dataset, a train/test comparison, a source check or a complete workflow on Overview. Each upload area accepts one file by drag-and-drop or **Browse files**.

| Upload area | Supported formats | Maximum per file |
|---|---|---|
| Dataset, training dataset or testing dataset | UTF-8 CSV (.csv), flat Parquet (.parquet) | 8 MiB |
| Machine learning source code | Python (.py), Jupyter Notebook (.ipynb) | 512 KiB |

A comparison needs both datasets. A complete workflow needs training data and source, with an optional testing dataset. The local inspector shows dimensions and column names. Choose a target if you want checks that require an outcome. **Preview sample values** reveals up to three rows and six columns, with up to 80 characters per value. Inspection creates no history entry. **Run audit** saves a report. Use **Audit history** to reopen it or **Data explorer** to inspect column profiles.

[Desktop workspace](docs/images/workspace-1440.png) · [Mobile workspace](docs/images/workspace-375.png) · [Dataset upload screenshot](docs/images/guided-upload.png)

New uploads store an audit type and filenames in the existing SQLite name field. Only basenames (up to 160 characters per file) are included. A comparison lists both dataset names, and a workflow includes its source name. Older rows keep their saved titles. Search and sorting operate on the latest 100 entries returned by the history API.

## How an audit runs

```mermaid
flowchart LR
    Browser[React dashboard] --> API[FastAPI]
    API --> Audit[Audit engine]
    CLI[Command line] --> Audit
    Audit --> Tables[Profiles and statistical detectors]
    Audit --> AST[Source and notebook AST analysis]
    Tables --> Report[Structured report]
    AST --> Report
    Report --> CLI
    Report --> DB[(SQLite API history)]
    DB --> Browser
```

For example, the contamination demo reports **32 matching test rows**. A row can match on both features and label. Adding both finding counts would overstate the number of affected records.

## Start on Windows

Use PowerShell in the repository root. The locked setup requires uv and Node.js 24 with npm. If uv is missing, install it with `py -m pip install uv` and reopen PowerShell if necessary. uv can install the requested Python interpreter. The normal setup creates an editable installation in `.venv`.

```powershell
uv sync --locked --python 3.12 --extra dev
npm.cmd --prefix frontend ci
.\.venv\Scripts\python -m uvicorn axiom_ml_audit.api:app --host 127.0.0.1 --port 8000 --limit-concurrency 16
```

In a second terminal in the repository root:

```powershell
npm.cmd --prefix frontend run dev
```

Open [the dashboard](http://127.0.0.1:5173). Start with **Sample audits → Target Leakage → Run demo**. Expand the proxy finding and inspect its held-out score and equal-value fraction. Switch to Dataset explorer to compare the partitions. The JSON report link exports the same evidence displayed by the console. API routes and schemas are available in [OpenAPI](http://127.0.0.1:8000/openapi.json).

## Terminal workflows

```powershell
.\.venv\Scripts\axiom-audit --help
.\.venv\Scripts\axiom-audit demo target
.\.venv\Scripts\axiom-audit audit-code examples/preprocessing_before_split.py --json
.\.venv\Scripts\python examples/export_fixture.py duplicates .local/duplicates
.\.venv\Scripts\axiom-audit audit --train .local/duplicates/train.csv --test .local/duplicates/test.csv --target label
.\.venv\Scripts\axiom-audit benchmark --output .local/benchmark.json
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
.\.venv\Scripts\ruff check axiom_ml_audit tests
.\.venv\Scripts\mypy axiom_ml_audit
npm.cmd --prefix frontend run build
$env:AXIOM_PYTHON = ".venv\Scripts\python.exe"
$env:BROWSER_CHANNEL = "msedge"
npm.cmd --prefix frontend test
```

Browser tests start their own local servers and use a separate SQLite file. Stop any instances on ports 8000 and 5173 first. On systems without Edge, install Playwright Chromium from the frontend directory using `npx playwright install chromium` and omit BROWSER_CHANNEL.

The original 82 labeled pairs now produce 12 true positives and 70 true negatives. The separate expanded suite has 20 scored cases (10 TP, 9 TN, 1 FP, 0 FN) and four abstentions. One attributed external tutorial contributes a full-file case and an excerpt. Labels were assigned by the implementation agent. [Results and denominators](BENCHMARKS.md)

### Verify the reported function regression

Upload `examples/independent_preprocessing.py` under **New audit → Source-code analysis**, or run these commands after the locked setup:

```powershell
.\.venv\Scripts\axiom-audit audit-code examples/independent_preprocessing.py --json
.\.venv\Scripts\python -m validation.run --output expanded-local.json
```

Expand **Full-data operation feeds a split**. The evidence points to line 7 inside `module.train_model`; the later split uses the transformed matrix. Source coverage appears alongside the three unavailable dataset families. Existing saved reports remain readable and carry their original results.

Use `--available-at-prediction COLUMN` to record known feature availability, and `--returning-entities` when shared identifiers are expected in the test cohort. Strong statistical signals still require interpretation. The report page supports JSON and script-free HTML exports.

## Docker

From the root, run `docker compose up --build`. Open the same dashboard URL. API and Vite ports are published on loopback. A named volume retains history across restarts. When moving an existing Compose deployment to a differently named checkout, pass its original Compose project name with `docker compose -p ORIGINAL_PROJECT up --build` to reuse its history volume. Stop both services with `docker compose down`. Docker configuration was supplied but could not be executed on the development machine.

## Structure and study materials

```text
axiom_ml_audit/             engine, statistical checks, AST scanner, API, CLI, experiment snapshot
examples/             runnable workflows and fixture export
tests/                engine, parser, API, CLI and laboratory tests
frontend/src/         typed React pages and shared components
frontend/tests/       Playwright workflows
.github/workflows/    Windows/Linux checks and browser build
```

Read [the walkthrough](CODEBASE_WALKTHROUGH.md) alongside [the learning guide](LEARNING_GUIDE.md). [Architecture](ARCHITECTURE.md), [algorithm notes](ALGORITHMS.md), [design decisions](DECISIONS.md) and [interview preparation](INTERVIEW_PREPARATION.md) explain implementation choices. [Progress](PROGRESS.md) records verification and outstanding work.

## Scope and privacy

The API is designed for a single trusted local user. The analysis path requires no network calls or credentials. Source files are parsed as syntax. Saved reports contain aggregate statistics, category labels, column names and selected code snippets that can be sensitive. Fuzzy duplicate search, general cross-function analysis and general model evaluation are outside this release. Group/time metadata limits the single-feature holdout. Absence of findings leaves untested risks. [Security model](SECURITY.md)

Original project code is available under the [MIT license](LICENSE). NumPy, Pandas, SciPy, scikit-learn, PyArrow, nbformat, Pydantic, FastAPI, React and the other dependencies retain their respective licenses.

## Release evidence and related tools

The Axiom migration passed 97 Python tests and 9 Edge browser tests on Windows. The earlier 0.1.0 release check passed 96 Python tests and 9 Edge tests. On the frozen source challenge, the first run found six of eight expected alerts and raised zero false alarms on five negative cases. One case was ambiguous. After two fixes all eight alerts were detected on the same inputs. The labels still need independent human review. [Engineering audit](RELEASE_AUDIT.md)

On a seeded 80/20 split with 100,000 total rows, CSV loading took 0.101 seconds and the in-memory audit took 0.402 seconds. Peak process working set was 188.2 MiB. The 1,000- and 10,000-row audits took 0.071 and 0.213 seconds. These are single Windows runs on narrow generated tables. [Timings and environment](validation/release/performance.json)

Deepchecks provides configurable validation suites for tabular datasets and models. Axiom combines table checks with a bounded static scan of uploaded Python and notebooks, and can produce a report from source alone. The scikit-learn pitfalls guide explains the preprocessing mistakes behind several of the validation cases. No head-to-head accuracy study was conducted. [Deepchecks tabular quickstart](https://docs.deepchecks.com/stable/tabular/auto_tutorials/quickstarts/plot_quickstart_in_5_minutes.html) · [scikit-learn common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html)

For a first contribution, reproduce a finding, document when its inputs are available, and add a clean counterexample. [Contribution guide](CONTRIBUTING.md) · [Study roadmap](STUDY_ROADMAP.md) · [Project defense](PROJECT_DEFENSE.md) · [Portfolio material](PORTFOLIO.md) · [Changelog](CHANGELOG.md)
