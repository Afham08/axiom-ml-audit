# Project-specific interview questions

**Why can random holdout still return perfect accuracy on flawed data?** Both partitions can contain a post-outcome feature. The model learns the target proxy in training and receives it again at evaluation. In lab.experiments, removing the copied outcome lowered accuracy from 1.000 to 0.731 on exactly the same records.

**How do you count duplicate contamination without exaggerating it?** Query membership for each test tuple against a training index. Count affected test rows once each. A many-to-many join could turn three training copies and two test copies into six pairs. overlap.overlap reports two affected rows in that situation.

**How can one row count as both an exact match and a conflict?** Its feature tuple can occur with two distinct known training labels. If one matches the test label, the complete row matches. The other still contradicts the test label. The conflicting-label check explicitly considers ambiguous training groups.

**Why return correlation and single-feature performance?** Pearson can miss curved relationships; Spearman can miss non-monotonic ones. A bounded-depth predictor captures some other simple patterns. All three can identify legitimate signals. Look at feature timing, join provenance and deployment availability before deciding to remove a feature.

**How do you avoid leaking labels in a categorical predictor?** The held-out category mapping is learned on training indices only. Unseen categories receive a training-wide fallback. Labels from the held-out portion are used only to score predictions. A grouped or temporal evaluation needs a different split; the present probe skips those cases.

**What does the p-value correction actually control?** shift.compare applies BH across valid per-column p-values in one train/test comparison. Under its assumptions, BH controls expected false discovery proportion among rejections. It provides no guarantee about any one feature. Effect thresholds address practical importance separately.

**Why can a new category yield a shift warning without a p-value?** Rare counts invalidate the chi-square approximation. JS divergence still measures descriptive separation on the combined support. A large effect merits inspection, with sample sizes shown in evidence.

**What does the benchmark's false positive teach you?** A column named prior_outcome can be legitimate historical context. The name heuristic cannot infer which event the label describes. The warning stays low confidence and calls for checking availability time.

**What does the false negative teach you?** static.scan follows simple assignments within module-level execution. A helper that receives test records and calls fit inside its function body falls outside its model. Interprocedural summaries would improve coverage while adding aliasing and control-flow complexity.

**Why use one SQLite row per audit?** A report is immutable after completion and retrieved as a unit. A JSON payload plus separate summary keeps retrieval simple and allows atomic lifecycle transitions. Searching all evidence across millions of reports would motivate a different schema.

**What prevents uploaded notebooks from training models?** The ingestion path parses notebook JSON, reads code-cell text and passes it to ast.parse. Trusted lab functions live in package code and accept a fixed scenario name. Uploaded scripts never become importable modules or subprocess commands.

**How would you validate a detector change?** Add positive and negative cases mirroring realistic data flow, run Pytest, inspect per-case benchmark differences, and compare the report in the browser. Hold out independent projects before estimating external accuracy. Timing should be measured separately on multiple input sizes when making scaling claims.

