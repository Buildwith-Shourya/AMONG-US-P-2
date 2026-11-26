# ResumeForge 3D — AI Resume Builder & ATS Checker

Full-stack hackathon project featuring a **Streamlit Cloud 3D Web App** (`streamlit_app.py`), a **React + TypeScript + Three.js 3D** frontend (`frontend/`), and a **Python + FastAPI + MongoDB + Hybrid AI** backend (`backend/`).

## Deploy on Streamlit Community Cloud (1-Click)

1. Go to **https://share.streamlit.io** and sign in with GitHub.
2. Click **"New app"** and select:
   - **Repository:** `Buildwith-Shourya/AMONG-US-P-2`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
3. *(Optional)* In **Advanced settings -> Secrets**, add `GEMINI_API_KEY` or `OPENAI_API_KEY` if you want LLM-powered rewrites (works offline out-of-the-box without keys).
4. Click **Deploy**!

### Run Streamlit Locally
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

---

## Architecture (Full-Stack React + FastAPI)

- **`streamlit_app.py`** — All-in-one Streamlit + Three.js 3D app powered directly by `backend/app/services/*` for instant Streamlit Community Cloud deployment.
- **`backend/`** — FastAPI REST API (`http://127.0.0.1:8000`)
  - JWT Authentication (`scrypt` + `PyJWT`)
  - MongoDB (`pymongo.AsyncMongoClient`) with automatic atomic JSON persistence fallback (`data/local_db.json`)
  - Resume Builder CRUD + PDF/DOCX/TXT Import + 3 ATS-safe single-column PDF templates (`classic`, `modern`, `minimal`)
  - 100-Point ATS Engine + Before vs After comparison
  - Hybrid AI Studio (Bullet Rewriter, Summary Generator, JD Tailoring, Cover Letter Generator, Interview Prep Coach)
  - Public shareable resume links (`/api/public/resumes/{slug}`), Dashboard analytics, 1-Click Demo Seeder (`POST /api/demo/seed`), Postman collection, Dockerfile, and Render blueprint
- **`frontend/`** — React + Vite + Three.js WebGL (`http://127.0.0.1:5173`)

## Quick Start (FastAPI + React)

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
