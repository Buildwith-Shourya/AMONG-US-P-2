"""End-to-end API tests for Resume Builder & ATS Checker Backend."""

from __future__ import annotations

import io
import os
import sys
from pathlib import Path

os.environ["DB_MODE"] = "memory"
os.environ["AI_PROVIDER"] = "none"
os.environ["LOCAL_DB_FILE"] = ""

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from docx import Document  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402

from app.db.database import InMemoryDatabase  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_health_and_openapi(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"]["mode"] == "memory"

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "/api/resumes" in openapi.json()["paths"]


def test_auth_flow(client: TestClient):
    # Unauthorized check
    assert client.get("/api/auth/me").status_code == 401

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Sharma",
            "email": "aarav@example.com",
            "password": "password123",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert data["user"]["email"] == "aarav@example.com"

    # Duplicate email -> 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Duplicate",
            "email": "aarav@example.com",
            "password": "password123",
        },
    )
    assert dup.status_code == 409

    # Wrong password -> 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login + /me
    login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Aarav Sharma"


def test_resume_crud_export_and_import(client: TestClient):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Patel",
            "email": "priya@example.com",
            "password": "password123",
        },
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Templates endpoint
    tpl_res = client.get("/api/resumes/templates")
    assert tpl_res.status_code == 200
    assert {t["id"] for t in tpl_res.json()} == {"classic", "modern", "minimal"}

    # Create resume with Unicode punctuation & INR symbol to verify PDF sanitization
    payload = {
        "title": "Backend Engineer Resume — 2026",
        "template": "modern",
        "target_role": "backend_developer",
        "personal_info": {
            "full_name": "Priya Patel",
            "email": "priya@example.com",
            "phone": "+91 9876543210",
            "location": "Bengaluru, India",
            "linkedin": "https://linkedin.com/in/priyapatel",
            "github": "https://github.com/priyapatel",
            "headline": "Backend Developer • Python & FastAPI",
        },
        "summary": "Backend Engineer with 3+ years building high-throughput APIs in Python, FastAPI, MongoDB, and Docker.",
        "skills": [
            {"category": "Languages & Frameworks", "items": ["Python", "FastAPI", "SQL", "PostgreSQL", "MongoDB"]},
            {"category": "Cloud & DevOps", "items": ["Docker", "Git", "REST API", "AWS", "Redis"]},
        ],
        "experience": [
            {
                "company": "FinScale Labs",
                "role": "Software Engineer",
                "location": "Bengaluru",
                "start_date": "Jan 2024",
                "end_date": "",
                "current": True,
                "bullets": [
                    "Architected FastAPI microservices handling 50000+ daily requests and reduced p95 latency by 42%.",
                    "Automated CI/CD pipelines using Docker and GitHub Actions — saving ₹1,50,000/year in infra cost.",
                ],
            }
        ],
        "projects": [
            {
                "name": "Real-time ATS Analyzer",
                "tech_stack": ["Python", "FastAPI", "MongoDB"],
                "link": "https://github.com/priyapatel/ats-analyzer",
                "bullets": [
                    "Built NLP keyword matching engine scoring resumes across 5 weighted categories in <50ms."
                ],
            }
        ],
        "education": [
            {
                "institution": "NIT Surat",
                "degree": "B.Tech",
                "field_of_study": "Computer Science",
                "start_date": "2019",
                "end_date": "2023",
                "gpa": "8.9/10",
                "highlights": ["Winner, Smart India Hackathon"],
            }
        ],
        "certifications": [{"name": "AWS Certified Developer", "issuer": "Amazon", "date": "2025"}],
        "achievements": ["Published open-source FastAPI starter with 400+ stars"],
        "languages": ["English", "Hindi"],
    }

    create_res = client.post("/api/resumes", json=payload, headers=headers)
    assert create_res.status_code == 201
    resume_id = create_res.json()["id"]

    # List & Get
    assert len(client.get("/api/resumes", headers=headers).json()) == 1
    assert client.get(f"/api/resumes/{resume_id}", headers=headers).status_code == 200

    # Update
    upd = client.put(f"/api/resumes/{resume_id}", json={"template": "classic"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["template"] == "classic"

    # Export all 3 PDF templates + TXT
    exported_pdf = b""
    for tpl in ("classic", "modern", "minimal"):
        pdf_res = client.get(f"/api/resumes/{resume_id}/export/pdf?template={tpl}", headers=headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF")
        exported_pdf = pdf_res.content

    txt_res = client.get(f"/api/resumes/{resume_id}/export/txt", headers=headers)
    assert txt_res.status_code == 200
    assert "PRIYA PATEL" in txt_res.text

    # Import generated PDF back into a builder draft
    imp_pdf = client.post(
        "/api/resumes/import",
        files={"file": ("priya.pdf", exported_pdf, "application/pdf")},
        headers=headers,
    )
    assert imp_pdf.status_code == 201
    assert imp_pdf.json()["personal_info"]["email"] == "priya@example.com"

    # Import DOCX into a builder draft
    docx_bytes = _make_docx_bytes([
        "Rohan Verma",
        "rohan@example.com | +91 9123456789 | github.com/rohanv",
        "SUMMARY",
        "Full-stack developer skilled in React and Node.js.",
        "SKILLS",
        "Frontend: React, TypeScript, Tailwind CSS",
        "EXPERIENCE",
        "Frontend Intern | Acme Tech | 2025",
        "- Built reusable React dashboard components reducing load time by 30%.",
    ])
    imp_docx = client.post(
        "/api/resumes/import",
        files={"file": ("rohan.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=headers,
    )
    assert imp_docx.status_code == 201
    assert imp_docx.json()["personal_info"]["email"] == "rohan@example.com"

    # Duplicate & Delete
    dup = client.post(f"/api/resumes/{resume_id}/duplicate", headers=headers)
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["title"]
    dup_id = dup.json()["id"]

    del_res = client.delete(f"/api/resumes/{dup_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/resumes/{dup_id}", headers=headers).status_code == 404

    # Run ATS check directly on builder resume
    ats_builder = client.post(
        f"/api/ats/analyze-resume/{resume_id}",
        json={
            "job_description": "Looking for a Backend Developer with Python, FastAPI, MongoDB, PostgreSQL, Docker, REST API, AWS, and Redis.",
            "include_ai_feedback": True,
        },
        headers=headers,
    )
    assert ats_builder.status_code == 200
    report = ats_builder.json()
    assert report["overall_score"] >= 70
    assert "python" in report["keyword_analysis"]["matched_keywords"]

    # Verify last_ats_score updated on resume & saved in history
    refreshed = client.get(f"/api/resumes/{resume_id}", headers=headers).json()
    assert refreshed["last_ats_score"] == report["overall_score"]

    history = client.get("/api/ats/history", headers=headers).json()
    assert len(history) >= 1
    report_id = history[0]["id"]
    assert client.get(f"/api/ats/history/{report_id}", headers=headers).status_code == 200
    assert client.delete(f"/api/ats/history/{report_id}", headers=headers).status_code == 200


def test_ats_scoring_and_file_upload_and_ai_endpoints(client: TestClient):
    roles = client.get("/api/ats/roles")
    assert roles.status_code == 200
    assert any(r["id"] == "fullstack_developer" for r in roles.json())

    jd = (
        "We need a Full-Stack Developer proficient in React, TypeScript, Node.js, "
        "Python, FastAPI, MongoDB, Docker, AWS, and REST APIs with automated testing."
    )

    strong_resume = """
    Ananya Rao
    ananya.rao@example.com | +91 9988776655 | linkedin.com/in/ananyarao | github.com/ananyarao

    SUMMARY
    Full-Stack Developer with 3 years of experience shipping scalable web platforms using React, TypeScript, FastAPI, and MongoDB.

    SKILLS
    Frontend: ReactJS, TypeScript, Tailwind CSS, Jest
    Backend: Python, FastAPI, Node.js, MongoDB, REST APIs, Docker, AWS

    EXPERIENCE
    Software Engineer | CloudPulse | 2023 - Present
    - Architected React and FastAPI analytics portal serving 25,000+ monthly active users.
    - Optimized MongoDB aggregation pipelines, reducing query latency by 55%.
    - Deployed containerized services on AWS using Docker and CI/CD pipelines.
    - Built automated test suites with Jest and Pytest achieving 90% coverage.

    PROJECTS
    Resume ATS Platform | React, FastAPI, Docker
    - Engineered keyword normalization engine improving match accuracy by 35%.

    EDUCATION
    B.Tech in Information Technology | IIIT Allahabad | 2019 - 2023
    """

    weak_resume = """
    John Doe
    I am a hardworking team player looking for a job.
    I worked on a website and was responsible for helping with frontend tasks and duties included fixing bugs.
    I know basic HTML and some computer stuff.
    """

    strong_res = client.post("/api/ats/analyze-text", json={"resume_text": strong_resume, "job_description": jd})
    weak_res = client.post("/api/ats/analyze-text", json={"resume_text": weak_resume, "job_description": jd})

    assert strong_res.status_code == 200
    assert weak_res.status_code == 200

    strong_body = strong_res.json()
    weak_body = weak_res.json()
    assert strong_body["overall_score"] > weak_body["overall_score"] + 30
    assert "react" in strong_body["keyword_analysis"]["matched_keywords"]
    assert len(weak_body["impact_analysis"]["weak_phrases_found"]) >= 2

    # Anonymous file upload (.docx)
    docx_bytes = _make_docx_bytes([
        "Kavya Nair",
        "kavya@example.com | +91 9000011111 | linkedin.com/in/kavyanair",
        "SKILLS",
        "Python, FastAPI, MongoDB, Docker, Git",
        "EXPERIENCE",
        "Backend Developer | TechCorp | 2024",
        "- Built REST APIs with FastAPI and MongoDB improving throughput by 40%.",
    ])
    file_res = client.post(
        "/api/ats/analyze-file",
        files={"file": ("kavya.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"target_role": "backend_developer", "include_ai_feedback": "true"},
    )
    assert file_res.status_code == 200
    assert file_res.json()["id"] is None  # anonymous scan not persisted

    # AI Assistant endpoints
    enh = client.post(
        "/api/ai/enhance-bullets",
        json={
            "bullets": ["responsible for building backend APIs", "worked on database optimization"],
            "role": "Backend Developer",
        },
    )
    assert enh.status_code == 200
    assert len(enh.json()["enhanced"]) == 2

    summ = client.post(
        "/api/ai/generate-summary",
        json={
            "target_role": "Full-Stack Developer",
            "skills": ["React", "TypeScript", "FastAPI", "MongoDB"],
            "experience_years": 2,
            "highlights": ["shipped 3 production web apps"],
        },
    )
    assert summ.status_code == 200
    assert "Full-Stack Developer" in summ.json()["summary"]

    tailor = client.post(
        "/api/ai/tailor-suggestions",
        json={"resume_text": weak_resume, "job_description": jd},
    )
    assert tailor.status_code == 200
    assert len(tailor.json()["missing_skills"]) > 0


def test_compare_cover_letter_interview_share_dashboard_and_demo_seed(client: TestClient, tmp_path: Path):
    # 1. Demo seed idempotency
    seed_1 = client.post("/api/demo/seed")
    assert seed_1.status_code == 200
    s1 = seed_1.json()
    assert s1["email"] == "demo@hackathon.dev"
    assert len(s1["resumes"]) == 2
    assert len(s1["analyses"]) == 2
    token = s1["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    seed_2 = client.post("/api/demo/seed")
    assert seed_2.status_code == 200
    assert len(seed_2.json()["resumes"]) == 2

    # 2. Dashboard stats
    dash = client.get("/api/dashboard/stats", headers=headers)
    assert dash.status_code == 200
    dash_body = dash.json()
    assert dash_body["total_resumes"] == 2
    assert dash_body["total_ats_scans"] == 2
    assert dash_body["best_ats_score"] >= dash_body["average_ats_score"]
    assert len(dash_body["score_trend"]) == 2

    # 3. Before vs After ATS compare
    jd = "Backend Developer with Python, FastAPI, MongoDB, PostgreSQL, Docker, AWS, Redis."
    before_txt = "John Doe\nResponsible for backend tasks and worked on basic Python scripts."
    after_txt = (
        "John Doe\njohn@example.com | +91 9876543210 | linkedin.com/in/johndoe\n"
        "SUMMARY\nBackend Developer skilled in Python, FastAPI, MongoDB, Docker.\n"
        "SKILLS\nPython, FastAPI, MongoDB, PostgreSQL, Docker, AWS, Redis, Git\n"
        "EXPERIENCE\nBackend Engineer | Acme | 2024\n"
        "- Architected FastAPI microservices handling 40,000+ daily requests, cutting latency by 45%."
    )
    cmp_res = client.post(
        "/api/ats/compare",
        json={
            "before_text": before_txt,
            "after_text": after_txt,
            "job_description": jd,
            "target_role": "backend_developer",
        },
    )
    assert cmp_res.status_code == 200
    cmp_body = cmp_res.json()
    assert cmp_body["after_score"] > cmp_body["before_score"]
    assert cmp_body["score_delta"] > 0
    assert "fastapi" in cmp_body["newly_matched_keywords"]

    # 4. Cover letter (raw text + resume_id)
    cl_text = client.post(
        "/api/ai/generate-cover-letter",
        json={
            "resume_text": after_txt,
            "job_description": jd,
            "company_name": "FinScale Labs",
            "role_title": "Backend Developer",
            "tone": "professional",
        },
    )
    assert cl_text.status_code == 200
    assert "FinScale Labs" in cl_text.json()["cover_letter"]

    resume_id = s1["resumes"][1]["id"]
    cl_id = client.post(
        "/api/ai/generate-cover-letter",
        json={
            "resume_id": resume_id,
            "job_description": jd,
            "company_name": "RazorPay",
            "role_title": "Backend Engineer",
            "tone": "concise",
        },
        headers=headers,
    )
    assert cl_id.status_code == 200
    assert "Arjun Mehta" in cl_id.json()["cover_letter"]

    # 5. Interview prep questions
    iq = client.post(
        "/api/ai/interview-questions",
        json={
            "resume_text": after_txt,
            "job_description": jd,
            "target_role": "backend_developer",
            "num_questions": 8,
        },
    )
    assert iq.status_code == 200
    iq_body = iq.json()
    assert len(iq_body["technical_questions"]) >= 2
    assert len(iq_body["behavioral_questions"]) >= 1
    assert len(iq_body["resume_deep_dive"]) >= 1

    # 6. Public resume sharing toggle + public JSON & PDF + unshare 404
    draft_id = s1["resumes"][0]["id"]
    share_on = client.post(f"/api/resumes/{draft_id}/share", json={"is_public": True}, headers=headers)
    assert share_on.status_code == 200
    slug = share_on.json()["share_slug"]
    assert slug

    pub_json = client.get(f"/api/public/resumes/{slug}")
    assert pub_json.status_code == 200
    assert pub_json.json()["id"] == draft_id

    pub_pdf = client.get(f"/api/public/resumes/{slug}/pdf")
    assert pub_pdf.status_code == 200
    assert pub_pdf.content.startswith(b"%PDF")

    share_off = client.post(f"/api/resumes/{draft_id}/share", json={"is_public": False}, headers=headers)
    assert share_off.status_code == 200
    assert client.get(f"/api/public/resumes/{slug}").status_code == 404

    # 7. Local JSON DB persistence across reload
    import asyncio

    db_file = tmp_path / "persisted.json"

    async def _verify_json_persistence():
        db1 = InMemoryDatabase(persist_path=db_file)
        await db1["items"].insert_one({"_id": "item1", "name": "Hackathon"})
        db2 = InMemoryDatabase(persist_path=db_file)
        loaded = await db2["items"].find_one({"_id": "item1"})
        assert loaded is not None and loaded["name"] == "Hackathon"

    asyncio.run(_verify_json_persistence())
