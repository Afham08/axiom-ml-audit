# Engineering decisions

| Decision | Reason and trade-off |
|---|---|
| Single importable package with optional service entry points | The CLI and API call the same function. A service mesh would add deployment and evidence consistency costs. |
| Python 3.12 and uv.lock | A project-local 3.12 interpreter allowed verification independently of the machine's installed 3.14. uv resolves a cross-platform lock and editable package. npm ci uses package-lock.json. |
| Pandas indexed tuples for membership | Full tuples preserve column boundaries and missing values. Counting test rows avoids duplicate Cartesian products. Memory grows with table width and row count. |
| Held-out shallow tree or train-only category mapping | Catches univariate nonlinear relationships. Capping the sample controls work; correlated rows can still exaggerate performance. Group/time roles suppress this probe. |
| Effect sizes plus adjusted significance | A small p-value can accompany a negligible difference. Sparse categories keep descriptive JS evidence without a chi-square inference. |
| Syntactic rules with assignment provenance | Source locations and recognizable calls make warnings explainable. Following arbitrary Python would require much deeper analysis. |
| Single-writer SQLite transactions, standard library driver | One table and short parameterized statements fit the persistence model. SQLAlchemy would add an abstraction with little benefit here. |
| React, TypeScript, Tailwind, Lucide and Recharts | Interactive bar charts, accessible native disclosure elements, local assets and compact dependencies. A light theme is provided. |
| Versioned benchmark snapshot | The benchmark page opens immediately and shows the measured environment. A deliberate CLI rerun refreshes the snapshot. |
| Confidence and coverage per check | A score would require a defensible calibration population. Severity reflects potential impact, while status and evidence identify what was measured. |

