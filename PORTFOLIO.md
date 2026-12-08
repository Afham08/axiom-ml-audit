# Axiom — Automated Machine Learning Reliability and Pipeline Auditing System

## Project description

Axiom is a local ML evaluation auditor. It reads train/test tables and Python or notebook source, then shows where overlap, a suspicious feature or a preprocessing step could compromise a reported score.

## Two resume bullets

- Defined the requirements for an AI-assisted ML reliability auditor that links findings to affected test rows, statistical measurements and original Python source lines.
- Supplied a function-level preprocessing example that exposed a missed detection. The release regression suite verifies the corrected line-7 finding through both the CLI workflow and browser interface.

## Portfolio entry

An evaluation can look convincing even when a scaler learned from the test cohort or an input contains information available only after prediction. Axiom accepts tables, source, or both. Its report exposes the evidence behind each finding, identifies skipped checks and can be exported for review. The AST analyzer carries values through recognized scopes without executing uploaded code. The statistical engine measures target association, partition overlap and distribution shift. SQLite retains completed API reports locally.

The project used an AI coding agent for implementation and automated verification. My contribution included project direction and supplying the example that exposed the original function-level failure. I can demonstrate the design by uploading that example and tracing the result from the split to the earlier transform.

**Stack.** Python, Pandas, NumPy, SciPy, scikit-learn, PyArrow, Python AST, nbformat, Pydantic, FastAPI, SQLite, TypeScript, React, Vite, pytest and Playwright.

**Verified results.** The Windows rebrand passed 97 Python and 9 browser tests, including a regression for previously saved reports. The original synthetic benchmark scored 12 TP and 70 TN. The expanded benchmark had 10 TP, 9 TN, one false alarm and four abstentions. Across a separate frozen source challenge, the detector initially found six of eight expected alerts, produced no false alarms on five negative cases and abstained once. After fixing both misses it found eight of eight on those same cases. These are agent-labeled examples. A single narrow, generated 100,000-row audit took 0.402 seconds after loading on the recorded machine. [Release evidence](RELEASE_AUDIT.md)

## 30-second explanation

“I wanted a way to investigate a model score before trusting it. I specified Axiom and worked with an AI coding agent on the implementation. It checks tables for overlap and potential target proxies, and reads Python syntax to identify operations fitted before a split. An example I supplied exposed a missed fit inside a function. I can show the exact line and explain how the regression test catches it.”

## Two-minute technical explanation

“Suppose a model scores well on a held-out dataset. I would first ask whether those rows were independent and whether every feature existed when the prediction was made. Axiom lets me investigate both. With train and test tables it counts affected test rows and measures feature associations. Its shift checks include KS for numerical distributions and Jensen–Shannon divergence for categories. If I see a strong relationship with the target, I still need the feature's provenance to decide whether it leaks.

“With source alone, the tool parses syntax and tracks recognized values and calls. My original example fitted a scaler inside a function, then split the transformed matrix. The first implementation missed that scope. The current report ties the split back to line 7. A dynamic call that cannot be resolved can instead yield an unsupported result.

“For validation, the coding agent froze a small source challenge before scoring. Two fit operations escaped detection, one involving a keyword-only wrapper argument. The failures are preserved alongside the post-fix scores. This distinction matters because fixing the same examples shows a regression is covered. A stronger accuracy study would need new workflows and independent labels. I would demonstrate a clean case, a failure and an abstention, then explain what evidence would change my interpretation.”
