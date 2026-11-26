"""Resume Builder CRUD, import, duplicate, and PDF/TXT export routes."""

from datetime import datetime, timezone
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status

from app.core.security import get_current_user
from app.db.database import get_db, serialize_doc
from app.models.resume import (
    ResumeCreate,
    ResumeResponse,
    ResumeUpdate,
    ShareToggleRequest,
    ShareToggleResponse,
    TemplateId,
    TemplateInfo,
)
from app.services.parser import extract_text_from_upload, parse_resume_text_to_structured, resume_dict_to_plain_text
from app.services.pdf_generator import generate_resume_pdf

router = APIRouter(prefix="/api/resumes", tags=["Resume Builder"])
public_router = APIRouter(prefix="/api/public/resumes", tags=["Public Resume Sharing"])

_TEMPLATES: list[TemplateInfo] = [
    TemplateInfo(
        id="classic",
        name="Classic ATS (Harvard)",
        description="Traditional single-column layout with crisp horizontal dividers and serif typography.",
        ats_friendly_rating="100% ATS Safe",
        best_for="Software Engineering, Finance, Consulting, New Grads",
    ),
    TemplateInfo(
        id="modern",
        name="Modern Professional",
        description="Clean sans-serif hierarchy with subtle slate-blue accent headers.",
        ats_friendly_rating="100% ATS Safe",
        best_for="Product, Full-Stack, Startup & Tech Roles",
    ),
    TemplateInfo(
        id="minimal",
        name="Minimal One-Page",
        description="Compact high-density typography optimized to fit rich experience onto one page.",
        ats_friendly_rating="100% ATS Safe",
        best_for="Experienced Engineers, Internships, Hackathon Submissions",
    ),
]


def _safe_filename(title: str, ext: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", title.strip()).strip("_") or "resume"
    return f"{slug[:60]}.{ext}"


async def _get_owned_resume(resume_id: str, user_id: str) -> dict:
    db = get_db()
    doc = await db["resumes"].find_one({"_id": resume_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return serialize_doc(doc)  # type: ignore[return-value]


@router.get("/templates", response_model=list[TemplateInfo])
async def list_templates() -> list[TemplateInfo]:
    """List available ATS-friendly resume templates."""
    return _TEMPLATES


@router.post("/import", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def import_resume_file(
    file: UploadFile = File(...),
    title: str = Query(default="", max_length=150),
    current_user: dict = Depends(get_current_user),
) -> ResumeResponse:
    """Parse an uploaded PDF, DOCX, or TXT resume into an editable builder draft."""
    content = await file.read()
    try:
        text = extract_text_from_upload(file.filename or "resume.txt", content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    inferred_title = title.strip() or (file.filename.rsplit(".", 1)[0] if file.filename and "." in file.filename else "Imported Resume")
    parsed_data = parse_resume_text_to_structured(text, title=inferred_title[:150])
    validated = ResumeCreate(**parsed_data)

    now = datetime.now(timezone.utc).isoformat()
    resume_id = uuid4().hex
    doc = {
        "_id": resume_id,
        "user_id": current_user["id"],
        **validated.model_dump(),
        "last_ats_score": None,
        "created_at": now,
        "updated_at": now,
    }
    db = get_db()
    await db["resumes"].insert_one(doc)
    return ResumeResponse(**serialize_doc(doc))  # type: ignore[arg-type]


@router.post("", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def create_resume(
    payload: ResumeCreate,
    current_user: dict = Depends(get_current_user),
) -> ResumeResponse:
    """Create a new structured resume."""
    now = datetime.now(timezone.utc).isoformat()
    resume_id = uuid4().hex
    doc = {
        "_id": resume_id,
        "user_id": current_user["id"],
        **payload.model_dump(),
        "last_ats_score": None,
        "created_at": now,
        "updated_at": now,
    }
    db = get_db()
    await db["resumes"].insert_one(doc)
    return ResumeResponse(**serialize_doc(doc))  # type: ignore[arg-type]


@router.get("", response_model=list[ResumeResponse])
async def list_resumes(current_user: dict = Depends(get_current_user)) -> list[ResumeResponse]:
    """List all resumes owned by the authenticated user."""
    db = get_db()
    cursor = db["resumes"].find({"user_id": current_user["id"]}).sort("updated_at", -1)
    docs = await cursor.to_list(length=100)
    return [ResumeResponse(**serialize_doc(doc)) for doc in docs]  # type: ignore[arg-type]


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
) -> ResumeResponse:
    """Fetch a single resume by ID."""
    doc = await _get_owned_resume(resume_id, current_user["id"])
    return ResumeResponse(**doc)


@router.put("/{resume_id}", response_model=ResumeResponse)
async def update_resume(
    resume_id: str,
    payload: ResumeUpdate,
    current_user: dict = Depends(get_current_user),
) -> ResumeResponse:
    """Update fields on an existing resume."""
    await _get_owned_resume(resume_id, current_user["id"])
    updates = payload.model_dump(exclude_unset=True)
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    db = get_db()
    await db["resumes"].update_one(
        {"_id": resume_id, "user_id": current_user["id"]},
        {"$set": updates},
    )
    updated = await _get_owned_resume(resume_id, current_user["id"])
    return ResumeResponse(**updated)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
async def delete_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
) -> dict:
    """Delete a resume."""
    db = get_db()
    result = await db["resumes"].delete_one({"_id": resume_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return {"deleted": True, "id": resume_id}


@router.post("/{resume_id}/duplicate", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def duplicate_resume(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
) -> ResumeResponse:
    """Clone an existing resume."""
    existing = await _get_owned_resume(resume_id, current_user["id"])
    now = datetime.now(timezone.utc).isoformat()
    new_id = uuid4().hex
    clone = dict(existing)
    clone.pop("id", None)
    clone["_id"] = new_id
    clone["title"] = f"{existing['title']} (Copy)"[:150]
    clone["last_ats_score"] = None
    clone["created_at"] = now
    clone["updated_at"] = now

    db = get_db()
    await db["resumes"].insert_one(clone)
    return ResumeResponse(**serialize_doc(clone))  # type: ignore[arg-type]


@router.get("/{resume_id}/export/pdf")
async def export_resume_pdf(
    resume_id: str,
    template: TemplateId | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
) -> Response:
    """Export the resume as an ATS-friendly PDF file."""
    resume = await _get_owned_resume(resume_id, current_user["id"])
    pdf_bytes = generate_resume_pdf(resume, template_override=template)
    filename = _safe_filename(resume.get("title", "resume"), "pdf")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{resume_id}/export/txt")
async def export_resume_txt(
    resume_id: str,
    current_user: dict = Depends(get_current_user),
) -> Response:
    """Export the resume as plain text (ATS parser preview)."""
    resume = await _get_owned_resume(resume_id, current_user["id"])
    plain_text = resume_dict_to_plain_text(resume)
    filename = _safe_filename(resume.get("title", "resume"), "txt")
    return Response(
        content=plain_text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{resume_id}/share", response_model=ShareToggleResponse)
async def toggle_resume_share(
    resume_id: str,
    payload: ShareToggleRequest,
    current_user: dict = Depends(get_current_user),
) -> ShareToggleResponse:
    """Enable or disable public sharing link for a resume."""
    resume = await _get_owned_resume(resume_id, current_user["id"])
    share_slug = resume.get("share_slug")
    if payload.is_public and not share_slug:
        base_slug = re.sub(r"[^a-z0-9]+", "-", (resume.get("title") or "resume").lower()).strip("-")[:24] or "resume"
        share_slug = f"{base_slug}-{uuid4().hex[:8]}"

    now = datetime.now(timezone.utc).isoformat()
    db = get_db()
    await db["resumes"].update_one(
        {"_id": resume_id, "user_id": current_user["id"]},
        {"$set": {"is_public": payload.is_public, "share_slug": share_slug, "updated_at": now}},
    )

    public_url = f"/api/public/resumes/{share_slug}" if payload.is_public and share_slug else None
    pdf_url = f"/api/public/resumes/{share_slug}/pdf" if payload.is_public and share_slug else None
    return ShareToggleResponse(
        resume_id=resume_id,
        is_public=payload.is_public,
        share_slug=share_slug,
        public_url=public_url,
        pdf_url=pdf_url,
    )


@public_router.get("/{share_slug}", response_model=ResumeResponse)
async def get_public_shared_resume(share_slug: str) -> ResumeResponse:
    """View a publicly shared resume by its share_slug."""
    db = get_db()
    doc = await db["resumes"].find_one({"share_slug": share_slug, "is_public": True})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shared resume not found.")
    return ResumeResponse(**serialize_doc(doc))  # type: ignore[arg-type]


@public_router.get("/{share_slug}/pdf")
async def export_public_shared_resume_pdf(
    share_slug: str,
    template: TemplateId | None = Query(default=None),
) -> Response:
    """Download PDF of a publicly shared resume."""
    db = get_db()
    doc = await db["resumes"].find_one({"share_slug": share_slug, "is_public": True})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shared resume not found.")
    resume = serialize_doc(doc)  # type: ignore[arg-type]
    pdf_bytes = generate_resume_pdf(resume, template_override=template)  # type: ignore[arg-type]
    filename = _safe_filename(resume.get("title", "resume"), "pdf")  # type: ignore[union-attr]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
