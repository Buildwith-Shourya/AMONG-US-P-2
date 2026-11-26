"""ATS-friendly PDF resume generator supporting classic, modern, and minimal templates."""

from __future__ import annotations

import re
from typing import Any

from fpdf import FPDF


def _clean_text(text: str) -> str:
    """Normalize Unicode punctuation to safe Latin-1 text so built-in PDF fonts never error."""
    if not text:
        return ""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u25aa": "-",
        "\u25e6": "-",
        "\u2026": "...",
        "\u20b9": "INR ",
        "\u20ac": "EUR ",
        "\u00a0": " ",
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    # Break ultra-long unbroken tokens (e.g. long URLs) so multi_cell never fails
    out = re.sub(r"(\S{75})(?=\S)", r"\1 ", out)
    return out.encode("latin-1", errors="replace").decode("latin-1")


_TEMPLATE_STYLES: dict[str, dict[str, Any]] = {
    "classic": {
        "font": "Times",
        "accent": (20, 20, 20),
        "muted": (80, 80, 80),
        "rule": (60, 60, 60),
        "align_header": "C",
        "name_size": 19,
        "margin": 14,
    },
    "modern": {
        "font": "Helvetica",
        "accent": (29, 78, 216),
        "muted": (75, 85, 99),
        "rule": (29, 78, 216),
        "align_header": "L",
        "name_size": 20,
        "margin": 14,
    },
    "minimal": {
        "font": "Helvetica",
        "accent": (17, 24, 39),
        "muted": (100, 116, 139),
        "rule": (203, 213, 225),
        "align_header": "L",
        "name_size": 17,
        "margin": 11,
    },
}


class _ResumePDF(FPDF):
    def __init__(self, style: dict[str, Any]) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.style = style
        margin = style["margin"]
        self.set_margins(margin, margin, margin)
        self.set_auto_page_break(auto=True, margin=margin)
        self.add_page()

    def section_heading(self, title: str) -> None:
        self.ln(2.5)
        font = self.style["font"]
        r, g, b = self.style["accent"]
        self.set_font(font, "B", 10.5)
        self.set_text_color(r, g, b)
        self.cell(0, 5.5, _clean_text(title.upper()), new_x="LMARGIN", new_y="NEXT")
        rr, rg, rb = self.style["rule"]
        self.set_draw_color(rr, rg, rb)
        self.set_line_width(0.35)
        y = self.get_y()
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(1.8)
        self.set_text_color(20, 20, 20)

    def write_bullet(self, text: str) -> None:
        font = self.style["font"]
        self.set_font(font, "", 9.5)
        self.set_text_color(30, 30, 30)
        cleaned = _clean_text(text.strip())
        if not cleaned:
            return
        self.set_x(self.l_margin + 2)
        self.multi_cell(0, 4.6, f"- {cleaned}", new_x="LMARGIN", new_y="NEXT")


def generate_resume_pdf(resume: dict[str, Any], template_override: str | None = None) -> bytes:
    """Render a structured resume dictionary to single-column ATS-friendly PDF bytes."""
    template_id = (template_override or resume.get("template") or "classic").lower()
    style = _TEMPLATE_STYLES.get(template_id, _TEMPLATE_STYLES["classic"])

    pdf = _ResumePDF(style)
    font = style["font"]
    info = resume.get("personal_info") or {}

    # Header
    full_name = _clean_text((info.get("full_name") or resume.get("title") or "Resume").strip())
    pdf.set_font(font, "B", style["name_size"])
    ar, ag, ab = style["accent"]
    pdf.set_text_color(ar, ag, ab)
    pdf.cell(0, 8, full_name, align=style["align_header"], new_x="LMARGIN", new_y="NEXT")

    if info.get("headline"):
        mr, mg, mb = style["muted"]
        pdf.set_font(font, "I", 10)
        pdf.set_text_color(mr, mg, mb)
        pdf.cell(0, 5, _clean_text(info["headline"].strip()), align=style["align_header"], new_x="LMARGIN", new_y="NEXT")

    contact_parts = [
        info.get("email", "").strip(),
        info.get("phone", "").strip(),
        info.get("location", "").strip(),
        info.get("linkedin", "").strip(),
        info.get("github", "").strip(),
        info.get("portfolio", "").strip(),
    ]
    contact_line = " | ".join(_clean_text(p) for p in contact_parts if p)
    if contact_line:
        mr, mg, mb = style["muted"]
        pdf.set_font(font, "", 8.8)
        pdf.set_text_color(mr, mg, mb)
        pdf.multi_cell(0, 4.5, contact_line, align=style["align_header"], new_x="LMARGIN", new_y="NEXT")

    # Summary
    if (resume.get("summary") or "").strip():
        pdf.section_heading("Professional Summary")
        pdf.set_font(font, "", 9.5)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, 4.7, _clean_text(resume["summary"].strip()), new_x="LMARGIN", new_y="NEXT")

    # Skills
    skills = resume.get("skills") or []
    if skills:
        has_any = any(g.get("items") for g in skills)
        if has_any:
            pdf.section_heading("Skills")
            for group in skills:
                items = [_clean_text(i.strip()) for i in (group.get("items") or []) if i.strip()]
                if not items:
                    continue
                cat = _clean_text((group.get("category") or "Technical Skills").strip())
                pdf.set_font(font, "B", 9.5)
                pdf.write(4.7, f"{cat}: ")
                pdf.set_font(font, "", 9.5)
                pdf.multi_cell(0, 4.7, ", ".join(items), new_x="LMARGIN", new_y="NEXT")

    # Experience
    experience = resume.get("experience") or []
    if experience:
        pdf.section_heading("Experience")
        for exp in experience:
            role = _clean_text((exp.get("role") or "").strip())
            company = _clean_text((exp.get("company") or "").strip())
            location = _clean_text((exp.get("location") or "").strip())
            start = _clean_text((exp.get("start_date") or "").strip())
            end = "Present" if exp.get("current") else _clean_text((exp.get("end_date") or "").strip())
            dates = " - ".join(p for p in [start, end] if p)

            left_title = " - ".join(p for p in [role, company] if p) or "Experience"
            right_meta = " | ".join(p for p in [location, dates] if p)

            pdf.set_font(font, "B", 10)
            pdf.set_text_color(20, 20, 20)
            if right_meta:
                pdf.cell(115, 5, left_title, new_x="RIGHT", new_y="TOP")
                mr, mg, mb = style["muted"]
                pdf.set_font(font, "", 9)
                pdf.set_text_color(mr, mg, mb)
                pdf.cell(0, 5, right_meta, align="R", new_x="LMARGIN", new_y="NEXT")
            else:
                pdf.cell(0, 5, left_title, new_x="LMARGIN", new_y="NEXT")

            for bullet in exp.get("bullets") or []:
                pdf.write_bullet(bullet)
            pdf.ln(1)

    # Projects
    projects = resume.get("projects") or []
    if projects:
        pdf.section_heading("Projects")
        for proj in projects:
            p_name = _clean_text((proj.get("name") or "").strip())
            stack = ", ".join(_clean_text(s.strip()) for s in (proj.get("tech_stack") or []) if s.strip())
            link = _clean_text((proj.get("link") or "").strip())
            header = " | ".join(p for p in [p_name, stack] if p)
            if header:
                pdf.set_font(font, "B", 9.8)
                pdf.set_text_color(20, 20, 20)
                pdf.multi_cell(0, 4.8, header, new_x="LMARGIN", new_y="NEXT")
            if link:
                mr, mg, mb = style["muted"]
                pdf.set_font(font, "I", 8.5)
                pdf.set_text_color(mr, mg, mb)
                pdf.multi_cell(0, 4.2, link, new_x="LMARGIN", new_y="NEXT")
            for bullet in proj.get("bullets") or []:
                pdf.write_bullet(bullet)
            pdf.ln(1)

    # Education
    education = resume.get("education") or []
    if education:
        pdf.section_heading("Education")
        for edu in education:
            degree = " in ".join(
                _clean_text(p.strip())
                for p in [edu.get("degree") or "", edu.get("field_of_study") or ""]
                if p.strip()
            )
            inst = _clean_text((edu.get("institution") or "").strip())
            dates = " - ".join(
                _clean_text(p.strip())
                for p in [edu.get("start_date") or "", edu.get("end_date") or ""]
                if p.strip()
            )
            gpa = f"GPA: {_clean_text(edu['gpa'].strip())}" if (edu.get("gpa") or "").strip() else ""
            top = " - ".join(p for p in [inst, degree] if p)
            meta = " | ".join(p for p in [dates, gpa] if p)
            if top:
                pdf.set_font(font, "B", 9.8)
                pdf.set_text_color(20, 20, 20)
                pdf.multi_cell(0, 4.8, top, new_x="LMARGIN", new_y="NEXT")
            if meta:
                mr, mg, mb = style["muted"]
                pdf.set_font(font, "", 9)
                pdf.set_text_color(mr, mg, mb)
                pdf.multi_cell(0, 4.4, meta, new_x="LMARGIN", new_y="NEXT")
            for hl in edu.get("highlights") or []:
                pdf.write_bullet(hl)

    # Certifications
    certs = resume.get("certifications") or []
    if certs:
        pdf.section_heading("Certifications")
        for cert in certs:
            parts = [
                _clean_text((cert.get("name") or "").strip()),
                _clean_text((cert.get("issuer") or "").strip()),
                _clean_text((cert.get("date") or "").strip()),
            ]
            line = " - ".join(p for p in parts if p)
            if line:
                pdf.write_bullet(line)

    # Achievements
    achievements = [a.strip() for a in (resume.get("achievements") or []) if a.strip()]
    if achievements:
        pdf.section_heading("Achievements")
        for ach in achievements:
            pdf.write_bullet(ach)

    # Languages
    languages = [_clean_text(lg.strip()) for lg in (resume.get("languages") or []) if lg.strip()]
    if languages:
        pdf.section_heading("Languages")
        pdf.set_font(font, "", 9.5)
        pdf.set_text_color(30, 30, 30)
        pdf.multi_cell(0, 4.7, ", ".join(languages), new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())
