# HireSphere — Smart Candidate Matching & Explainable AI Resume Analytics

HireSphere is an explainable, decision-support recruitment platform built with **FastAPI**, **SQLAlchemy**, **Scikit-learn**, **PyMuPDF**, **ReportLab**, and an interactive **Three.js + Lenis + GSAP** frontend.

> **Responsible Hiring Notice:** HireSphere provides transparent matching indicators to assist human recruiters. Scores are **not** employment probabilities, protected demographic attributes are never used, and candidates are never automatically accepted or rejected.

---

## Features

- **Recruiter Authentication & Isolation:** JWT authentication (`PyJWT`), Argon2id password hashing (`argon2-cffi`), and strict per-user data isolation.
- **Multi-PDF Resume Parsing:** Drag-and-drop single or batch PDF uploads using PyMuPDF, SHA-256 duplicate detection, and explicit handling for empty, corrupted, or scanned image-only PDFs without fabricating data.
- **Technical NLP & Skill Extraction:** Technical-term-preserving preprocessing (`C++`, `C#`, `.NET`, `Node.js`, `Scikit-learn`, `NLP`, `LLM`, `RAG`, `SQL`) plus candidate contact, education, experience, and project extraction.
- **Explainable ML Matching Engine:**
  - **Required Skill Coverage (60%)**: `Matched Required Skills / Total Required Skills`
  - **Preferred Skill Coverage (15%)**: `Matched Preferred Skills / Total Preferred Skills`
  - **TF-IDF Cosine Similarity (25%)**: `Cosine Similarity = (A · B) / (||A|| × ||B||)`
- **Interactive Analytics & Dashboards:** Chart.js visualizations for score distributions, top technical skills, upload trends, and job-level pipelines.
- **PDF Reports:** Downloadable candidate matching reports and ranked job shortlists generated with ReportLab.

---

## Project Structure

```text
ResumeX/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + static frontend mount
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # SQLAlchemy engine & session management
│   │   ├── models/              # User, Resume, Job, Analysis ORM models
│   │   ├── schemas/             # Pydantic validation & response schemas
│   │   ├── routes/              # auth, resumes, jobs, matching, analytics, reports
│   │   ├── services/            # pdf_parser, text_preprocessing, skill_extractor, resume_analyzer, matching_engine, report_generator
│   │   ├── ml/                  # tfidf_matcher, optional semantic_matcher
│   │   └── utils/               # security, file_validation
│   ├── tests/                   # Pytest automated test suite
│   ├── uploads/                 # Randomized stored PDF directory
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── index.html               # SaaS Landing Page
    ├── pages/                   # login, register, dashboard, resumes, jobs, matching, candidate, analytics, settings
    ├── css/                     # style.css, auth.css, dashboard.css, responsive.css
    └── js/                      # config, api, components, auth, dashboard, resumes, jobs, matching, candidate, analytics, settings
```

---

## Installation & Local Development (Windows)

1. **Create and activate the Python virtual environment:**

```powershell
cd c:\Projects\ResumeX\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. **Configure environment variables:**

Copy `.env.example` to `.env` and set a strong `JWT_SECRET_KEY`:

```powershell
Copy-Item .env.example .env
```

3. **Run the FastAPI server (serves both the REST API and the frontend):**

```powershell
cd c:\Projects\ResumeX\backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

4. **Open HireSphere in your browser:**

- Application UI: `http://127.0.0.1:8000/`
- Interactive API Docs (Swagger): `http://127.0.0.1:8000/docs`

---

## Deploying to Vercel

This repository includes `vercel.json`, `api/index.py`, and a slim root `requirements.txt` configured for Vercel Python Serverless Functions.

1. Import the GitHub repository in **Vercel** with the **Framework Preset: Other** and **Root Directory: `./`**.
2. Add Environment Variables in **Vercel Project Settings -> Environment Variables**:
   - `JWT_SECRET_KEY`: a strong random secret (at least 32 characters).
   - `DATABASE_URL` *(recommended for persistence)*: a PostgreSQL connection URL (e.g. Neon / Supabase / Vercel Postgres). Without it, SQLite falls back to ephemeral `/tmp/hiresphere.db`.
3. Deploy — Vercel routes `/` and `/api/*` through `api/index.py`.

---

## Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
