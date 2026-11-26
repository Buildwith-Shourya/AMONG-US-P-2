"""ATS checker analysis and scan history routes."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.security import get_current_user, get_optional_user
from app.db.database import get_db, serialize_doc
from app.models.ats import ATSCompareRequest, ATSCompareResponse, ATSReportResponse, ATSResumeCheckRequest, ATSTextCheckRequest
from app.services.ai_service import get_ai_ats_feedback
from app.services.ats_engine import ROLE_PROFILES, analyze_resume
from app.services.parser import extract_text_from_upload, resume_dict_to_plain_text

router = APIRouter(prefix="/api/ats", tags=["ATS Checker"])


async def _run_and_optionally_save(
    *,
    resume_text: str,
    job_description: str,
    target_role: str,
    include_ai_feedback: bool,
    source_type: str,
    source_name: str,
    user: dict | None,
    resume_id: str | None = None,
) -> ATSReportResponse:
    analysis = analyze_resume(
        resume_text=resume_text,
        job_description=job_description,
        target_role=target_role,
    )

    ai_feedback = None
    ai_provider = "rule_based"
    if include_ai_feedback:
        ai_feedback, ai_provider = await get_ai_ats_feedback(
            resume_text=resume_text,
            job_description=job_description,
            ats_result=analysis,
        )

    now = datetime.now(timezone.utc).isoformat()
    report_id: str | None = None

    if user is not None:
        db = get_db()
        report_id = uuid4().hex
        doc = {
            "_id": report_id,
            "user_id": user["id"],
            "resume_id": resume_id,
            "source_type": source_type,
            "source_name": source_name,
            "job_description_preview": job_description[:300],
            **analysis,
            "ai_feedback": ai_feedback,
            "ai_provider": ai_provider,
            "created_at": now,
        }
        await db["ats_analyses"].insert_one(doc)
        if resume_id:
            await db["resumes"].update_one(
                {"_id": resume_id, "user_id": user["id"]},
                {"$set": {"last_ats_score": analysis["overall_score"], "updated_at": now}},
            )

    return ATSReportResponse(
        id=report_id,
        source_type=source_type,
        source_name=source_name,
        ai_feedback=ai_feedback,
        ai_provider=ai_provider,
        created_at=now,
        **analysis,
    )


@router.get("/roles")
async def list_supported_roles() -> list[dict]:
    """Return built-in role skill benchmarks for ATS checks without a job description."""
    return [
        {
            "id": role_id,
            "label": profile["label"],
            "core_skills": profile["core_skills"],
            "bonus_skills": profile["bonus_skills"],
        }
        for role_id, profile in ROLE_PROFILES.items()
    ]


@router.post("/analyze-file", response_model=ATSReportResponse)
async def analyze_uploaded_file(
    file: UploadFile = File(...),
    job_description: str = Form(default=""),
    target_role: str = Form(default=""),
    include_ai_feedback: bool = Form(default=True),
    current_user: dict | None = Depends(get_optional_user),
) -> ATSReportResponse:
    """Analyze an uploaded PDF, DOCX, or TXT resume against a job description or target role."""
    content = await file.read()
    try:
        resume_text = extract_text_from_upload(file.filename or "resume.txt", content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return await _run_and_optionally_save(
        resume_text=resume_text,
        job_description=job_description,
        target_role=target_role,
        include_ai_feedback=include_ai_feedback,
        source_type="file",
        source_name=file.filename or "uploaded_resume",
        user=current_user,
    )


@router.post("/analyze-text", response_model=ATSReportResponse)
async def analyze_raw_text(
    payload: ATSTextCheckRequest,
    current_user: dict | None = Depends(get_optional_user),
) -> ATSReportResponse:
    """Analyze raw resume text against an optional job description or target role."""
    return await _run_and_optionally_save(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
        include_ai_feedback=payload.include_ai_feedback,
        source_type="text",
        source_name="Pasted Resume",
        user=current_user,
    )


@router.post("/analyze-resume/{resume_id}", response_model=ATSReportResponse)
async def analyze_builder_resume(
    resume_id: str,
    payload: ATSResumeCheckRequest,
    current_user: dict = Depends(get_current_user),
) -> ATSReportResponse:
    """Run ATS check directly on a saved builder resume and update its last_ats_score."""
    db = get_db()
    doc = await db["resumes"].find_one({"_id": resume_id, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    resume = serialize_doc(doc)  # type: ignore[arg-type]
    resume_text = resume_dict_to_plain_text(resume)  # type: ignore[arg-type]
    if len(resume_text.strip()) < 20:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resume has too little content to run an ATS check.",
        )

    effective_role = payload.target_role or resume.get("target_role", "")  # type: ignore[union-attr]
    return await _run_and_optionally_save(
        resume_text=resume_text,
        job_description=payload.job_description,
        target_role=effective_role,
        include_ai_feedback=payload.include_ai_feedback,
        source_type="builder_resume",
        source_name=resume.get("title", "Builder Resume"),  # type: ignore[union-attr]
        user=current_user,
        resume_id=resume_id,
    )


@router.get("/history", response_model=list[ATSReportResponse])
async def get_ats_history(current_user: dict = Depends(get_current_user)) -> list[ATSReportResponse]:
    """List past ATS scan reports for the authenticated user."""
    db = get_db()
    cursor = db["ats_analyses"].find({"user_id": current_user["id"]}).sort("created_at", -1)
    docs = await cursor.to_list(length=50)
    return [ATSReportResponse(**serialize_doc(d)) for d in docs]  # type: ignore[arg-type]


@router.get("/history/{analysis_id}", response_model=ATSReportResponse)
async def get_ats_history_item(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
) -> ATSReportResponse:
    """Retrieve a specific saved ATS scan report."""
    db = get_db()
    doc = await db["ats_analyses"].find_one({"_id": analysis_id, "user_id": current_user["id"]})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ATS report not found.")
    return ATSReportResponse(**serialize_doc(doc))  # type: ignore[arg-type]


@router.delete("/history/{analysis_id}")
async def delete_ats_history_item(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Delete a saved ATS scan report."""
    db = get_db()
    result = await db["ats_analyses"].delete_one({"_id": analysis_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="ATS report not found.")
    return {"deleted": True, "id": analysis_id}


@router.post("/compare", response_model=ATSCompareResponse)
async def compare_before_after_resumes(payload: ATSCompareRequest) -> ATSCompareResponse:
    """Compare a Before vs After resume draft against the same JD/role to measure ATS uplift."""
    before = analyze_resume(
        resume_text=payload.before_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
    )
    after = analyze_resume(
        resume_text=payload.after_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
    )

    before_matched = set(before["keyword_analysis"]["matched_keywords"])
    after_matched = set(after["keyword_analysis"]["matched_keywords"])
    newly_matched = sorted(after_matched - before_matched)
    still_missing = after["keyword_analysis"]["missing_keywords"]

    before_cats = {c["name"]: c for c in before["score_breakdown"]}
    category_deltas = []
    for cat in after["score_breakdown"]:
        prev = before_cats.get(cat["name"], {"score": 0})
        category_deltas.append(
            {
                "category": cat["name"],
                "before_score": prev["score"],
                "after_score": cat["score"],
                "max_score": cat["max_score"],
                "delta": cat["score"] - prev["score"],
            }
        )

    delta = after["overall_score"] - before["overall_score"]
    if delta > 0:
        summary = f"ATS score improved by +{delta} points ({before['overall_score']} -> {after['overall_score']})."
    elif delta < 0:
        summary = f"ATS score decreased by {delta} points ({before['overall_score']} -> {after['overall_score']})."
    else:
        summary = f"ATS score remained unchanged at {after['overall_score']}."

    return ATSCompareResponse(
        before_score=before["overall_score"],
        after_score=after["overall_score"],
        score_delta=delta,
        before_grade=before["grade"],
        after_grade=after["grade"],
        newly_matched_keywords=newly_matched,
        still_missing_keywords=still_missing,
        category_deltas=category_deltas,
        summary=summary,
    )
