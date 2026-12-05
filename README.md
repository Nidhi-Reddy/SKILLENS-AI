# SkillLens AI

**Evidence-based skill intelligence that connects candidates and recruiters in one pipeline.**

SkillLens reads a resume, extracts skills *with the exact supporting text*, lets candidates prove those skills through a gamified Academy, and shows recruiters ranked candidates together with the evidence behind every requirement. Nothing is a black box: every skill, score and ranking can be traced back to its source.

```
Resume → Evidence → Gap report → Academy (proof) → Apply → Recruiter sees the proof → Status feedback
```

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-06B6D4?logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

---

## Table of contents

- [Key features](#key-features)
- [What makes it different](#what-makes-it-different)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Demo accounts](#demo-accounts)
- [Configuration](#configuration)
- [Running the tests](#running-the-tests)
- [Quality Lab (software metrics)](#quality-lab-software-metrics)
- [Known limitations](#known-limitations)

---

## Key features

### Candidate workspace
| Page | What it does |
|---|---|
| Dashboard | Pipeline progress, best job match, priority skill gaps |
| Resume & Skills | Upload a resume; see every extracted skill with the exact supporting text; add or remove skills |
| Skill Gap Report | Per-job report: each requirement is *Verified / Supported / Partial / Insufficient / Missing*, with the best next action |
| Jobs | Jobs ranked by fit; apply with your evidence attached |
| Job Tracker | Kanban of platform and outside applications |
| Academy | Levelled skill challenges (XP, streaks, badges, boss levels) that write verified evidence to your profile |
| Practice Interview | Adaptive mock interview with concept-coverage scoring |
| Profile & Privacy | Control whether recruiters can discover you |

### Recruiter workspace
| Page | What it does |
|---|---|
| Dashboard | Applications, active jobs, pipeline status |
| Talent Search | Search discoverable resumes by skills, experience and verification; rank against a job |
| Candidate Detail | Full evidence view and resume download |
| Jobs | Paste a job description; requirements are extracted, weights are editable, then publish |
| Job Matching | Ranked heat-matrix of requirement evidence per candidate |
| Pipeline | Kanban board with private notes |
| Compare | Side-by-side comparison of 2–4 candidates |

### Quality Lab (both roles)
Built-in software-metrics and UX-evaluation dashboard. See [Quality Lab](#quality-lab-software-metrics).

---

## What makes it different

1. **Skill Evidence & Ranking Impact Report**: every requirement is graded with its evidence and a *simulated* rank/fit change if it were resolved (always labelled as an estimate).
2. **Explainable extraction**: no skill is reported without a supporting text span; confidence grows with applied context (experience, projects, certifications), not just keyword matches.
3. **Closed-loop pipeline**: Academy results become verified evidence that recruiters see, and recruiter status updates flow back to the candidate with their open requirements.
4. **Contradiction detection**: failing an assessment on a strongly claimed skill flags the claim instead of silently ignoring it.
5. **Consent-based discoverability**: candidates decide whether recruiters can find them.
6. **Honest evaluation**: ranking quality is computed on a labelled set against keyword and TF-IDF baselines. Nothing is hard-coded.

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, SQLAlchemy, Pydantic |
| Database | SQLite (auto-created and seeded on first run) |
| ML / NLP | scikit-learn, NumPy, NetworkX (skill graph), rule-based extraction with a ~180-skill taxonomy |
| Resume parsing | PyMuPDF, pypdf, python-docx, Pillow, Tesseract OCR (optional) |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, lucide-react |
| Quality tooling | pytest, pytest-cov, Radon, Flake8, matplotlib |

---

## Project structure

```
SKILLENS-AI/
├── backend/            FastAPI app
│   ├── api/            REST routers (auth, candidates, jobs, recruiter, academy, interview, ...)
│   ├── algorithms/     ranking, gap engine, verifier, academy, interview, recommendation
│   ├── document/       resume parsing, section detection, canonical builder
│   ├── database/       SQLAlchemy models and session
│   ├── auth/           signed tokens, PBKDF2 password hashing, role checks
│   └── metrics/        software-metrics engine and UX statistics
├── ml/                 extraction (taxonomy, entities), embeddings, evaluation benchmark
├── frontend/           React + TypeScript + Tailwind single-page app
├── tests/              pytest suite
├── docs/               metrics reports, figures, traceability documents
├── start_backend.*     one-command backend launchers (.bat for Windows, .sh for macOS/Linux)
└── start_frontend.*    one-command frontend launchers
```

---

## Getting started

### Prerequisites
- **Python 3.10+** (tested on 3.13)
- **Node.js 18+** and npm (tested on 22)
- *Optional:* [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki) for scanned/image resumes

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/SKILLENS-AI.git
cd SKILLENS-AI
```

### 2. Start the backend (terminal 1)

**Windows (PowerShell / Command Prompt)**
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m backend.main
```

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m backend.main
```

The API runs at **http://127.0.0.1:8000** (interactive docs at `/docs`). On first start it creates `skill_lens.db` and seeds demo candidates, jobs and accounts.

> Shortcut: run `start_backend.bat` (Windows) or `./start_backend.sh` (macOS/Linux), which does the same steps.

### 3. Start the frontend (terminal 2)
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000**. The dev server proxies `/api` calls to the backend on port 8000.

> Shortcut: run `start_frontend.bat` or `./start_frontend.sh`.

### Verify it works
```bash
curl http://127.0.0.1:8000/api/health
# {"status":"ok"}
```
Then sign in with a demo account below.

---

## Demo accounts

Password for all demo accounts: **`password123`**

| Role | Email |
|---|---|
| Candidate | alex.rivera@example.com |
| Recruiter | sarah.recruiter@example.com |

The login page also has **Demo candidate** and **Demo recruiter** buttons. You can register your own accounts as Candidate or Recruiter.

---

## Configuration

All settings have working defaults. Override them with environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `SKILLLENS_SECRET` | built-in dev key | Signing key for auth tokens. **Set this in any real deployment.** |
| `SKILLLENS_TOKEN_TTL_HOURS` | `168` | Token lifetime |
| `DATABASE_URL` | `sqlite:///skill_lens.db` in the project root | Database connection string |
| `STORAGE_DIR` / `UPLOAD_DIR` | `storage/` and `storage/uploads/` | Where metrics and uploaded resumes are kept |
| `TESSERACT_CMD` | auto-detected | Path to the Tesseract executable, if it is not on `PATH` |

### Scanned resumes (OCR)
Text PDFs and DOCX work out of the box. Scanned PDFs and image resumes need Tesseract installed (tick "Add to PATH" on Windows) and a backend restart. If it is missing the app says so and never invents resume content.

---

## Running the tests

```bash
python -m pytest -q
```

The suite covers document parsing, extraction quality, ranking sensitivity, anti-overlap interview logic, academy evidence, RBAC security and a full end-to-end workflow.

---

## Quality Lab (software metrics)

SkillLens ships with its own measurement tooling, cross-checked against established tools. To regenerate every result:

```bash
python -m backend.metrics.measurements
```

This runs code metrics, the Radon comparison, pytest with coverage, the ranking benchmark and runtime timings, then writes `storage/metrics/latest.json`, charts in `docs/figures/` and `docs/software_metrics_report.md`. Anything it cannot measure is reported as *Unavailable* with the reason.

- **Custom metrics engine** (`backend/metrics/software_metrics.py`): LOC/SLOC, McCabe cyclomatic complexity (A–F ranks), Halstead metrics, Maintainability Index, Chidamber & Kemerer suite (WMC, DIT, CBO, RFC, LCOM, ...), coupling and duplication. Standard library only.
- **Cross-validation**: Radon and Flake8 results are compared against the custom engine.
- **Ranking evaluation** (`ml/evaluation/benchmark.py`): P@3, Recall@3, MRR, MAP and NDCG@5 for Keyword vs TF-IDF vs SkillLens on 80 labelled pairs.
- **UI/UX audit**: in-browser accessibility checks (alt text, labels, contrast, target size), task success, rage-click and error rates, SUS survey and a Nielsen heuristic evaluation.

![Ranking benchmark](docs/figures/02_ranking_benchmark.png)

Further reading: [`docs/software_metrics_report.md`](docs/software_metrics_report.md), [`docs/technical_invention_traceability.md`](docs/technical_invention_traceability.md).

---

## Known limitations

- Extraction is rule-based and works best on resumes with standard section headings; unusual layouts can miss sections (users can correct skills in the UI).
- The ranking benchmark dataset is small and synthetic. Use it to compare methods, not as an accuracy claim.
- Academy has dedicated question sets for 14 skills (Python, Java, JavaScript, TypeScript, C++, C, SQL, React, HTML, CSS, Git, Docker, Machine Learning, AWS) and concept sets for 9 categories. Add more in `backend/algorithms/academy/question_bank.py`.
- Learning-resource links point to official documentation and a GeeksforGeeks search.
- SQLite is used for simplicity; switch `DATABASE_URL` for a production database.

---

## Author

**<Your Name>**: [GitHub](https://github.com/<your-username>) · [LinkedIn](https://linkedin.com/in/<your-profile>)
