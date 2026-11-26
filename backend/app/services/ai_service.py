"""Hybrid AI service (Gemini / OpenAI REST with deterministic fallback)."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.core.config import settings
from app.services.ats_engine import WEAK_PHRASES, extract_skills

logger = logging.getLogger(__name__)


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


async def _call_gemini(prompt: str) -> dict[str, Any] | None:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "responseMimeType": "application/json",
        },
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(_strip_json_fences(text))
    except Exception as exc:
        logger.warning("Gemini request failed, falling back to rule-based AI: %s", exc)
        return None


async def _call_openai(prompt: str) -> dict[str, Any] | None:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.OPENAI_MODEL,
        "temperature": 0.4,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You are an expert technical recruiter and ATS resume coach. Return valid JSON only."},
            {"role": "user", "content": prompt},
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return json.loads(_strip_json_fences(text))
    except Exception as exc:
        logger.warning("OpenAI request failed, falling back to rule-based AI: %s", exc)
        return None


async def _run_llm_json(prompt: str) -> tuple[dict[str, Any] | None, str]:
    provider = settings.active_ai_provider
    if provider == "gemini":
        result = await _call_gemini(prompt)
        if result is not None:
            return result, "gemini"
    elif provider == "openai":
        result = await _call_openai(prompt)
        if result is not None:
            return result, "openai"
    return None, "rule_based"


async def get_ai_ats_feedback(
    resume_text: str,
    job_description: str,
    ats_result: dict[str, Any],
) -> tuple[dict[str, Any], str]:
    """Generate qualitative recruiter feedback on top of deterministic ATS metrics."""
    if settings.active_ai_provider != "rule_based":
        prompt = (
            "Analyze this resume and ATS scoring summary. Return JSON with keys: "
            "'executive_summary' (string), 'top_strengths' (list of 3 strings), "
            "'critical_gaps' (list of 3 strings), 'quick_wins' (list of 3 strings).\n\n"
            f"ATS Score: {ats_result['overall_score']}/100\n"
            f"Matched Keywords: {ats_result['keyword_analysis']['matched_keywords'][:15]}\n"
            f"Missing Keywords: {ats_result['keyword_analysis']['missing_keywords'][:15]}\n"
            f"Job Description:\n{job_description[:2000]}\n\n"
            f"Resume:\n{resume_text[:3500]}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data:
            return llm_data, provider

    # Deterministic fallback feedback
    kw = ats_result["keyword_analysis"]
    impact = ats_result["impact_analysis"]
    matched = kw["matched_keywords"][:5]
    missing = kw["missing_keywords"][:5]

    strengths = []
    if matched:
        strengths.append(f"Demonstrates relevant capabilities in {', '.join(matched)}.")
    if impact["strong_verbs_found"]:
        strengths.append(f"Uses strong action verbs such as {', '.join(impact['strong_verbs_found'][:4])}.")
    if impact["quantified_bullets_count"] > 0:
        strengths.append(f"Includes {impact['quantified_bullets_count']} quantified bullet points showing measurable impact.")
    if not strengths:
        strengths.append("Clear plain-text readability suitable for automated ATS parsers.")

    gaps = []
    if missing:
        gaps.append(f"Missing target keywords: {', '.join(missing)}.")
    if impact["quantification_rate"] < 40:
        gaps.append("Low metric density — quantify outcomes with %, $, latency, or user volume.")
    if impact["weak_phrases_found"]:
        gaps.append(f"Contains passive phrases ({', '.join(impact['weak_phrases_found'][:3])}).")
    if not gaps:
        gaps.append("No major structural gaps; fine-tune bullet phrasing for the specific JD.")

    quick_wins = [rec["suggestion"] for rec in ats_result.get("recommendations", [])[:3]]
    if not quick_wins:
        quick_wins = ["Tailor your top 2-line summary directly to the target role."]

    return {
        "executive_summary": ats_result["summary_verdict"],
        "top_strengths": strengths[:3],
        "critical_gaps": gaps[:3],
        "quick_wins": quick_wins,
    }, "rule_based"


def _rule_based_rewrite_bullet(bullet: str, role: str = "") -> dict[str, str]:
    original = bullet.strip().lstrip("-*• ").strip()
    rewritten = original

    replacements = [
        (r"^responsible for\s+", "Spearheaded "),
        (r"^worked on\s+", "Engineered and delivered "),
        (r"^helped with\s+", "Collaborated to execute "),
        (r"^assisted with\s+", "Supported and streamlined "),
        (r"^assisted in\s+", "Contributed to optimizing "),
        (r"^duties included\s+", "Executed "),
        (r"^tasked with\s+", "Delivered "),
        (r"^handled\s+", "Managed and scaled "),
    ]
    replaced = False
    for pattern, repl in replacements:
        if re.match(pattern, rewritten, flags=re.IGNORECASE):
            rewritten = re.sub(pattern, repl, rewritten, count=1, flags=re.IGNORECASE)
            replaced = True
            break

    if not replaced and rewritten:
        rewritten = rewritten[0].upper() + rewritten[1:]

    has_metric = bool(re.search(r"\d+%|\$\d+|\b\d+[xX]\b|\b\d+\+?\b", rewritten))
    if not has_metric:
        rewritten = rewritten.rstrip(".") + ", improving reliability and reducing processing time by [X]%."

    tip = (
        "Replaced passive phrase and added measurable outcome placeholder."
        if replaced or not has_metric
        else "Already strong; ensure metrics align with target role."
    )
    if role:
        tip += f" Tailored for {role}."

    return {"original": original, "improved": rewritten, "tip": tip}


async def enhance_bullets(
    bullets: list[str],
    role: str = "",
    job_description: str = "",
) -> tuple[list[dict[str, str]], str]:
    """Rewrite weak resume bullets into high-impact XYZ-style ATS bullets."""
    if settings.active_ai_provider != "rule_based":
        prompt = (
            "Rewrite each resume bullet using strong action verbs and measurable impact (XYZ format). "
            "Return JSON with key 'enhanced' containing a list of objects with keys "
            "'original', 'improved', and 'tip'.\n\n"
            f"Target Role: {role}\n"
            f"Job Description: {job_description[:1500]}\n"
            f"Bullets:\n{json.dumps(bullets)}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data and isinstance(llm_data.get("enhanced"), list):
            return llm_data["enhanced"], provider

    return [_rule_based_rewrite_bullet(b, role) for b in bullets], "rule_based"


async def generate_summary(
    target_role: str,
    skills: list[str],
    experience_years: float = 0,
    highlights: list[str] | None = None,
    job_description: str = "",
) -> tuple[dict[str, Any], str]:
    """Generate a tailored ATS-friendly professional summary and alternatives."""
    highlights = highlights or []
    if settings.active_ai_provider != "rule_based":
        prompt = (
            "Write an ATS-optimized 2-3 sentence professional resume summary and 2 concise alternatives. "
            "Return JSON with keys 'summary' (string) and 'alternatives' (list of 2 strings).\n\n"
            f"Target Role: {target_role}\n"
            f"Experience Years: {experience_years}\n"
            f"Skills: {skills}\n"
            f"Highlights: {highlights}\n"
            f"Job Description: {job_description[:1500]}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data and isinstance(llm_data.get("summary"), str):
            return {
                "summary": llm_data["summary"],
                "alternatives": llm_data.get("alternatives", []),
            }, provider

    skills_str = ", ".join(skills[:6]) if skills else "modern software engineering practices"
    exp_phrase = (
        f"{int(experience_years) if experience_years.is_integer() else experience_years}+ years of experience"
        if experience_years > 0
        else "hands-on project and engineering experience"
    )
    hl_phrase = f" Proven track record in {highlights[0].rstrip('.')}." if highlights else ""

    primary = (
        f"Results-focused {target_role} with {exp_phrase} building scalable, production-grade applications "
        f"using {skills_str}.{hl_phrase} Focused on clean architecture, performance optimization, and measurable user impact."
    )
    alt_1 = (
        f"{target_role} specializing in {skills_str}, combining {exp_phrase} with strong problem-solving "
        f"and end-to-end delivery across fast-paced product teams."
    )
    alt_2 = (
        f"Detail-driven {target_role} experienced in {skills_str}. Committed to shipping reliable, "
        f"well-tested solutions that accelerate business and engineering velocity."
    )
    return {"summary": primary, "alternatives": [alt_1, alt_2]}, "rule_based"


async def generate_tailor_suggestions(
    resume_text: str,
    job_description: str,
    ats_result: dict[str, Any],
) -> tuple[dict[str, Any], str]:
    """Produce actionable tailoring recommendations comparing resume text to a JD."""
    kw = ats_result["keyword_analysis"]
    missing = kw["missing_keywords"]
    match_pct = kw["match_percentage"]

    if settings.active_ai_provider != "rule_based":
        prompt = (
            "Compare this resume against the job description and return JSON with keys: "
            "'suggested_additions' (list of 4 concrete bullet/skill phrasing ideas), "
            "'rewritten_summary_hint' (string), 'priority_actions' (list of 4 short action steps).\n\n"
            f"Missing Keywords: {missing[:15]}\n"
            f"Job Description:\n{job_description[:2000]}\n\n"
            f"Resume:\n{resume_text[:3000]}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data and isinstance(llm_data.get("priority_actions"), list):
            return {
                "match_score": match_pct,
                "missing_skills": missing,
                "suggested_additions": llm_data.get("suggested_additions", []),
                "rewritten_summary_hint": llm_data.get("rewritten_summary_hint", ""),
                "priority_actions": llm_data.get("priority_actions", []),
            }, provider

    jd_skills = sorted(extract_skills(job_description))
    additions = [
        f"Add '{skill}' to your Skills section and reference a project or task where you applied it."
        for skill in missing[:4]
    ]
    if not additions:
        additions = ["Quantify top 3 bullets with percentage improvements or scale numbers matching the JD."]

    actions = [rec["suggestion"] for rec in ats_result.get("recommendations", [])[:4]]
    if not actions:
        actions = ["Highlight your strongest matched skills in the top third of page 1."]

    hint = (
        f"Lead your summary with top JD requirements ({', '.join(jd_skills[:5]) or 'core domain skills'}) "
        f"and mirror the exact terminology used in the job posting."
    )

    return {
        "match_score": match_pct,
        "missing_skills": missing,
        "suggested_additions": additions,
        "rewritten_summary_hint": hint,
        "priority_actions": actions,
    }, "rule_based"


def _infer_candidate_name(resume_text: str) -> str:
    for line in resume_text.splitlines():
        cleaned = line.strip()
        if not cleaned or "@" in cleaned or "http" in cleaned.lower():
            continue
        if 1 <= len(cleaned.split()) <= 4 and len(cleaned) <= 50:
            return cleaned.title() if cleaned.isupper() else cleaned
    return "Candidate"


async def generate_cover_letter(
    resume_text: str,
    job_description: str,
    company_name: str = "",
    role_title: str = "",
    tone: str = "professional",
) -> tuple[dict[str, Any], str]:
    """Generate a tailored cover letter from resume text and job description."""
    resume_skills = sorted(extract_skills(resume_text))
    jd_skills = sorted(extract_skills(job_description))
    overlap = [s for s in jd_skills if s in set(resume_skills)] or resume_skills[:6]

    if settings.active_ai_provider != "rule_based":
        prompt = (
            "Write a tailored, ATS-friendly cover letter in JSON with keys: "
            "'subject_line' (string), 'cover_letter' (string, 3-4 concise paragraphs), "
            "'highlighted_skills' (list of 4-6 strings).\n\n"
            f"Company: {company_name or 'Hiring Team'}\n"
            f"Role: {role_title or 'Target Role'}\n"
            f"Tone: {tone}\n"
            f"Job Description:\n{job_description[:2000]}\n\n"
            f"Resume:\n{resume_text[:3000]}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data and isinstance(llm_data.get("cover_letter"), str):
            return {
                "subject_line": llm_data.get("subject_line", f"Application for {role_title or 'Role'}"),
                "cover_letter": llm_data["cover_letter"],
                "highlighted_skills": llm_data.get("highlighted_skills", overlap[:6]),
            }, provider

    candidate_name = _infer_candidate_name(resume_text)
    target_role = role_title.strip() or "the open role"
    target_company = company_name.strip() or "your team"
    skills_phrase = ", ".join(overlap[:5]) if overlap else "modern software development and problem-solving"

    opener_by_tone = {
        "enthusiastic": f"I am excited to apply for the {target_role} position at {target_company}.",
        "concise": f"I am writing to express my interest in the {target_role} opportunity at {target_company}.",
        "professional": f"I am pleased to submit my application for the {target_role} role at {target_company}.",
    }
    opener = opener_by_tone.get(tone, opener_by_tone["professional"])

    if tone == "concise":
        body = (
            f"Dear Hiring Manager,\n\n"
            f"{opener} With hands-on experience in {skills_phrase}, I have built and shipped reliable systems "
            f"focused on clean architecture and measurable performance gains.\n\n"
            f"My background aligns closely with your requirements, and I would welcome the chance to contribute "
            f"from day one.\n\n"
            f"Sincerely,\n{candidate_name}"
        )
    else:
        body = (
            f"Dear Hiring Manager,\n\n"
            f"{opener} With a strong foundation in {skills_phrase}, I specialize in delivering scalable, "
            f"production-ready solutions that solve real user and engineering problems.\n\n"
            f"Across my recent projects and engineering experience, I have focused on writing maintainable code, "
            f"optimizing system performance, and collaborating closely across product and technical teams to hit "
            f"ambitious delivery milestones.\n\n"
            f"I would welcome the opportunity to discuss how my background in {skills_phrase} can bring immediate "
            f"value to {target_company}. Thank you for your time and consideration.\n\n"
            f"Best regards,\n{candidate_name}"
        )

    subject = f"Application for {role_title.strip() or 'Software Role'}"
    if company_name.strip():
        subject += f" - {candidate_name}"

    return {
        "subject_line": subject,
        "cover_letter": body,
        "highlighted_skills": overlap[:6],
    }, "rule_based"


async def generate_interview_questions(
    resume_text: str,
    job_description: str = "",
    target_role: str = "",
    num_questions: int = 8,
    ats_result: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], str]:
    """Generate role- and resume-specific interview prep questions."""
    if settings.active_ai_provider != "rule_based":
        prompt = (
            f"Generate {num_questions} tailored interview preparation questions based on this resume and job description. "
            "Return JSON with keys: 'technical_questions' (list of {question, why_asked, answer_hint}), "
            "'behavioral_questions' (list of {question, why_asked, answer_hint}), "
            "'resume_deep_dive' (list of {question, why_asked, answer_hint}), "
            "and 'focus_topics' (list of strings).\n\n"
            f"Target Role: {target_role}\n"
            f"Job Description:\n{job_description[:1800]}\n\n"
            f"Resume:\n{resume_text[:3000]}"
        )
        llm_data, provider = await _run_llm_json(prompt)
        if llm_data and isinstance(llm_data.get("technical_questions"), list):
            return {
                "technical_questions": llm_data.get("technical_questions", []),
                "behavioral_questions": llm_data.get("behavioral_questions", []),
                "resume_deep_dive": llm_data.get("resume_deep_dive", []),
                "focus_topics": llm_data.get("focus_topics", []),
            }, provider

    kw = (ats_result or {}).get("keyword_analysis", {})
    matched = kw.get("matched_keywords") or sorted(extract_skills(resume_text))
    missing = kw.get("missing_keywords") or []

    tech_count = max(2, num_questions // 2)
    beh_count = max(1, num_questions // 4)
    deep_count = max(1, num_questions - tech_count - beh_count)

    tech_pool = list(dict.fromkeys(matched[:4] + missing[:3])) or ["system design", "APIs", "databases", "testing"]
    technical_questions = []
    for skill in tech_pool[:tech_count]:
        is_gap = skill in missing
        technical_questions.append({
            "question": (
                f"How would you design and validate a production feature using {skill}?"
                if is_gap
                else f"Walk through a real problem you solved with {skill} and the trade-offs you made."
            ),
            "why_asked": (
                f"'{skill}' appears in the target requirements but is light/missing on your resume."
                if is_gap
                else f"Verifies hands-on depth with '{skill}' listed on your resume."
            ),
            "answer_hint": f"Cover architecture choices, edge cases, performance metrics, and how you tested {skill}.",
        })

    behavioral_pool = [
        {
            "question": "Tell me about a time you improved a slow or unreliable system under a tight deadline.",
            "why_asked": "Evaluates ownership, debugging methodology, and measurable impact.",
            "answer_hint": "Use STAR: baseline metric, root cause you found, specific fix, and final percentage gain.",
        },
        {
            "question": "Describe a disagreement with a teammate over a technical approach and how you resolved it.",
            "why_asked": "Checks collaboration, communication clarity, and data-driven decision making.",
            "answer_hint": "Focus on objective trade-offs, benchmarks/prototypes, and the shared outcome.",
        },
        {
            "question": "What is a mistake or outage you learned the most from in a project?",
            "why_asked": "Assesses engineering maturity and blameless post-mortem habits.",
            "answer_hint": "Explain what broke, how you mitigated it fast, and the guardrail/test you added afterward.",
        },
    ]

    deep_dive_pool = [
        {
            "question": "Which project on your resume are you most proud of, and how would you scale it 10x today?",
            "why_asked": "Tests authenticity of listed projects and system design thinking.",
            "answer_hint": "Identify current bottlenecks (DB queries, caching, async workers) and propose concrete fixes.",
        },
        {
            "question": "Looking at the metrics in your resume bullets, how were those numbers measured?",
            "why_asked": "Verifies credibility of quantified impact statements.",
            "answer_hint": "Be ready to explain before/after baselines, profiling tools, or analytics queries.",
        },
    ]

    focus_topics = list(dict.fromkeys((missing[:4] + matched[:4])))[:6]
    return {
        "technical_questions": technical_questions,
        "behavioral_questions": behavioral_pool[:beh_count],
        "resume_deep_dive": deep_dive_pool[:deep_count],
        "focus_topics": focus_topics,
    }, "rule_based"
