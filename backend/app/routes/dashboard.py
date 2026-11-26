"""Dashboard analytics and one-click hackathon demo data seeder."""

from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends

from app.core.security import create_access_token, get_current_user, hash_password
from app.db.database import get_db, serialize_doc
from app.services.ai_service import get_ai_ats_feedback
from app.services.ats_engine import analyze_resume
from app.services.parser import resume_dict_to_plain_text

router = APIRouter(tags=["Dashboard & Demo"])

_DEMO_EMAIL = "demo@hackathon.dev"
_DEMO_PASS = "demo1234"
_DEMO_JD = (
    "Looking for a Backend Developer skilled in Python, FastAPI, MongoDB, PostgreSQL, "
    "Docker, Redis, AWS, REST APIs, Git, and automated unit testing."
)


@router.get("/api/dashboard/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)) -> dict:
    """Return user resume stats, ATS score trend, and recurring missing skills."""
    db = get_db()
    user_id = current_user["id"]

    resumes = await db["resumes"].find({"user_id": user_id}).sort("updated_at", -1).to_list(length=100)
    analyses = await db["ats_analyses"].find({"user_id": user_id}).sort("created_at", -1).to_list(length=100)

    scores = [a["overall_score"] for a in analyses if isinstance(a.get("overall_score"), (int, float))]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    best_score = max(scores) if scores else None
    latest_score = scores[0] if scores else None

    score_trend = [
        {
            "id": str(a.get("_id")),
            "date": a.get("created_at"),
            "score": a.get("overall_score"),
            "grade": a.get("grade"),
            "source_name": a.get("source_name") or a.get("source_type"),
        }
        for a in reversed(analyses[:15])
    ]

    missing_counter: Counter[str] = Counter()
    for a in analyses:
        kw = a.get("keyword_analysis") or {}
        for skill in kw.get("missing_keywords") or []:
            missing_counter[skill] += 1

    top_missing_skills = [
        {"skill": skill, "count": count}
        for skill, count in missing_counter.most_common(8)
    ]

    recent_resumes = [
        {
            "id": str(r.get("_id")),
            "title": r.get("title"),
            "template": r.get("template"),
            "target_role": r.get("target_role"),
            "last_ats_score": r.get("last_ats_score"),
            "is_public": bool(r.get("is_public", False)),
            "share_slug": r.get("share_slug"),
            "updated_at": r.get("updated_at"),
        }
        for r in resumes[:5]
    ]

    return {
        "total_resumes": len(resumes),
        "total_ats_scans": len(analyses),
        "average_ats_score": avg_score,
        "best_ats_score": best_score,
        "latest_ats_score": latest_score,
        "score_trend": score_trend,
        "top_missing_skills": top_missing_skills,
        "recent_resumes": recent_resumes,
    }


@router.post("/api/demo/seed")
async def seed_hackathon_demo() -> dict:
    """Idempotently seed a ready-to-demo hackathon account with Before/After resumes and ATS scans."""
    db = get_db()
    now = datetime.now(timezone.utc).isoformat()

    user = await db["users"].find_one({"email": _DEMO_EMAIL})
    if not user:
        user_id = uuid4().hex
        user = {
            "_id": user_id,
            "full_name": "Arjun Mehta (Demo)",
            "email": _DEMO_EMAIL,
            "password_hash": hash_password(_DEMO_PASS),
            "created_at": now,
        }
        await db["users"].insert_one(user)
    else:
        user_id = str(user["_id"])

    existing_resumes = await db["resumes"].find({"user_id": user_id}).to_list(length=20)
    existing_analyses = await db["ats_analyses"].find({"user_id": user_id}).to_list(length=20)

    if not existing_resumes:
        draft_resume = {
            "_id": uuid4().hex,
            "user_id": user_id,
            "title": "Before - Draft Backend Resume",
            "template": "classic",
            "target_role": "backend_developer",
            "personal_info": {
                "full_name": "Arjun Mehta",
                "email": _DEMO_EMAIL,
                "phone": "+91 9876543210",
                "location": "Bengaluru, India",
                "linkedin": "",
                "github": "",
                "portfolio": "",
                "headline": "Software Developer",
            },
            "summary": "Hardworking team player looking for a backend developer role.",
            "experience": [
                {
                    "company": "StartupXYZ",
                    "role": "Backend Intern",
                    "location": "Remote",
                    "start_date": "May 2025",
                    "end_date": "Aug 2025",
                    "current": False,
                    "bullets": [
                        "Responsible for building APIs using Python.",
                        "Worked on database tasks and helped with bug fixes.",
                    ],
                }
            ],
            "education": [
                {
                    "institution": "VIT Vellore",
                    "degree": "B.Tech",
                    "field_of_study": "Computer Science",
                    "location": "Vellore",
                    "start_date": "2022",
                    "end_date": "2026",
                    "gpa": "8.6/10",
                    "highlights": [],
                }
            ],
            "projects": [],
            "skills": [{"category": "Skills", "items": ["Python", "SQL", "Git"]}],
            "certifications": [],
            "achievements": [],
            "languages": ["English", "Hindi"],
            "is_public": False,
            "share_slug": None,
            "last_ats_score": None,
            "created_at": now,
            "updated_at": now,
        }

        optimized_resume = {
            "_id": uuid4().hex,
            "user_id": user_id,
            "title": "After - Optimized Backend Resume",
            "template": "modern",
            "target_role": "backend_developer",
            "personal_info": {
                "full_name": "Arjun Mehta",
                "email": _DEMO_EMAIL,
                "phone": "+91 9876543210",
                "location": "Bengaluru, India",
                "linkedin": "https://linkedin.com/in/arjunmehta",
                "github": "https://github.com/arjunmehta",
                "portfolio": "https://arjunmehta.dev",
                "headline": "Backend Developer | Python, FastAPI & Cloud Systems",
            },
            "summary": (
                "Backend Developer with hands-on experience designing high-throughput REST APIs using "
                "Python, FastAPI, MongoDB, PostgreSQL, and Docker with automated testing."
            ),
            "experience": [
                {
                    "company": "StartupXYZ",
                    "role": "Backend Engineering Intern",
                    "location": "Bengaluru",
                    "start_date": "May 2025",
                    "end_date": "Aug 2025",
                    "current": False,
                    "bullets": [
                        "Architected 12+ FastAPI REST endpoints backed by MongoDB and Redis, serving 15,000+ daily requests.",
                        "Optimized PostgreSQL queries and added indexing, cutting p95 API latency by 45%.",
                        "Containerized microservices with Docker on AWS and added Pytest suites achieving 88% coverage.",
                    ],
                }
            ],
            "education": [
                {
                    "institution": "VIT Vellore",
                    "degree": "B.Tech",
                    "field_of_study": "Computer Science",
                    "location": "Vellore",
                    "start_date": "2022",
                    "end_date": "2026",
                    "gpa": "8.6/10",
                    "highlights": ["Finalist, National FinTech Hackathon 2025"],
                }
            ],
            "projects": [
                {
                    "name": "Distributed Job Queue",
                    "tech_stack": ["Python", "FastAPI", "Redis", "Docker"],
                    "link": "https://github.com/arjunmehta/job-queue",
                    "start_date": "2025",
                    "end_date": "2025",
                    "bullets": [
                        "Engineered async worker pipeline processing 500+ jobs/sec with automatic retries."
                    ],
                }
            ],
            "skills": [
                {"category": "Backend & APIs", "items": ["Python", "FastAPI", "REST API", "Unit Testing"]},
                {"category": "Databases & Cloud", "items": ["MongoDB", "PostgreSQL", "Redis", "Docker", "AWS", "Git"]},
            ],
            "certifications": [{"name": "AWS Cloud Practitioner", "issuer": "Amazon Web Services", "date": "2025", "link": ""}],
            "achievements": ["Solved 450+ DSA problems across LeetCode and Codeforces"],
            "languages": ["English", "Hindi"],
            "is_public": True,
            "share_slug": "arjun-mehta-backend-demo",
            "last_ats_score": None,
            "created_at": now,
            "updated_at": now,
        }

        for r_doc in (draft_resume, optimized_resume):
            plain = resume_dict_to_plain_text(r_doc)
            ats_res = analyze_resume(plain, job_description=_DEMO_JD, target_role="backend_developer")
            ai_fb, ai_prov = await get_ai_ats_feedback(plain, _DEMO_JD, ats_res)
            r_doc["last_ats_score"] = ats_res["overall_score"]
            await db["resumes"].insert_one(r_doc)

            analysis_doc = {
                "_id": uuid4().hex,
                "user_id": user_id,
                "resume_id": r_doc["_id"],
                "source_type": "builder_resume",
                "source_name": r_doc["title"],
                "job_description_preview": _DEMO_JD[:300],
                **ats_res,
                "ai_feedback": ai_fb,
                "ai_provider": ai_prov,
                "created_at": now,
            }
            await db["ats_analyses"].insert_one(analysis_doc)

        existing_resumes = await db["resumes"].find({"user_id": user_id}).to_list(length=20)
        existing_analyses = await db["ats_analyses"].find({"user_id": user_id}).to_list(length=20)

    token = create_access_token(user_id=user_id, email=_DEMO_EMAIL)
    return {
        "message": "Hackathon demo account ready!",
        "email": _DEMO_EMAIL,
        "password": _DEMO_PASS,
        "access_token": token,
        "resumes": [serialize_doc(r) for r in existing_resumes],
        "analyses": [serialize_doc(a) for a in existing_analyses],
    }
