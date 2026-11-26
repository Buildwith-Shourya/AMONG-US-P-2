"""AI assistant routes for bullets, summary, JD tailoring, cover letter, and interview prep."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_optional_user
from app.db.database import get_db, serialize_doc
from app.models.ats import (
    CoverLetterRequest,
    CoverLetterResponse,
    EnhanceBulletsRequest,
    EnhanceBulletsResponse,
    GenerateSummaryRequest,
    GenerateSummaryResponse,
    InterviewPrepRequest,
    InterviewPrepResponse,
    TailorRequest,
    TailorResponse,
)
from app.services.ai_service import (
    enhance_bullets,
    generate_cover_letter,
    generate_interview_questions,
    generate_summary,
    generate_tailor_suggestions,
)
from app.services.ats_engine import analyze_resume
from app.services.parser import resume_dict_to_plain_text

router = APIRouter(prefix="/api/ai", tags=["AI Resume Assistant"])


@router.post("/enhance-bullets", response_model=EnhanceBulletsResponse)
async def enhance_resume_bullets(payload: EnhanceBulletsRequest) -> EnhanceBulletsResponse:
    """Rewrite weak bullet points into high-impact, quantified ATS bullets."""
    enhanced, provider = await enhance_bullets(
        bullets=payload.bullets,
        role=payload.role,
        job_description=payload.job_description,
    )
    return EnhanceBulletsResponse(enhanced=enhanced, provider_used=provider)


@router.post("/generate-summary", response_model=GenerateSummaryResponse)
async def generate_resume_summary(payload: GenerateSummaryRequest) -> GenerateSummaryResponse:
    """Generate an ATS-tailored professional summary and alternatives."""
    result, provider = await generate_summary(
        target_role=payload.target_role,
        skills=payload.skills,
        experience_years=payload.experience_years,
        highlights=payload.highlights,
        job_description=payload.job_description,
    )
    return GenerateSummaryResponse(
        summary=result["summary"],
        alternatives=result.get("alternatives", []),
        provider_used=provider,
    )


@router.post("/tailor-suggestions", response_model=TailorResponse)
async def tailor_resume_to_jd(payload: TailorRequest) -> TailorResponse:
    """Compare a resume to a job description and suggest targeted tailoring edits."""
    ats_result = analyze_resume(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
    )
    tailored, provider = await generate_tailor_suggestions(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        ats_result=ats_result,
    )
    return TailorResponse(**tailored, provider_used=provider)


@router.post("/generate-cover-letter", response_model=CoverLetterResponse)
async def create_cover_letter(
    payload: CoverLetterRequest,
    current_user: dict | None = Depends(get_optional_user),
) -> CoverLetterResponse:
    """Generate a tailored cover letter from resume_text or an authenticated saved resume_id."""
    resume_text = payload.resume_text.strip()
    if payload.resume_id:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required to load a saved resume_id.",
            )
        db = get_db()
        doc = await db["resumes"].find_one({"_id": payload.resume_id, "user_id": current_user["id"]})
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        resume_text = resume_dict_to_plain_text(serialize_doc(doc))  # type: ignore[arg-type]

    if len(resume_text) < 30:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide resume_text (at least 30 characters) or a valid resume_id.",
        )

    result, provider = await generate_cover_letter(
        resume_text=resume_text,
        job_description=payload.job_description,
        company_name=payload.company_name,
        role_title=payload.role_title,
        tone=payload.tone,
    )
    return CoverLetterResponse(**result, provider_used=provider)


@router.post("/interview-questions", response_model=InterviewPrepResponse)
async def create_interview_questions(payload: InterviewPrepRequest) -> InterviewPrepResponse:
    """Generate tailored technical, behavioral, and resume deep-dive interview questions."""
    ats_result = analyze_resume(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
    )
    result, provider = await generate_interview_questions(
        resume_text=payload.resume_text,
        job_description=payload.job_description,
        target_role=payload.target_role,
        num_questions=payload.num_questions,
        ats_result=ats_result,
    )
    return InterviewPrepResponse(**result, provider_used=provider)
