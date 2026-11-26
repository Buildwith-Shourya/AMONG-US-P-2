"""Resume parsing (PDF, DOCX, TXT) and structured <-> plain text conversion."""

from __future__ import annotations

import io
import re
from typing import Any

from docx import Document
from pypdf import PdfReader

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,4}\)?[\s\-.]?)\d{3,4}[\s\-.]?\d{4}")
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", re.IGNORECASE)
_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s,;|]+", re.IGNORECASE)

_SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "about", "about me", "objective", "career objective"},
    "experience": {"experience", "work experience", "professional experience", "employment", "employment history", "internships"},
    "education": {"education", "academic background", "academics", "qualifications"},
    "projects": {"projects", "personal projects", "key projects", "academic projects"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack"},
    "certifications": {"certifications", "certificates", "licenses", "licenses & certifications"},
    "achievements": {"achievements", "awards", "honors", "accomplishments"},
    "languages": {"languages"},
}


def extract_text_from_upload(filename: str, content: bytes) -> str:
    """Extract clean plain text from an uploaded PDF, DOCX, or TXT file."""
    if not content:
        raise ValueError("Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds maximum allowed size of 5 MB.")

    ext = (filename.rsplit(".", 1)[-1].lower() if "." in filename else "").strip()

    if ext == "pdf":
        try:
            reader = PdfReader(io.BytesIO(content))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n\n".join(p for p in pages if p)
        except Exception as exc:
            raise ValueError(f"Could not read PDF file: {exc}") from exc
        if not text.strip():
            raise ValueError("No extractable text found in PDF (it may be an image-only scan).")
        return text.strip()

    if ext == "docx":
        try:
            doc = Document(io.BytesIO(content))
            parts: list[str] = []
            for para in doc.paragraphs:
                if para.text.strip():
                    parts.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        parts.append(row_text)
            text = "\n".join(parts)
        except Exception as exc:
            raise ValueError(f"Could not read DOCX file: {exc}") from exc
        if not text.strip():
            raise ValueError("Uploaded DOCX file contains no readable text.")
        return text.strip()

    if ext == "txt":
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("latin-1", errors="ignore")
        if not text.strip():
            raise ValueError("Uploaded TXT file is empty.")
        return text.strip()

    raise ValueError("Unsupported file format. Please upload a .pdf, .docx, or .txt file.")


def _detect_section(line: str) -> str | None:
    normalized = re.sub(r"[:\-–—|_#*]+", "", line).strip().lower()
    if not normalized or len(normalized.split()) > 4:
        return None
    for section, aliases in _SECTION_HEADERS.items():
        if normalized in aliases:
            return section
    return None


def _is_bullet(line: str) -> bool:
    return bool(re.match(r"^\s*(?:[-*•▪◦‣]|\d+[.)])\s+", line))


def _strip_bullet(line: str) -> str:
    return re.sub(r"^\s*(?:[-*•▪◦‣]|\d+[.)])\s+", "", line).strip()


def parse_resume_text_to_structured(text: str, title: str = "Imported Resume") -> dict[str, Any]:
    """Heuristically convert plain resume text into a ResumeCreate-compatible dict."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    email_match = _EMAIL_RE.search(text)
    phone_match = _PHONE_RE.search(text)
    linkedin_match = _LINKEDIN_RE.search(text)
    github_match = _GITHUB_RE.search(text)

    linkedin = linkedin_match.group(0) if linkedin_match else ""
    github = github_match.group(0) if github_match else ""
    portfolio = ""
    for url in _URL_RE.findall(text):
        low = url.lower()
        if "linkedin.com" not in low and "github.com" not in low:
            portfolio = url
            break

    full_name = ""
    for ln in lines[:5]:
        if _EMAIL_RE.search(ln) or _PHONE_RE.search(ln) or "http" in ln.lower():
            continue
        if _detect_section(ln):
            continue
        if 1 <= len(ln.split()) <= 5 and len(ln) <= 60:
            full_name = ln
            break

    sections: dict[str, list[str]] = {k: [] for k in _SECTION_HEADERS}
    current_section: str | None = None
    for ln in lines:
        detected = _detect_section(ln)
        if detected:
            current_section = detected
            continue
        if current_section:
            sections[current_section].append(ln)

    summary = " ".join(sections["summary"])

    # Parse skills into one or more categories
    skills: list[dict[str, Any]] = []
    for ln in sections["skills"]:
        if ":" in ln:
            cat, rest = ln.split(":", 1)
            items = [s.strip() for s in re.split(r"[,|•;/]", rest) if s.strip()]
            if items:
                skills.append({"category": cat.strip()[:60], "items": items})
        else:
            items = [s.strip() for s in re.split(r"[,|•;/]", _strip_bullet(ln)) if s.strip()]
            if items:
                skills.append({"category": "Technical Skills", "items": items})

    # Parse experience blocks heuristically
    experience: list[dict[str, Any]] = []
    if sections["experience"]:
        curr_exp: dict[str, Any] | None = None
        for ln in sections["experience"]:
            if _is_bullet(ln):
                if curr_exp is None:
                    curr_exp = {
                        "company": "Experience",
                        "role": "",
                        "location": "",
                        "start_date": "",
                        "end_date": "",
                        "current": False,
                        "bullets": [],
                    }
                curr_exp["bullets"].append(_strip_bullet(ln))
            else:
                if curr_exp and (curr_exp["company"] or curr_exp["role"] or curr_exp["bullets"]):
                    experience.append(curr_exp)
                parts = [p.strip() for p in re.split(r"\s+[|\-–—]\s+|@", ln) if p.strip()]
                role = parts[0] if parts else ln
                company = parts[1] if len(parts) > 1 else ""
                date_part = parts[2] if len(parts) > 2 else ""
                curr_exp = {
                    "company": company,
                    "role": role,
                    "location": "",
                    "start_date": date_part,
                    "end_date": "",
                    "current": "present" in ln.lower(),
                    "bullets": [],
                }
        if curr_exp and (curr_exp["company"] or curr_exp["role"] or curr_exp["bullets"]):
            experience.append(curr_exp)

    # Parse projects heuristically
    projects: list[dict[str, Any]] = []
    if sections["projects"]:
        curr_proj: dict[str, Any] | None = None
        for ln in sections["projects"]:
            if _is_bullet(ln):
                if curr_proj is None:
                    curr_proj = {"name": "Project", "tech_stack": [], "link": "", "start_date": "", "end_date": "", "bullets": []}
                curr_proj["bullets"].append(_strip_bullet(ln))
            else:
                if curr_proj and (curr_proj["name"] or curr_proj["bullets"]):
                    projects.append(curr_proj)
                if "|" in ln:
                    name, stack = ln.split("|", 1)
                    tech_stack = [t.strip() for t in stack.split(",") if t.strip()]
                else:
                    name, tech_stack = ln, []
                curr_proj = {
                    "name": name.strip()[:100],
                    "tech_stack": tech_stack,
                    "link": "",
                    "start_date": "",
                    "end_date": "",
                    "bullets": [],
                }
        if curr_proj and (curr_proj["name"] or curr_proj["bullets"]):
            projects.append(curr_proj)

    # Parse education
    education: list[dict[str, Any]] = []
    for ln in sections["education"]:
        if _is_bullet(ln) and education:
            education[-1]["highlights"].append(_strip_bullet(ln))
        else:
            parts = [p.strip() for p in re.split(r"\s+[|\-–—]\s+", ln) if p.strip()]
            education.append(
                {
                    "institution": parts[0] if parts else ln,
                    "degree": parts[1] if len(parts) > 1 else "",
                    "field_of_study": "",
                    "location": "",
                    "start_date": "",
                    "end_date": parts[2] if len(parts) > 2 else "",
                    "gpa": "",
                    "highlights": [],
                }
            )

    certifications = [
        {"name": _strip_bullet(ln), "issuer": "", "date": "", "link": ""}
        for ln in sections["certifications"]
    ]
    achievements = [_strip_bullet(ln) for ln in sections["achievements"]]
    languages = [
        lang.strip()
        for ln in sections["languages"]
        for lang in re.split(r"[,|•]", _strip_bullet(ln))
        if lang.strip()
    ]

    return {
        "title": title,
        "template": "classic",
        "target_role": "",
        "personal_info": {
            "full_name": full_name,
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0).strip() if phone_match else "",
            "location": "",
            "linkedin": linkedin,
            "github": github,
            "portfolio": portfolio,
            "headline": "",
        },
        "summary": summary,
        "experience": experience,
        "education": education,
        "projects": projects,
        "skills": skills,
        "certifications": certifications,
        "achievements": achievements,
        "languages": languages,
    }


def resume_dict_to_plain_text(resume: dict[str, Any]) -> str:
    """Render a structured resume dictionary into clean ATS-friendly plain text."""
    lines: list[str] = []
    info = resume.get("personal_info") or {}

    name = (info.get("full_name") or "").strip()
    if name:
        lines.append(name.upper())
    if info.get("headline"):
        lines.append(info["headline"].strip())

    contact_parts = [
        info.get("email", "").strip(),
        info.get("phone", "").strip(),
        info.get("location", "").strip(),
        info.get("linkedin", "").strip(),
        info.get("github", "").strip(),
        info.get("portfolio", "").strip(),
    ]
    contact_parts = [p for p in contact_parts if p]
    if contact_parts:
        lines.append(" | ".join(contact_parts))

    if resume.get("summary"):
        lines.append("")
        lines.append("SUMMARY")
        lines.append(resume["summary"].strip())

    skills = resume.get("skills") or []
    if skills:
        lines.append("")
        lines.append("SKILLS")
        for group in skills:
            items = [i.strip() for i in (group.get("items") or []) if i.strip()]
            if items:
                cat = (group.get("category") or "Technical Skills").strip()
                lines.append(f"{cat}: {', '.join(items)}")

    experience = resume.get("experience") or []
    if experience:
        lines.append("")
        lines.append("EXPERIENCE")
        for exp in experience:
            role = (exp.get("role") or "").strip()
            company = (exp.get("company") or "").strip()
            location = (exp.get("location") or "").strip()
            start = (exp.get("start_date") or "").strip()
            end = "Present" if exp.get("current") else (exp.get("end_date") or "").strip()
            date_range = " - ".join(p for p in [start, end] if p)
            header = " | ".join(p for p in [role, company, location, date_range] if p)
            if header:
                lines.append(header)
            for bullet in exp.get("bullets") or []:
                if bullet.strip():
                    lines.append(f"- {bullet.strip()}")

    projects = resume.get("projects") or []
    if projects:
        lines.append("")
        lines.append("PROJECTS")
        for proj in projects:
            name_p = (proj.get("name") or "").strip()
            stack = ", ".join(s.strip() for s in (proj.get("tech_stack") or []) if s.strip())
            link = (proj.get("link") or "").strip()
            header = " | ".join(p for p in [name_p, stack, link] if p)
            if header:
                lines.append(header)
            for bullet in proj.get("bullets") or []:
                if bullet.strip():
                    lines.append(f"- {bullet.strip()}")

    education = resume.get("education") or []
    if education:
        lines.append("")
        lines.append("EDUCATION")
        for edu in education:
            degree = " ".join(p for p in [edu.get("degree", "").strip(), edu.get("field_of_study", "").strip()] if p)
            inst = (edu.get("institution") or "").strip()
            dates = " - ".join(p for p in [(edu.get("start_date") or "").strip(), (edu.get("end_date") or "").strip()] if p)
            gpa = f"GPA: {edu['gpa'].strip()}" if (edu.get("gpa") or "").strip() else ""
            header = " | ".join(p for p in [degree, inst, dates, gpa] if p)
            if header:
                lines.append(header)
            for hl in edu.get("highlights") or []:
                if hl.strip():
                    lines.append(f"- {hl.strip()}")

    certs = resume.get("certifications") or []
    if certs:
        lines.append("")
        lines.append("CERTIFICATIONS")
        for cert in certs:
            parts = [
                (cert.get("name") or "").strip(),
                (cert.get("issuer") or "").strip(),
                (cert.get("date") or "").strip(),
            ]
            line = " - ".join(p for p in parts if p)
            if line:
                lines.append(f"- {line}")

    achievements = [a.strip() for a in (resume.get("achievements") or []) if a.strip()]
    if achievements:
        lines.append("")
        lines.append("ACHIEVEMENTS")
        for ach in achievements:
            lines.append(f"- {ach}")

    languages = [lg.strip() for lg in (resume.get("languages") or []) if lg.strip()]
    if languages:
        lines.append("")
        lines.append("LANGUAGES")
        lines.append(", ".join(languages))

    return "\n".join(lines).strip()
