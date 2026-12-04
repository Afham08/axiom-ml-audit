# DataLeak 0.1.0 engineering audit

## Release decision

Ready for a local, single-user initial release candidate on the verified Windows setup. The review found no remaining critical correctness defect or known high-severity security issue in that scope. The highest-value next validation is an independent reviewer labeling new workflows. Docker execution, hosted CI, other browsers and external human validation are open. No package or remote release was published.

## Baseline and final gates

| Check | V2 at 63b4cab | Release candidate |
|---|---|---|
| Python suite | 76 passed | 96 passed in a clean locked Python 3.12 environment |
| Playwright with Windows Edge | 6 passed | 9 passed |
| Ruff, mypy, TypeScript, production build, wheel build | Passed | Passed |
| Original fixture pairs | 12 TP, 70 TN, 0 FP, 0 FN | Reproduced |
| Expanded cases | 10 TP, 9 TN, 1 FP, 0 FN, 4 unsupported | Reproduced |

The expanded false positive is a legitimate strong predictor. The target detector reports a statistical suspicion, and reviewers need prediction-time information to resolve it. See [benchmark definitions and case-level evidence](BENCHMARKS.md).

## Frozen source challenge

Commit 65550fb fixed 14 inputs and labels before scoring. Four cases use attributed text from one BSD-licensed scikit-learn tutorial. Ten were authored for this review. Each case identifies a single rule to score, the prediction-time assumption and the rationale. Definite and suspected labels count as positives. An alert on another rule cannot rescue a miss. Ambiguous or unsupported cases are excluded from precision and recall. The coding agent assigned these labels. Four excerpts from one tutorial offer limited external diversity. [Review manifest](validation/release/cases.json) · [Upstream license](validation/upstream/LICENSE)

| Named rule | First run TP / TN / FP / FN | Post-fix TP / TN / FP / FN | Abstained in each |
|---|---|---|---:|
| Full-data operation before split | 2 / 1 / 0 / 0 | 2 / 1 / 0 / 0 | 0 |
| Fit on held-out data | 2 / 3 / 0 / 2 | 4 / 3 / 0 / 0 | 1 |
| Preprocessing before CV | 1 / 1 / 0 / 0 | 1 / 1 / 0 / 0 | 0 |
| Test-set selection | 1 / 0 / 0 / 0 | 1 / 0 / 0 / 0 | 0 |

First pass precision **1.000**, recall **0.750**, F1 **0.857** over 13 scored cases. A wrapper with keyword-only parameters and a held-out value inside a container both escaped detection. After repairs, precision, recall and F1 were **1.000 on the reused cases**. Conditional runtime dispatch remained unsupported. Final source coverage was eight analyzed, five partial and one unsupported. The first ledger hashes Windows CRLF bytes and the final scorer hashes LF-normalized text. Git shows an unchanged manifest since the freeze. [First run](validation/release/before.json) · [Post-fix regression](validation/release/after.json)

## Findings and disposition

| Priority in this local application | Observation | Resolution or residual |
|---|---|---|
| High, privacy | Notebook schema validation could log uploaded cell content. | Validate the parsed notebook before conversion and return a generic error. A sentinel regression checks application logs. |
| High, source correctness | Two supported data flows missed a fit using held-out data. | Track literal contents and bind arguments against the simple wrapper signature. Preserve scope and source lines in regression tests. |
| Medium, statistics | Large finite inputs could exceed estimator precision, infinite predictions could enter metric verification, and a single observed class needed explicit handling. | Scale large tree inputs using training data, clip held-out predictors to training extrema before float32 conversion (tree leaves are unchanged), reject magnitudes above 1e100 with a rescaling message, skip nonfinite regression comparisons and flag the single class. |
| Medium, privacy and display | Truncated categorical labels could overwrite each other. Profile top categories could reproduce identifiers. | Disambiguate display labels and omit top categories for declared IDs, identifier-like and high-cardinality columns. |
| Medium, integration | An excluded prediction column was accepted, the browser dropped selected empty files, and pytest console entry point collection differed from module invocation. | Validate roles, pass named zero-byte uploads to server validation, and configure the project test path. |
| Low, efficiency and packaging | Plain Python incurred notebook import cost, association sampling shuffled more data than needed, and the container build lacked the license input. | Lazy notebook import, bounded sampling, explicit Docker license copy and frontend context exclusions. |

The statistical review covered train-only predictor fitting, repeated entities, duplicate accounting, time cutoffs, multiclass and regression targets, small samples, ties, missingness, rare classes, unseen support, KS, Wasserstein, PSI, JS and multiple-testing adjustment. Tests include unequal cohorts with entirely new categories (JS = 1 bit), large finite features, single-class data, and colliding display labels. In the controlled classification demo, held-out accuracy was 1.000 with the outcome available and 0.73125 with prediction-time inputs alone. A source-only frozen set contributes no statistical accuracy estimate. Small or dependent samples, legitimate deterministic features, CSV inference and sampled rare events limit interpretation. See [formulas, thresholds and worked examples](ALGORITHMS.md).

The original reported preprocessing case still points to line 7 inside train_model. The later split consumes the transformed matrix. Analysis tracks recognizable assignments, lexical scopes, aliases and a restricted wrapper form. It cannot resolve arbitrary runtime dispatch, general side effects or the actual order in which notebook cells ran. Coverage accompanies each report.

## Performance

Measured before the final held-out tree clipping guard. One seeded, three-column CSV per size, 80/20 partition, separate Windows process for each size, 12 logical CPUs, Python 3.12.16. Times are seconds. Peak memory is the process peak working set across generation and all stages. The in-memory audit starts after parsing. Timed detector calls are separate observations and do not sum to the full time.

| Total rows | CSV load | Train profile | Target | Overlap | Shift | In-memory audit | Source lines / seconds | Peak MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | .00373 | .00718 | .06754 | .01661 | .00797 | .07082 | 100 / .01465 | 166.4 |
| 10,000 | .01544 | .01752 | .09851 | .03671 | .01663 | .21311 | 900 / .15670 | 172.1 |
| 100,000 | .10126 | .05299 | .07337 | .12439 | .08109 | .40167 | 900 / .06502 | 188.2 |

At 100,000 rows overlap took the longest of the individually timed detectors. The variation between equal-length source scans illustrates timing noise. A million-row CSV exceeds the configured per-table ceiling. Width, category cardinality, and concurrent requests can change cost materially. [Harness](validation/performance.py) · [Machine and package details](validation/release/performance.json)

## Acceptance, packaging and security

- Desktop (1280 px) and mobile (390 px) tests exercise source upload, target entry, explorer, history and JSON export. The clean demo scopes its conclusion to completed checks. Tests inspect proxy evidence, compare a controlled accuracy with the API, confirm 32 matching test rows, compare shift evidence with the API, parse downloaded JSON, inspect standalone HTML, delete a report and observe HTTP 404. A dynamic source upload reports unsupported coverage. The keyboard can activate a demo. Console and network monitoring covered the contamination workflow. These tests do not constitute a full accessibility audit. [Browser suite](frontend/tests) · [Actual dashboard screenshot](docs/images/shift-report.png)
- Fresh workspace-local environments exercised locked Python development installation, npm clean install, production compilation, rebuilt wheel installation, installed CLI execution, API and dashboard startup. The isolated wheel import resolved from site-packages. Dashboard and proxied benchmark endpoint returned HTTP 200. Python tests emitted an upstream framework deprecation warning.
- Reviewed input-size checks, bounded parsing, filename handling, report escaping, loopback host/origin rules, retention and SQLite deletion. Local history stores aggregates and source excerpts. Deletion removes the logical report, while downloads, backups and SQLite pages may retain data. Parsing runs in process without a hard per-detector deadline. This limits deployment to trusted local use. [Security model](SECURITY.md)
- Python dependency audit of the Windows 3.12 lock resolution checked 51 packages and reported no known advisories. npm audit reported zero vulnerabilities in the resolved frontend tree. Dependency advisories evolve. A pattern and size check of 118 distinct Git blobs through the fixture freeze found no matching common secret formats and no unintended tracked database, dataset upload, environment or dependency tree. Pattern scanning cannot certify absence of secrets.
- Docker was unavailable. Dockerfiles and loopback Compose configuration were reviewed. The Actions Windows/Linux engine jobs and Ubuntu frontend job were inspected. The local Windows checks exercise their main commands. Hosted results and Linux execution remain unverified.

## Publication and study

1. Review the diff, MIT license, upstream attribution, screenshot and release notes. Have a second reviewer examine the labels and borderline cases.
2. When authorized, push the reviewed branch to the intended GitHub repository and inspect all hosted jobs. Exercise Compose on a Docker-capable host before making a container verification claim.
3. Tag the reviewed passing revision v0.1.0 and create the GitHub release with the scope and limitations above. Package-index publication is a separate decision.

Start with one CLI audit and follow it through the engine into a finding. Study the statistical detectors before attempting to defend a proxy alert, then trace the line-7 source regression. Finish with API persistence, the React report and the release tests. [19-module roadmap](STUDY_ROADMAP.md) · [Interview guide](PROJECT_DEFENSE.md)
