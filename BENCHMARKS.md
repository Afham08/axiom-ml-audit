# Reproducing the evidence

Run `dataleak benchmark --output benchmark-local.json`. The committed snapshot in `dataleak/benchmark.json` contains each label, observation, metric and the measured environment. Compare labels and scores across runs. Wall time varies with hardware, scheduler activity and library initialization.

## Detector benchmark

The base suite crosses ten scenarios with eight detector IDs. Each unit asks whether a given detector raised an issue anywhere in the report. A non-applicable detector produces no alert and can therefore count as a negative. Two separately labeled cases exercise a genuinely ambiguous name and an unsupported call boundary. This is an end-to-end alert benchmark. It does not measure localization accuracy or every rule in the catalog.

| Expected / observed | Alert | No alert |
|---|---:|---:|
| Issue | 11 | 1 |
| No issue | 1 | 69 |

Precision = 11/12, recall = 11/12 and F1 = 0.9167. The all-negative baseline gets 70/82 pairs correct while detecting zero of the twelve positives. Simple overall accuracy conceals that failure.

**False positive.** A feature named `prior_outcome` contains independent historical information in the labeled fixture. Its name alone raises low-confidence suspicion. **False negative.** Test rows passed to a wrapper function reach the estimator fit inside that function. The scanner does not follow interprocedural calls.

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

