# Detector reference

## Profiling and normalization

`axiom_ml_audit/ingest.py::read_table` checks a CSV once with Python's strict CSV reader and reads it again with Pandas type inference. UTF-8 BOMs are accepted. The Pandas defaults interpret common missing-value tokens, including NA. Specify ID tokens carefully: CSV inference can remove leading zeros. Parquet preserves explicit column types. Mixed numerical/text columns generally enter categorical analysis. Nonfinite values become missing for feature analysis.

`profile.profile` calculates nonmissing uniqueness, top-category frequency and exact duplicate rows beyond the first. A constant has at most one nonmissing value. Near-constant means at least 98% of observed values occupy one category. High cardinality means at least 20 distinct values and distinct/rows > 0.8. ID suspicion requires full uniqueness plus nonnumeric type or an id name token. IQR outliers lie outside [Q1 − 1.5 IQR, Q3 + 1.5 IQR]. On [1,2,2,3,20], Q1=2, Q3=3 and 20 exceeds 4.5. Outliers can be legitimate.

Only the top 12 category/class labels and the first 16 numerical correlation columns are retained for display. Labels may be truncated to 100 characters. Colliding display labels receive a numbered suffix. Profiles omit top categories for declared identifiers, identifier-like columns and high-cardinality columns. Full-data class prevalence and shift calculations use original values.

## Train–test membership

`overlap.overlap` builds indexed tuples in the training column order. For test tuple t, record I(t ∈ train); sum and divide by the number of test rows. Training repetitions do not multiply the numerator. Test repetitions contribute once per affected test record. If training has three identical rows and both test rows match, the answer is two affected test rows, 100%.

Test labels can be absent. Feature overlap uses the retained explanatory columns; exact labeled overlap adds the outcome. With no target declaration, feature-tuple membership compares complete retained records. Conflicting labels require a known training label unequal to the observed test label. When a tuple has multiple training labels, a conflict can coexist with a full match. Missing entity IDs are excluded from shared-ID and group counts. The time check counts test timestamps ≤ maximum training timestamp, including ties, after UTC parsing. Incomplete dates skip that check.

Tuple factorization and indexed membership typically take O((n+m)d) time and space for n training rows, m test rows and d retained columns. Constant factors grow for wide object columns. This finds exact matches. Fuzzy matches, transformed identifiers and semantic duplicates need other methods.

## Target association

`target.associations` selects up to 2,048 complete pairs per feature with seed 17. Below 12 pairs or with a constant series, it records a skip. Equality fraction is the share with equal values; numerical pairs are compared numerically. Pearson r = cov(X,Y)/(sX sY). Spearman applies Pearson to ranks and can detect a monotone curved relationship. Magnitude ≥ 0.98 is suspicious by default. A repeated categorical mapping is flagged if the number of levels is ≤ n/4 and each level maps to just one observed target. Determinism in a finite sample can occur by chance.

MI estimates the expected log ratio p(x,y)/(p(x)p(y)), in nats. The scikit-learn estimator changes with discrete/continuous inputs; MI has no universal flag threshold here. Sparse classes, group/time roles and highly unique categorical input can limit the available estimates. A name hint is descriptive evidence. A name alone cannot raise an association alert. Per-column prediction-time declarations are recorded alongside statistics.

For regular independent-row settings a seeded 70/30 holdout uses stratification for classification. The single-feature depth-four tree fits only on the training portion. A categorical predictor uses training-only majority labels or means, with a training-wide fallback for unseen values. Balanced accuracy averages per-class recall. Regression uses R² = 1 − SSE/SST. A high held-out score qualifies as a signal when there are at least 20 validation rows. Declared groups/time suppress the random holdout. Sample selection scans for complete pairs, then takes a bounded sample. Numerical magnitudes above 1e100 require rescaling before audit. With bounded sample s, correlation sorting and tree fitting are roughly O(s log s) per numerical feature. Neighbor-based MI cost depends on ties and estimator behavior.

## Distribution shift

`shift.compare` compares each shared column, including a labeled target. Classification targets use category counts even when represented as integers. At least five nonmissing values per partition are needed for distribution statistics. Missing-rate deltas are calculated separately at every sample size.

| Statistic | Definition and interpretation |
|---|---|
| Two-sample KS | D = sup over x of abs(Ftrain(x) − Ftest(x)). Moving a distribution entirely above the training range yields D=1. Uses SciPy's asymptotic p-value. Tied/discrete data and related records weaken that calibration. |
| Wasserstein-1 | Integral of absolute CDF separation for univariate distributions. Translating every value by 3 gives a distance of 3 in the original units. |
| PSI | Sum over bins of (p−q) log(p/q). Bin edges are unique internal training deciles with infinite outer edges. Add 0.5 to every count and renormalize each side. Ties collapse edges; constant or highly discrete inputs make PSI less informative. |
| JS divergence | M=(P+Q)/2. JS=(KL(P‖M)+KL(Q‖M))/2 in bits on the union of categories. Identical distributions give 0 and disjoint support gives 1. The implementation squares SciPy's JS distance. |
| Chi-square | Sum (observed−expected)²/expected on the 2-by-k table. Compute a p-value only when there are multiple categories and each expected count is at least 5. Independent observations remain an assumption. |

Benjamini–Hochberg sorts the m valid p-values. Walking backward through ranks i, set qᵢ=min(qᵢ₊₁, m·pᵢ/i, 1). For [0.01,0.04,0.9] the adjusted values are [0.03,0.06,0.9]. Numeric KS or categorical JS must reach the practical effect threshold (default 0.2). When a valid p-value exists the adjusted value must also be ≤ 0.05. Sparse categorical effects are descriptive. A missing-rate difference ≥ 0.2 independently raises suspicion. Equal cutoffs on KS and JS are configurable screening heuristics with different interpretations. Sorting numerical observations costs roughly O((n+m) log(n+m)) per column. BH costs O(d log d).

## Evaluation checks

`engine.audit` flags a minimum observed class share below 5%, accuracy under that imbalance, fewer than 30 test rows, and random splitting with declared groups or time. Minimum prevalence alone cannot indicate practical costs. `evaluation.verify_score` recomputes plain accuracy, MAE or RMSE over supplied, aligned, complete test outcomes and predictions. Absolute error above 0.005 is a discrepancy. For actual [1,0] and predicted [1,1], accuracy is 0.5. A reported 1.0 conflicts with the supplied rows. Weighted, multicohort and custom metrics require separate validation.

## Source patterns

`axiom_ml_audit/static.py::scan` decodes a script or code cells, tokenizes logical statements, parses ASTs and checks cumulative node count and depth. It passes each module body to `axiom_ml_audit/source_flow.py::Flow.block` in source order. Notebook cells share the module environment. Syntax-invalid notebook cells record errors.

A name maps to an immutable Value describing a recognized symbol, train/test role, transformation Origin, transformer identity or direct Wrapper. `Flow.value` processes a call's receiver and arguments before applying its rule. Tuple unpacking from train_test_split assigns alternating training and test roles. Simple assignment replaces the previous binding; copying a variable preserves its value and originating site. Fitted objects have identities so transformer aliases can share fit information. When a split consumes transformed input, evidence points back to the transformation. Cross-validation on raw data with an unfitted pipeline has no precomputed input origin.

`Flow.block` creates isolated environments for functions, methods and nested definitions. It predeclares local assignments and masks formal parameters before inspecting a function. It restores the parent's fitted-object state afterward. Function bodies are inspected as potential training workflows, even when the source has no invocation. Name conventions can supply a heuristic role for otherwise unbound X_test/y_test. The interpreter recognizes a subset of Python and scikit-learn call shapes.

`Flow.wrapper` summarizes a single direct fit whose inputs are formal parameters. At a plain call site it binds positional and named inputs and checks their roles. A finding can show the fit site and the call site. Decorators, dynamic calls, arbitrary return values, attribute writes, recursion and general branch joins require additional modeling. Unresolved control flow ends analysis of that block. Loops can be inspected locally for obvious scoring misuse. Unsupported regions contribute to coverage.

Parsing and ordinary straight-line traversal are approximately linear in source size. Nested scope copies and local-binding scans can revisit enclosing data, so work is budgeted separately. Maxima are 512 KiB of source, 500 tokens per logical statement, 30,000 aggregate AST nodes, depth 80, 150,000 charged analysis operations and 400 distinct emitted source findings. These operational ceilings are separate from statistical confidence.
