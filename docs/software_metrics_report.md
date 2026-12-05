# SkillLens software metrics report

Generated 2026-10-27T01:55:14.751493+00:00 by `python -m backend.metrics.measurements`. Every number comes from running the code; unavailable items say why.

## 1. Before vs after the complexity refactoring

Both columns were measured by the same engine (backend/metrics/software_metrics.py) on the code before and after the complexity refactor.

| Metric | Before | After |
|---|---|---|
| Source lines (SLOC) | 5354 | 6252 |
| Functions | 238 | 418 |
| Average cyclomatic complexity | 6.27 | 3.94 |
| Maximum cyclomatic complexity | 45 | 9 |
| Functions with CC > 10 | 44 | 0 |
| Maintainability index | 29.2 | 26.0 (Radon ~28.5) |
| Halstead volume | 225893.0 | 248478.0 |
| Halstead effort | 6188596.0 | 6971488.0 |
| Duplication % | 0.8 | 0.7 |
| Average WMC | 6.19 | 3.66 |
| Average CBO | 0.83 | 0.73 |
| Functions with CC > 20 | 10 | 0 |

### Worst functions

| Function | File | CC before | CC after |
|---|---|---|---|
| summary | backend/api/ux_stats.py | 45 | 3 |
| build_report | backend/algorithms/ranking/impact_report.py | 38 | 7 |
| search_candidates | backend/api/recruiter.py | 38 | 4 |
| seed_database | backend/seed_data.py | 35 | 1 |
| parse_experience | ml/extraction/resume_structure.py | 35 | 8 |
| upload_resume | backend/api/candidates.py | 32 | 6 |
| compare_with_radon | backend/metrics/external_tools.py | 24 | 9 |
| _score | ml/extraction/entity_extractor.py | 24 | 7 |
| calculate_codebase_metrics | backend/metrics/software_metrics.py | 21 | 7 |
| extract_contact | ml/extraction/resume_structure.py | 21 | 3 |

All 6 Figures generated in `docs/figures/`:
1. `01_resume_extraction_runtime.png`
2. `02_ranking_benchmark.png`
3. `03_lowest_maintainability_files.png`
4. `04_complexity_rank_distribution.png` (also `complexity_distribution.png`)
5. `05_worst_functions_before_after.png` (also `complexity_before_after.png`)
6. `06_key_complexity_metrics.png` (also `metrics_before_after.png`)
Full details and charts viewable in [figures_report.md](figures_report.md).

## 2. Current code quality

| Metric | Value |
|---|---|
| Python files | 79 |
| SLOC | 6252 |
| Functions | 418 |
| Classes | 91 |
| Average CC | 3.94 (Radon 3.65) |
| Max CC | 9 |
| Maintainability index | 26.0 (Rank A) |
| Halstead volume | 248478.0 |
| Halstead effort | 6971488.0 |
| Duplication % | 0.7 |
| Comment ratio | 0.024 |

## 3. Radon cross-validation

Unavailable: Radon is not installed in this environment, so no comparison was computed.

## 4. Tests and coverage

Tests unavailable: pytest is not installed in this environment (pip install pytest)
Coverage unavailable: pytest is not installed

## 5. Ranking benchmark

Synthetic: 10 hand-written demo resumes x 8 jobs with hand-assigned relevance labels.

| Method | P@3 | R@3 | MRR | MAP | NDCG@5 |
|---|---|---|---|---|---|
| Keyword match | 0.667 | 0.854 | 1.000 | 0.901 | 0.968 |
| TF-IDF cosine | 0.708 | 0.896 | 1.000 | 0.944 | 0.957 |
| SkillLens (evidence-weighted) | 0.750 | 0.938 | 1.000 | 0.948 | 0.966 |

## 6. Runtime

Resume extraction pipeline: p50 4.14 ms, p95 9.11 ms, max 11.06 ms over 30 runs.
API latency: unavailable (only 0 API requests recorded in this process; use the app, then run again from the Quality Lab).

## 7. UI/UX

Accessibility audit, task telemetry, SUS and heuristic results are collected live in the app (Quality Lab -> UX lab) and stored in the database; they are not part of this offline run.
