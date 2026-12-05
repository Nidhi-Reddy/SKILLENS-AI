# SkillLens

Evidence-based skill intelligence that connects **candidates** and **recruiters** in one pipeline.

```
Resume  ->  Evidence  ->  Gap report  ->  Academy (proof)  ->  Apply  ->  Recruiter sees the proof  ->  Status feedback
```

## Run it (Windows, two terminals)

1. **Backend**: double-click `start_backend.bat` (or run `python -m backend.main` from this folder). API on http://127.0.0.1:8000 (docs at `/docs`).
2. **Frontend**: double-click `start_frontend.bat` (or `cd frontend && npm install && npm run dev`). App on **http://localhost:3000**.

macOS/Linux: `./start_backend.sh` and `./start_frontend.sh`.

The first start creates `skill_lens.db` and seeds 10 demo candidates (resumes processed by the real extraction pipeline), 8 jobs and demo accounts.
**If you used an older version, delete your old `skill_lens.db`** so the new schema and demo data load.

### Demo accounts (password `password123`)
| Role | Email |
|---|---|
| Candidate | alex.rivera@example.com |
| Recruiter | sarah.recruiter@example.com |

The login page also has "Demo candidate" and "Demo recruiter" buttons. You can register real accounts as Candidate or Recruiter.

### Reading scanned resumes (OCR)
Text PDFs and DOCX work out of the box. **Scanned PDFs and image resumes need the Tesseract engine**:
install it from https://github.com/UB-Mannheim/tesseract/wiki (tick "Add to PATH") and restart the backend. If Tesseract is missing, the app tells you so; it never invents resume content.

## What is in the app

**Candidate workspace**: Dashboard (pipeline progress, best match, priority gaps) · Resume & Skills (upload, every skill with the exact supporting text, add/remove skills) · Skill Gap Report · Jobs (ranked, apply with evidence) · Job Tracker (kanban of platform + outside applications) · Academy · Practice Interview · Profile & Privacy.

**Recruiter workspace** (kept lightweight, no company administration): Dashboard · Talent Search (all discoverable resumes, filter by skills/experience/verified, rank against a job, add resumes) · Candidate evidence view (+ resume download) · Jobs (paste a JD, requirements are extracted, edit weights, publish) · Job Matching (ranked heat-matrix of requirement evidence) · Pipeline (kanban + private notes) · Compare (2-4 candidates side by side).

**Quality Lab** (both roles, the project's metrics/UX aim): see below.

## Novelty
1. **Skill Evidence & Ranking Impact Report**: each job requirement is Verified / Supported / Partial / Insufficient / Missing, with the evidence, the best next action, and a *simulated* rank/fit change if it were resolved (always labelled an estimate).
2. **Explainable extraction**: no skill without a supporting text span; confidence rises with applied context (experience/project/certification) not just a keyword list.
3. **Closed pipeline**: assessments write verified evidence that recruiters see; recruiter pipeline status feeds back to the candidate with open requirements.
4. **Contradiction detection**: a failed assessment on a strongly claimed skill flags the claim instead of silently ignoring it.
5. **Consent-based discoverability**: candidates choose whether recruiters can find them.
6. **Honest evaluation**: ranking quality is computed on a labelled set against keyword and TF-IDF baselines (nothing hard-coded).

## Quality Lab (Software Metrics project)
**Regenerate every result:** `python -m backend.metrics.measurements` (or Quality Lab -> *Before vs after* -> *Run measurements*). It runs the code metrics, Radon comparison, pytest with coverage, the ranking benchmark and runtime timings, then saves `storage/metrics/latest.json`, `docs/software_metrics_results.csv`, charts in `docs/figures/` and `docs/software_metrics_report.md`. Anything it cannot measure is shown as *Unavailable* with the reason. `docs/metrics_baseline.json` is the BEFORE snapshot taken with the same engine.

* **Established tools (cross-validation)**: **Radon** (CC, MI, Halstead, raw metrics) and **Flake8** (lint) are run by `backend/metrics/external_tools.py` and shown on Quality Lab -> *Tool validation*, which compares Radon with our engine (function-level CC agreement, correlation, MI difference). From a terminal: `radon cc backend ml -a -s`, `radon mi backend ml -s`, `radon hal backend`, `flake8 --max-line-length=140 --statistics backend ml`.
* **Custom software metrics tool** (`backend/metrics/software_metrics.py`): LOC/SLOC/comment ratio, McCabe cyclomatic complexity with A-F ranks, Halstead volume/difficulty/effort, Maintainability Index, Chidamber & Kemerer metrics (WMC, NOM, DIT, NOC, CBO, RFC, LCOM), module coupling (Ca, Ce, instability) and duplication, over this project's Python and TypeScript code. Pure standard library.
* **Ranking evaluation** (`ml/evaluation/benchmark.py`): P@3, Recall@3, MRR, MAP, NDCG@5 for Keyword vs TF-IDF vs SkillLens on 80 labelled pairs. The dataset is small and synthetic: use it to compare methods, not as an accuracy claim.
* **UI/UX evaluation tool**: in-browser audit of every page (alt text, control names, form labels, headings, landmarks, WCAG AA contrast, target size, FCP/LCP/CLS), automatic task success and time-on-task, rage-click and error rates, a System Usability Scale survey and a Nielsen heuristic evaluation.
* **Runtime health**: real API latency (avg/p95), memory and request counts.

## What was fixed
* Backend crashed on start (`Optional` not imported in `api/auth.py`); `Tuple` missing in two algorithm files (ranking sensitivity and interview would crash).
* **Resume extraction**: your sample PDFs/PNGs are image-only. The old parser found no text and silently substituted fake "Python, React, PostgreSQL" text. Now: PDF text layer -> OCR fallback (pre-processed), DOCX incl. tables, and a clear error instead of fake data. 35-skill vocabulary replaced with a ~180-skill taxonomy with aliases, correct handling of `C++`, `C#`, `Go`, `R`.
* Upload created a *new* candidate on every upload; it now updates the signed-in candidate's profile.
* Unsigned base64 tokens and "no token = default candidate" fallback replaced by signed, expiring tokens, PBKDF2 passwords, real 401 handling.
* Absolute database/storage paths (no more behaviour depending on the folder you start from); resume files served only through an authenticated endpoint.
* Interview session budget never advanced (state was per request); answer scoring now rewards concept coverage rather than just length.
* Recruiter-created jobs saved the wrong recruiter id; preferred skills are now stored.
* Fake "metrics" (hard-coded 0.94 precision etc.) removed and replaced with computed values.

## Project layout
```
backend/        FastAPI app (api/, algorithms/, document/, metrics/, database/)
ml/             extraction (taxonomy, structure, entities), embeddings, evaluation
frontend/       React + TypeScript + Tailwind (no extra runtime dependencies)
tests/          pytest suite (python -m pytest -q)
```

## Known limits
* The extractor is rule-based and works best on standard section headings; unusual layouts can miss sections. Users can correct skills in the UI.
* Academy has dedicated question sets for 14 skills (Python, Java, JavaScript, TypeScript, C++, C, SQL, React, HTML, CSS, Git, Docker, Machine Learning, AWS) and concept sets for 9 categories; other skills use their category set. Add questions in `backend/algorithms/academy/question_bank.py`.
* Learning-resource links go to official docs and a GeeksforGeeks search.
