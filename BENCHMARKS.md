# Reproducing the evidence

Run `axiom-audit benchmark --output benchmark-local.json`. The committed snapshot in `axiom_ml_audit/benchmark.json` contains each label, observation, metric and the measured environment. Compare labels and scores across runs. Wall time varies with hardware, scheduler activity and library initialization.

## V1 historical detector benchmark

The base suite crosses ten scenarios with eight detector IDs. Each unit asks whether a given detector raised an issue anywhere in the report. A non-applicable detector produces no alert and can therefore count as a negative. Two separately labeled cases exercise a genuinely ambiguous name and an unsupported call boundary. This is an end-to-end alert benchmark. It does not measure localization accuracy or every rule in the catalog.

| Expected / observed | Alert | No alert |
|---|---:|---:|
| Issue | 11 | 1 |
| No issue | 1 | 69 |

Precision = 11/12, recall = 11/12 and F1 = 0.9167. The all-negative baseline gets 70/82 pairs correct while detecting zero of the twelve positives. Simple overall accuracy conceals that failure.

**False positive.** A feature named `prior_outcome` contains independent historical information in the labeled fixture. In V1 its name alone raised low-confidence suspicion. **False negative.** Test rows passed to a wrapper function reach the estimator fit inside that function. The V1 scanner skipped function bodies.

**Label history.** Benchmark development exposed an assignment-tracking bug in the preprocessing and selection fixtures. It also exposed two incomplete expected-label sets. The imbalance scenario modifies training label prevalence; the temporal scenario gives the splits different calendar coverage. Both have genuine distribution changes. Their final labels include shift. The fixtures informed detector development and carry no claim of independent validation.

The snapshot took about 0.72 seconds on Windows 11, Python 3.12.16, NumPy 2.5.5, Pandas 3.1.2, SciPy 1.18.1 and scikit-learn 1.9.1. Timing covers fixtures, engine calls and model experiments after imports.

## Model experiments

`lab.experiments` fits real estimators. Classification uses a noisy linear signal, 400 training and 160 held-out rows with seed 73. Both logistic models use the same observations. The flawed input includes the exact test outcome as a feature.

| Inputs | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Includes outcome | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| Prediction-time features | 0.7313 | 0.7561 | 0.7294 | 0.7425 | 0.8030 |

The regression experiment draws a feature and Gaussian noise with seed 19, computes y = 2x + noise, trains on 350 observations and evaluates on 150. Linear regression with the outcome included yields MAE 2.77e−16 and RMSE 3.75e−16. Using x alone yields MAE 0.7590 and RMSE 0.9715. The tiny errors in the flawed case are floating-point residuals.

The corrected figures estimate performance on these generated populations under the stated random split. They do not predict the size or direction of a correction on a real project. Most lab scenarios demonstrate a detector rather than train a pair of predictive models.

## V2 on the same labels

The original fixture definitions and historical snapshot are preserved. The V2 snapshot took 0.687 seconds. Against the same 82 pairs it returned 12 TP, 70 TN, 0 FP and 0 FN. Precision, recall and F1 were 1.000. The prior-outcome naming hint is now informational and the direct wrapper fit resolves to a held-out caller argument. This is a development benchmark.

## Expanded validation

Run `python -m validation.run --output .local/expanded.json` from the checkout. The saved measurement took 0.329 seconds, with 10 TP, 9 TN, 1 FP and 0 FN among 20 scored cases. Precision was 0.909, recall 1.000 and F1 0.952. Four cases were unsupported: dynamic invocation, conditional provenance, the complete external tutorial and missing timestamps. Abstentions are excluded from these metrics. The single false positive is a legitimate prediction-time measurement that defines the class by a threshold. Its strong single-feature score raises statistical suspicion. There were no false negatives among scored cases. Undefined rates have an empty denominator.

| Detector | TP | FP | TN | FN | Unsupported | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| static.before_split | 2 | 0 | 3 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| static.test_fit | 2 | 0 | 2 | 0 | 3 | 1.000 | 1.000 | 1.000 |
| static.cv | 1 | 0 | 1 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| static.test_transform | 1 | 0 | 0 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| target.association | 1 | 1 | 1 | 0 | 0 | 0.500 | 1.000 | 0.667 |
| overlap.group | 1 | 0 | 0 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| overlap.identifier | 0 | 0 | 1 | 0 | 0 | n/a | n/a | n/a |
| overlap.exact | 1 | 0 | 0 | 0 | 0 | 1.000 | 1.000 | 1.000 |
| overlap.time | 1 | 0 | 1 | 0 | 1 | 1.000 | 1.000 | 1.000 |

The upstream digits workflow and a split/fit/predict excerpt come from one BSD-licensed scikit-learn tutorial. Its fit uses training rows. Its full script encounters plotting control flow before that fit, while the excerpt can be inspected directly. They are two views of one source. The other cases are agent-authored and the labels are agent-assigned. The independently reported train_model failure is a regression test. These sets are too small to estimate real-world accuracy. See validation/upstream/README.md for attribution and axiom_ml_audit/benchmark-expanded.json for individual rationales.

## Release challenge and timing

The separate 14-case source challenge has a frozen manifest with source attribution, prediction-time assumptions and label rationale. Run `python -m validation.release_score --output release-local.json` from the checkout. Run `python -m validation.performance --output performance-local.json` for the generated table and source measurements. The release audit distinguishes the first score from reuse after fixes. [Manifest](validation/release/cases.json) · [Per-detector results and performance](RELEASE_AUDIT.md)
