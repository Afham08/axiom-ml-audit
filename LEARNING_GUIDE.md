# Study Axiom through one evaluation

Begin with `axiom-audit demo target --json`. Find the `final_label` feature, write down its equality fraction, then ask when that value would exist in a deployed system. The audit measures equality. Knowing the label is finalized after the prediction makes that equality a deployment problem.

The exercises below pair each concept with a small example, its implementation boundary and a question to investigate. Numerical definitions and thresholds are in ALGORITHMS.md.

## Evaluation design

| Concept | Example and intuition | Where to study it and what to question |
|---|---|---|
| Target leakage | A discharge outcome predicts the same patient's outcome at admission. The test set can also contain this unavailable field, so even a perfectly separated holdout looks excellent. | `axiom_ml_audit/lab.py::experiments` trains with and without the outcome. Ask which features would be available at prediction time. |
| Contamination | One patient visit appears in both partitions. Reusing a near-identical example can reward memorization. Rows from different visits may legitimately share a patient if the task predicts a returning patient's next visit. | `axiom_ml_audit/overlap.py::overlap`. Ask whether the deployment unit is a row, patient or site. |
| Train/test split | Use 400 examples to fit weights, reserve 160 for evaluation. A held-out score estimates performance only for populations resembling those held-out observations. | `axiom_ml_audit/lab.py::fixture` and `target.py::associations`. Ask how random splitting changes the question for time series. |
| Cross-validation | Five folds fit five distinct models. Every held-out fold must be excluded from fitting imputation, scaling and feature selection. | `axiom_ml_audit/static.py::scan` recognizes cross_val_score and related calls on precomputed inputs. Ask what information leaks from a global mean. |
| Pipeline | make_pipeline(StandardScaler(), LogisticRegression()) learns the scaler and model together on each fit. Transforming held-out rows reuses training parameters. | Compare `examples/clean.py` and `examples/preprocessing_before_split.py` at module scope. Ask why evaluation can be invalid even when these examples return similar scores. |
| Metrics | 99 negatives and 1 positive allow 99% accuracy by predicting only negatives. Minority recall is zero. Balanced accuracy averages the recalls equally. | `axiom_ml_audit/engine.py::audit`, `target.py::associations`. Ask which outcome is more costly to miss. |
| Score verification | For a two-row test table, one correct label gives 0.5 accuracy. Reconstructing this number catches cohort or metric reporting mistakes. | `axiom_ml_audit/evaluation.py::verify_score`. Ask whether the supplied predictions were aligned or generated independently of labels. |

## Association and profiling

| Concept | Try this | Implementation, trade-off and interview prompt |
|---|---|---|
| Pearson | For x=[1,2,3] and y=2x+5, standardized changes are identical and r=1. | `target.py::associations` records linear association. Outliers can dominate r. Can a legitimate measurement have r near 1? |
| Spearman | Square positive x before measuring correlation. Rank order is preserved even though the relationship curves. | `target.py::associations` records rank correlation. Ties reduce rank resolution. Would ranks detect a symmetric U-shape? |
| Mutual information | Knowing a feature cuts uncertainty about an outcome if their joint frequency differs from independent frequencies. MI can capture relationships missed by linear correlation. | `target.py::associations` estimates MI on a bounded sample. Ask why small samples or many categories distort the estimate. |
| Single-feature validation | Predict class using a customer's category. A new category must fall back to a training prior rather than using its test label. | `target.py::associations` fits a shallow tree or category map. Ask why a high score still needs domain provenance. |
| Indexed duplicate detection | Insert feature tuples (age,site) in an index; query each test tuple once. Three repeated training copies still produce one match per test row. | `overlap.py::overlap` uses Pandas MultiIndex membership. Ask which mistakes string concatenation would introduce. |
| Outliers and identifiers | A unique patient ID can become a memorization key. A large lab measurement can fall above Q3+1.5 IQR. Neither fact alone proves an error. | `profile.py::profile` reports both. Ask how small samples and heavy tails change interpretation. |

## Comparing populations

| Concept | Example and purpose | Implementation and question |
|---|---|---|
| KS test | If 70% of train and 30% of test lie below the same threshold, that point contributes a 0.4 CDF gap. KS takes the largest gap. | `shift.py::compare`. What happens to the p-value when thousands of dependent records repeat one person? |
| Wasserstein distance | Moving every observation by two units costs two units on average. The distance retains the variable's physical scale. | `shift.py::compare`. How should a two-unit difference be interpreted for age versus income? |
| Population Stability Index | Make bins using training quantiles, then compare the shares in those same bins at test time. Smoothing avoids the logarithm of zero. | `shift.py::compare`. Why would building separate test bins hide a shift? |
| Jensen–Shannon divergence | Two categorical distributions concentrated on different categories have divergence 1 bit. The union of support preserves new categories. | `shift.py::compare`. Why report unseen fraction alongside divergence for an ID field? |
| Hypothesis testing | Under an equal-distributions null, a p-value describes how extreme the statistic would be given the test assumptions. | `shift.py::compare`. Why withhold chi-square inference when expected counts are small? |
| Effect size | A small CDF difference can have a tiny p-value in a very large dataset. Axiom also checks how large the difference is. | `shift.py::compare`. Which domain-specific effect would justify retraining? |
| Multiple comparisons | Testing many columns increases false discoveries. Sort the p-values and adjust them using both the number tested and rank. | `shift.py::compare` implements BH. What is the difference between a false discovery rate and the probability any one flagged column is wrong? |

## From source text to a user-visible report

| Concept | Miniature example | Implementation and question |
|---|---|---|
| Python AST | Parsing model.fit(x,y) yields a Call with an Attribute named fit and two Name arguments. Parsing alone cannot establish runtime types. | `static.py::scan`. Why is executing a notebook unnecessary for this rule? |
| Static analysis | Recognize fit_transform(X_test) directly in a code cell and report its original line. A wrapper may hide the same call. | `static.py::scan`. Which result would require actual runtime provenance? |
| Data flow | a,b=train_test_split(X) assigns b a test role. Passing b to model.fit triggers a concern even when its name is uninformative. | `source_flow.py::Flow.block` tracks lexical bindings, roles and origins. What happens across an unmodeled function boundary? |
| REST and FastAPI | POST multipart data to create an audit, GET the returned ID to inspect it, DELETE it to remove its stored report. | `api.py::create`, `detail`, `delete`. Why does the browser need to handle HTTP 422 and 429 differently? |
| Persistence | A running record exists while the request is computing. The completed report and summary must be committed in one transaction. | `api.py::execute` and `lifespan`. What state survives a crash between these transactions? |
| Frontend/backend communication | The new-audit form sends File objects and serialized options. React then loads the returned ID and renders escaped evidence. | `frontend/src/NewAudit.tsx::NewAudit`, `types.ts::api`, `Results.tsx::Results`. Why download the stored report rather than recalculating it on every click? |
| Testing | A clean pipeline and an unrelated transform are negative controls. A held-out fit is a positive control. Browser tests catch integration failures unit tests cannot. | `tests/test_static.py::test_negative`, `frontend/tests/workflows.spec.ts`. Which false positive could a test with only flawed fixtures miss? |
| Docker | Two processes communicate over a private Compose network. The browser uses a loopback port; a volume persists SQLite past a container restart. | `compose.yaml`, both Dockerfiles and `api.py::connect`. Why would writing history only inside a disposable image lose results? |
| Continuous integration | A fresh checkout installs pinned dependencies, checks Python, compiles TypeScript and exercises the UI. | `.github/workflows/check.yml`, jobs engine and console. What can green CI establish about behavior on a novel dataset? Deployment is manual. |

## A practice investigation

Export the duplicates fixture using the README command. Before running the audit, predict both the number of contaminated test rows and their percentage. The generator places 32 training rows into 160 test positions, so the expected result is 20%. Next, drop the target column from the test file and rerun. Explain which checks can still establish overlap and which kinds of conflict now lack evidence. Finish by comparing the historical V1 prior-outcome false positive and wrapper false negative in BENCHMARKS.md. Propose one extra piece of metadata that would help decide each case.

## Trace the independently reported function

Open `examples/independent_preprocessing.py` beside `axiom_ml_audit/source_flow.py`. In V1, the visitor returned immediately on FunctionDef, so it never saw the estimator or its inputs. The no-match fallback still recorded a pass. The exact example was added as a red regression before changing the implementation.

1. Follow `Flow.block` as it enters train_model. X and y are local parameters. A neighboring function can use the same names independently.
2. Follow `Flow.value` through the StandardScaler constructor and scaler.fit_transform(X). The assignment replaces local X with a value carrying the line-7 transformation origin. The next train_test_split reads that binding before assigning its four outputs.
3. Inspect `Flow.emit`. The finding points to the line that learned from the data. The downstream split explains why fitting there matters. The final training fit and held-out score use their respective roles.
4. In the wrapper fixture, trace the parameter passed to estimator.fit back to the caller. `Flow.wrapper` handles this simple direct call. Replacing it with runtime dispatch loses that evidence; look for an unsupported or partial coverage record.
5. Compare precision, recall and abstentions in BENCHMARKS.md. A legitimate feature can predict an outcome strongly. A script that cannot be analyzed must be counted separately before interpreting those rates.
