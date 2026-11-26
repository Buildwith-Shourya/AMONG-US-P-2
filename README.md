# ResumeForge 3D — AI Resume Builder & ATS Checker

Full-stack hackathon project featuring a **React + TypeScript + Three.js 3D** frontend and a **Python + FastAPI + MongoDB + Hybrid AI** backend.

## Architecture

- **`backend/`** — FastAPI REST API (`http://127.0.0.1:8000`)
  - JWT Authentication (`scrypt` + `PyJWT`)
  - MongoDB (`pymongo.AsyncMongoClient`) with automatic atomic JSON persistence fallback (`data/local_db.json`)
  - Resume Builder CRUD + PDF/DOCX/TXT Import + 3 ATS-safe single-column PDF templates (`classic`, `modern`, `minimal`)
  - 100-Point ATS Engine (Keyword & Skill Match, Section Completeness, Impact & Metrics, Formatting Hygiene, Contact/Links) + Before vs After comparison
  - Hybrid AI Studio (Bullet Rewriter, Summary Generator, JD Tailoring, Cover Letter Generator, Interview Prep Coach) — offline rule-based + optional Gemini / OpenAI keys
  - Public shareable resume links (`/api/public/resumes/{slug}`), Dashboard analytics, 1-Click Demo Seeder (`POST /api/demo/seed`), Postman collection, Dockerfile, and Render blueprint
- **`frontend/`** — React + Vite + Three.js WebGL (`http://127.0.0.1:5173`)
  - Interactive **Three.js 3D** Holographic Resume Scanner with sweeping ATS laser, orbiting skill nodes, ambient particle field, and dynamic 3D ATS Score Orb
  - Glassmorphism dark workspace with live A4 Resume Builder & instant PDF preview
  - ATS Checker & Before/After Comparison Lab
  - AI Career Studio & Recruiter-ready Public Resume Viewer

## Quick Start

### 1. Start Backend
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Swagger UI: `http://127.0.0.1:8000/docs`

### 2. Start Frontend
```bash
cd frontend
npm install
npm run dev
```
Open: `http://127.0.0.1:5173` — click **"Launch 1-Click Hackathon Demo"** to explore pre-seeded Before/After resumes, ATS scores, and AI tools immediately.

## Deployment
- Backend: Deploy `backend/` using [backend/render.yaml](backend/render.yaml) or [backend/Dockerfile](backend/Dockerfile).
- Frontend: Build static bundle with `cd frontend && npm run build` (`dist/`), setting `VITE_API_URL` to your deployed backend URL.
