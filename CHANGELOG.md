# Changelog

## Axiom migration · 2026-12-08 · unpublished

- Renamed DataLeak to Axiom. The distribution and intended repository name are `axiom-ml-audit`. Installations expose `axiom-audit` and the `axiom_ml_audit` Python package.
- Added the AXIOM wordmark, triangular symbol and favicon. New JSON reports identify the product, and standalone HTML exports carry the Axiom title.
- Preserved the SQLite location, saved report payloads and audit identifiers. Custom history paths can still use the legacy environment variable. The package version remains 0.1.0.

## 0.1.0 — prepared for initial local-first release

- Dataset profiling, train–test contamination, target association, distribution shift and evaluation checks.
- Scoped static auditing for Python and Jupyter, evidence with original source locations and explicit coverage.
- Seeded demo lab, versioned validation evidence, CLI, SQLite-backed FastAPI service and React console.
- JSON and self-contained HTML reports, Windows instructions, optional Compose configuration and student learning materials.
- Release audit corrected missed nested literal and keyword-only wrapper fits, extreme-value handling, ambiguous prediction roles, one-class reporting, display-label collisions and CI-style test collection.
- Release evidence and outstanding verification are recorded in RELEASE_AUDIT.md. Package publication and remote CI have not been performed.
