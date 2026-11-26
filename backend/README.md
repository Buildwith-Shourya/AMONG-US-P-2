# Resume Builder & ATS Checker Backend

Complete **FastAPI + MongoDB + Hybrid AI** backend for a Resume Builder & ATS Checker application.

## Features
- **Auth (JWT)**: Register, Login, `/api/auth/me` with `scrypt` password hashing.
- **Persistent Zero-Config Database**: Uses `pymongo.AsyncMongoClient` (`MONGODB_URI` in `.env`), with automatic **JSON-persisted local fallback** (`data/local_db.json`) so your hackathon demo survives server restarts even without MongoDB running.
- **Resume Builder CRUD & Import/Export**:
  - Create, list, edit, duplicate, delete structured resumes.
  - Auto-import existing `.pdf`, `.docx`, or `.txt` resumes into editable builder drafts.
  - Export 3 ATS-safe single-column PDF templates (`classic`, `modern`, `minimal`) + plain-text `.txt` preview.
  - **Public Shareable Links**: Toggle public sharing to get `/api/public/resumes/{share_slug}` and `/pdf` links for recruiters/judges.
- **ATS Checker & Before/After Comparison**:
  - Upload `.pdf`/`.docx`/`.txt`, paste raw text, or scan a saved builder resume directly.
  - 100-point weighted breakdown across **Keywords (35)**, **Sections (20)**, **Impact & Metrics (20)**, **Formatting (15)**, and **Contact/Links (10)**.
  - **`POST /api/ats/compare`**: Compare a "Before" draft vs "After" optimized resume to showcase exact `+score_delta` and newly matched keywords.
- **Hybrid AI Career Suite**:
  - Bullet Rewriter, Summary Generator, JD Tailoring, **Cover Letter Generator**, and **Interview Prep Questions** (Technical, Behavioral STAR, Resume Deep-Dive).
  - Works offline via deterministic engine; automatically upgrades to **Gemini** or **OpenAI** when `GEMINI_API_KEY` or `OPENAI_API_KEY` is set in `.env`.
- **Dashboard Analytics & 1-Click Demo Seeder**:
  - `POST /api/demo/seed` creates `demo@hackathon.dev` (`demo1234`) with Before/After resumes, public share link, and ATS scans.
  - `GET /api/dashboard/stats` returns score trends, averages, and top recurring missing skills.

---

## Quick Start

```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger UI: **http://127.0.0.1:8000/docs**
- Postman / Thunder Client: Import [postman_collection.json](postman_collection.json)

### 2-Minute Hackathon Judge Demo Flow
1. Call `POST /api/demo/seed` — instantly populates `demo@hackathon.dev` with a Before draft & After optimized resume + ATS reports and returns a JWT `access_token`.
2. Call `GET /api/dashboard/stats` with the token to show ATS score progression and recurring skill gaps.
3. Call `POST /api/ats/compare` with the Before/After resume texts to highlight the live `+score_delta`.
4. Open `GET /api/public/resumes/arjun-mehta-backend-demo/pdf` in a browser to download the shareable ATS-safe PDF.
5. Call `POST /api/ai/generate-cover-letter` and `POST /api/ai/interview-questions` for end-to-end job prep.

---

## Deployment (Docker & Render)

- **Docker**:
  ```bash
  cd backend
  docker build -t resume-ats-api .
  docker run -p 8000:8000 --env-file .env resume-ats-api
  ```
- **Render (1-Click Blueprint)**: Push the repo to GitHub and deploy using [render.yaml](render.yaml). Set optional `MONGODB_URI`, `GEMINI_API_KEY`, or `OPENAI_API_KEY` in Render environment variables.

---

## API Endpoints

| Group | Method | Endpoint | Auth | Description |
|---|---|---|---|---|
| System | GET | `/health` | No | Server, DB mode, JSON persistence & AI provider |
| Demo | POST | `/api/demo/seed` | No | Idempotently seed demo account + Before/After resumes |
| Auth | POST | `/api/auth/register` | No | Register user & get JWT |
| Auth | POST | `/api/auth/login` | No | Login & get JWT |
| Auth | GET | `/api/auth/me` | Yes | Current user profile |
| Builder | GET | `/api/resumes/templates` | No | List 3 ATS PDF templates |
| Builder | POST/GET | `/api/resumes` | Yes | Create / list user's resumes |
| Builder | POST | `/api/resumes/import` | Yes | Import `.pdf`/`.docx`/`.txt` into draft |
| Builder | GET/PUT/DELETE | `/api/resumes/{id}` | Yes | Read / update / delete resume |
| Builder | POST | `/api/resumes/{id}/duplicate` | Yes | Clone resume |
| Builder | GET | `/api/resumes/{id}/export/pdf` | Yes | Download ATS PDF (`?template=classic\|modern\|minimal`) |
| Builder | GET | `/api/resumes/{id}/export/txt` | Yes | Download plain-text ATS preview |
| Share | POST | `/api/resumes/{id}/share` | Yes | Toggle public share link & slug |
| Public | GET | `/api/public/resumes/{slug}` | No | View publicly shared resume JSON |
| Public | GET | `/api/public/resumes/{slug}/pdf` | No | Download publicly shared resume PDF |
| ATS | GET | `/api/ats/roles` | No | List built-in target role skill profiles |
| ATS | POST | `/api/ats/analyze-file` | Optional | Scan uploaded `.pdf`/`.docx`/`.txt` |
| ATS | POST | `/api/ats/analyze-text` | Optional | Scan pasted resume text |
| ATS | POST | `/api/ats/analyze-resume/{id}` | Yes | Scan saved builder resume & save score |
| ATS | POST | `/api/ats/compare` | No | Compare Before vs After resume ATS scores |
| ATS | GET/DELETE | `/api/ats/history` | Yes | View or delete saved ATS scan reports |
| AI | POST | `/api/ai/enhance-bullets` | No | Rewrite weak bullets with action verbs & metrics |
| AI | POST | `/api/ai/generate-summary` | No | Generate ATS professional summary |
| AI | POST | `/api/ai/tailor-suggestions` | No | Compare resume vs JD & get tailoring steps |
| AI | POST | `/api/ai/generate-cover-letter` | Optional | Generate tailored cover letter (`resume_text` or `resume_id`) |
| AI | POST | `/api/ai/interview-questions` | No | Generate technical, behavioral & resume deep-dive questions |
| Dashboard | GET | `/api/dashboard/stats` | Yes | Resume counts, score trend & top missing skills |

## Run Tests

```bash
cd backend
DB_MODE=memory LOCAL_DB_FILE="" .venv/bin/pytest -v
```
