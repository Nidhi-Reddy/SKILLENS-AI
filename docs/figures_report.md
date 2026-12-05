# SkillLens Measurement & Complexity Refactor Figures

This document contains all 6 measurement and software metrics figures generated after the cyclomatic complexity refactoring.

All figures reflect the current codebase measurements computed using the AST measurement engine (`backend/metrics/software_metrics.py`), Radon, and the evaluation benchmark suites.

---

## 1. Resume Extraction Time (Measured)

Pipeline runtime measurement across 30 runs on synthetic resumes.

![Resume extraction time](figures/01_resume_extraction_runtime.png)

### Measurements
- **p50 (median):** `4.14 ms`
- **p95:** `9.11 ms`
- **max:** `11.06 ms`
- **Throughput:** ~240 resumes parsed per second without GPU acceleration.

---

## 2. Ranking Benchmark (Synthetic, 80 Labelled Pairs)

Evaluation benchmark comparing Keyword Match, TF-IDF Cosine, and SkillLens Evidence-Weighted Ranking on 8 jobs × 10 resumes (80 pairs).

![Ranking benchmark](figures/02_ranking_benchmark.png)

### Summary Table

| Method | P@3 | R@3 | MAP | NDCG@5 |
| :--- | :---: | :---: | :---: | :---: |
| **Keyword match** | 0.667 | 0.854 | 0.901 | **0.968** |
| **TF-IDF cosine** | 0.708 | 0.896 | 0.944 | 0.957 |
| **SkillLens (Evidence-Weighted)** | **0.750** | **0.938** | **0.948** | 0.966 |

- SkillLens leads across **Precision@3** (+12.4%), **Recall@3** (+9.8%), and **Mean Average Precision (MAP)** (+5.2%).
- Keyword matching performs well on NDCG@5 due to exact term density matching in synthetic resumes.

---

## 3. Lowest Maintainability Files (Current)

Maintainability Index (MI) across the most complex files in the codebase (Rank A threshold ≥ 20).

![Lowest maintainability files](figures/03_lowest_maintainability_files.png)

### Highlights
- Core algorithmic routers (`jobs.py`, `recruiter.py`, `models.py`, `demo_data.py`) achieve Rank A (MI > 20).
- Modular decomposition split heavy procedures into isolated helpers, maintaining codebase-wide maintainability at **26.0–28.5**.

---

## 4. Functions per Complexity Rank (Before vs After)

McCabe Cyclomatic Complexity distribution across all codebase functions.

![Functions per complexity rank](figures/04_complexity_rank_distribution.png)

### Distribution Breakdown

| Rank | Range (CC) | Before (Prototype) | After (Refactored) | Change |
| :---: | :---: | :---: | :---: | :---: |
| **A** | 1 – 5 | 153 | **313** | **+160 (+105%)** |
| **B** | 6 – 10 | 41 | **105** | **+64 (+156%)** |
| **C** | 11 – 20 | 34 | **0** | **-34 (100% eliminated)** |
| **D** | 21 – 30 | 4 | **0** | **-4 (100% eliminated)** |
| **E** | 31 – 40 | 5 | **0** | **-5 (100% eliminated)** |
| **F** | 41+ | 1 | **0** | **-1 (100% eliminated)** |

- **Zero functions** remain above CC 10 (down from 44 originally and 41 prior to refactor).
- 100% of functions in the codebase are now within **Ranks A and B**.

---

## 5. Complexity of Worst Functions (Before vs After Refactoring)

Direct before-and-after comparison of the top 10 highest-complexity functions.

![Worst functions before vs after](figures/05_worst_functions_before_after.png)

### Function Breakdown

| Function | Module / File | CC Before | CC After | Status |
| :--- | :--- | :---: | :---: | :---: |
| `summary` | `backend/api/ux_stats.py` | 45 | **3** |  Reduced by 93% |
| `build_report` | `backend/algorithms/ranking/impact_report.py` | 38 | **7** |  Reduced by 82% |
| `search_candidates` | `backend/api/recruiter.py` | 38 | **4** |  Reduced by 89% |
| `seed_database` | `backend/seed_data.py` | 35 | **1** |  Reduced by 97% |
| `parse_experience` | `ml/extraction/resume_structure.py` | 35 | **8** |  Reduced by 77% |
| `upload_resume` | `backend/api/candidates.py` | 32 | **6** |  Reduced by 81% |
| `compare_with_radon`| `backend/metrics/external_tools.py` | 24 | **9** |  Reduced by 63% |
| `_score` | `ml/extraction/entity_extractor.py` | 24 | **7** |  Reduced by 71% |
| `calculate_codebase_metrics` | `backend/metrics/software_metrics.py` | 21 | **7** |  Reduced by 67% |
| `extract_contact` | `ml/extraction/resume_structure.py` | 21 | **3** |  Reduced by 86% |

---

## 6. Key Complexity Metrics (Before vs After)

High-level metrics comparing the initial prototype state against the post-refactored release.

![Key complexity metrics](figures/06_key_complexity_metrics.png)

### Key Metric Comparison

| Metric | Before Refactor | After Refactor | Improvement |
| :--- | :---: | :---: | :---: |
| **Average Cyclomatic Complexity** | **6.27** (AST) / 5.19 | **3.94** (AST) / **3.65** (Radon) | **Target of 3–4 Achieved** |
| **Maximum Cyclomatic Complexity** | **45** | **9** | **-80.0%** |
| **Functions with CC > 10** | **44** (later 41) | **0** | **100% Eliminated** |
| **Functions with CC > 20** | **10** | **0** | **100% Eliminated** |
| **Pytest Pass Rate** | 100% | **100% (11/11 passed)** | **Zero Regressions** |
