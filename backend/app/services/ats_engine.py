"""Rule-based + NLP ATS scoring and keyword matching engine."""

from __future__ import annotations

from collections import Counter
import re
from typing import Any

# Canonical skill -> alias variants (all lowercase)
SKILL_SYNONYMS: dict[str, list[str]] = {
    "python": ["python", "py"],
    "javascript": ["javascript", "js", "ecmascript"],
    "typescript": ["typescript", "ts"],
    "java": ["java"],
    "c++": ["c++", "cpp"],
    "c#": ["c#", "csharp"],
    "go": ["golang", "go lang"],
    "rust": ["rust"],
    "ruby": ["ruby"],
    "php": ["php"],
    "swift": ["swift"],
    "kotlin": ["kotlin"],
    "scala": ["scala"],
    "r": ["r programming", "rstudio"],
    "sql": ["sql", "structured query language"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "sass": ["sass", "scss"],
    "tailwind css": ["tailwind", "tailwindcss", "tailwind css"],
    "bootstrap": ["bootstrap"],
    "react": ["react", "reactjs", "react.js"],
    "next.js": ["next.js", "nextjs", "next js"],
    "vue.js": ["vue", "vuejs", "vue.js"],
    "angular": ["angular", "angularjs"],
    "redux": ["redux", "redux toolkit"],
    "node.js": ["node.js", "nodejs", "node js"],
    "express.js": ["express", "express.js", "expressjs"],
    "fastapi": ["fastapi", "fast api"],
    "django": ["django"],
    "flask": ["flask"],
    "spring boot": ["spring boot", "springboot", "spring"],
    "asp.net": ["asp.net", ".net", "dotnet"],
    "graphql": ["graphql"],
    "rest api": ["rest api", "restful", "rest apis", "restful apis", "rest"],
    "grpc": ["grpc"],
    "websockets": ["websocket", "websockets"],
    "microservices": ["microservices", "microservice"],
    "mongodb": ["mongodb", "mongo", "mongoose"],
    "postgresql": ["postgresql", "postgres", "psql"],
    "mysql": ["mysql"],
    "sqlite": ["sqlite"],
    "redis": ["redis"],
    "elasticsearch": ["elasticsearch", "elastic search"],
    "dynamodb": ["dynamodb"],
    "firebase": ["firebase", "firestore"],
    "supabase": ["supabase"],
    "prisma": ["prisma"],
    "sqlalchemy": ["sqlalchemy"],
    "docker": ["docker", "dockerfile", "docker-compose"],
    "kubernetes": ["kubernetes", "k8s"],
    "aws": ["aws", "amazon web services", "ec2", "s3", "lambda"],
    "gcp": ["gcp", "google cloud", "google cloud platform"],
    "azure": ["azure", "microsoft azure"],
    "terraform": ["terraform"],
    "ansible": ["ansible"],
    "ci/cd": ["ci/cd", "cicd", "github actions", "gitlab ci", "jenkins", "circleci"],
    "linux": ["linux", "ubuntu", "bash", "shell scripting"],
    "nginx": ["nginx"],
    "git": ["git", "github", "gitlab", "bitbucket"],
    "prometheus": ["prometheus"],
    "grafana": ["grafana"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning", "dl", "neural networks"],
    "nlp": ["nlp", "natural language processing"],
    "computer vision": ["computer vision", "opencv"],
    "tensorflow": ["tensorflow", "tf"],
    "pytorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "matplotlib": ["matplotlib"],
    "seaborn": ["seaborn"],
    "spark": ["apache spark", "pyspark", "spark"],
    "airflow": ["airflow", "apache airflow"],
    "kafka": ["kafka", "apache kafka"],
    "tableau": ["tableau"],
    "power bi": ["power bi", "powerbi"],
    "llm": ["llm", "llms", "large language models", "generative ai", "genai"],
    "langchain": ["langchain"],
    "rag": ["rag", "retrieval augmented generation"],
    "hugging face": ["hugging face", "huggingface", "transformers"],
    "jest": ["jest"],
    "pytest": ["pytest"],
    "cypress": ["cypress"],
    "playwright": ["playwright"],
    "selenium": ["selenium"],
    "unit testing": ["unit testing", "unit tests", "tdd", "integration testing"],
    "agile": ["agile", "scrum", "kanban"],
    "jira": ["jira"],
    "figma": ["figma"],
    "ui/ux": ["ui/ux", "ux design", "ui design"],
    "product management": ["product management", "product strategy", "roadmap"],
    "a/b testing": ["a/b testing", "ab testing", "experimentation"],
    "data structures": ["data structures", "algorithms", "dsa"],
    "system design": ["system design", "distributed systems", "scalability"],
    "oauth": ["oauth", "oauth2", "jwt", "authentication", "rbac"],
    "cybersecurity": ["cybersecurity", "owasp", "penetration testing", "appsec"],
    "data analysis": ["data analysis", "data analytics", "statistical analysis"],
    "excel": ["excel", "microsoft excel"],
    "etl": ["etl", "data pipeline", "data pipelines"],
    "snowflake": ["snowflake"],
    "dbt": ["dbt"],
    "vercel": ["vercel"],
    "netlify": ["netlify"],
    "cloudflare": ["cloudflare"],
}

ROLE_PROFILES: dict[str, dict[str, Any]] = {
    "software_engineer": {
        "label": "Software Engineer",
        "core_skills": ["python", "java", "javascript", "sql", "git", "rest api", "data structures", "docker", "unit testing", "system design"],
        "bonus_skills": ["typescript", "react", "aws", "ci/cd", "postgresql", "mongodb", "kubernetes", "microservices"],
    },
    "frontend_developer": {
        "label": "Frontend Developer",
        "core_skills": ["html", "css", "javascript", "typescript", "react", "next.js", "tailwind css", "git", "rest api", "jest"],
        "bonus_skills": ["redux", "graphql", "figma", "ui/ux", "cypress", "playwright", "vercel"],
    },
    "backend_developer": {
        "label": "Backend Developer",
        "core_skills": ["python", "node.js", "sql", "postgresql", "mongodb", "rest api", "docker", "git", "oauth", "unit testing"],
        "bonus_skills": ["fastapi", "django", "express.js", "redis", "kafka", "aws", "kubernetes", "microservices", "system design", "ci/cd"],
    },
    "fullstack_developer": {
        "label": "Full-Stack Developer",
        "core_skills": ["javascript", "typescript", "react", "node.js", "python", "sql", "mongodb", "postgresql", "rest api", "docker", "git"],
        "bonus_skills": ["next.js", "fastapi", "tailwind css", "redis", "aws", "ci/cd", "graphql", "pytest", "jest"],
    },
    "data_scientist": {
        "label": "Data Scientist",
        "core_skills": ["python", "sql", "pandas", "numpy", "scikit-learn", "machine learning", "data analysis", "matplotlib", "a/b testing"],
        "bonus_skills": ["tensorflow", "pytorch", "tableau", "power bi", "spark", "nlp", "seaborn", "aws"],
    },
    "ml_engineer": {
        "label": "Machine Learning / AI Engineer",
        "core_skills": ["python", "pytorch", "tensorflow", "machine learning", "deep learning", "docker", "git", "llm", "nlp", "fastapi"],
        "bonus_skills": ["langchain", "rag", "hugging face", "kubernetes", "aws", "spark", "ml", "scikit-learn"],
    },
    "devops_engineer": {
        "label": "DevOps / Cloud Engineer",
        "core_skills": ["docker", "kubernetes", "aws", "linux", "ci/cd", "terraform", "git", "nginx", "prometheus", "grafana"],
        "bonus_skills": ["gcp", "azure", "ansible", "python", "go", "elasticsearch"],
    },
    "product_manager": {
        "label": "Product Manager",
        "core_skills": ["product management", "agile", "a/b testing", "data analysis", "sql", "jira", "figma", "ui/ux"],
        "bonus_skills": ["tableau", "power bi", "excel", "rest api", "system design"],
    },
}

STRONG_ACTION_VERBS = {
    "accelerated", "achieved", "architected", "automated", "built", "championed",
    "collaborated", "consolidated", "constructed", "converted", "created", "cut",
    "decreased", "delivered", "deployed", "designed", "developed", "devised",
    "directed", "doubled", "drove", "eliminated", "engineered", "enhanced",
    "established", "evaluated", "executed", "expanded", "expedited", "facilitated",
    "formulated", "founded", "generated", "grew", "headed", "implemented",
    "improved", "increased", "initiated", "innovated", "integrated", "introduced",
    "launched", "led", "managed", "maximized", "mentored", "migrated", "minimized",
    "modernized", "monitored", "negotiated", "optimized", "orchestrated", "overhauled",
    "pioneered", "planned", "produced", "programmed", "published", "re-architected",
    "rebuilt", "redesigned", "reduced", "refactored", "remediated", "resolved",
    "revamped", "scaled", "secured", "shipped", "simplified", "solved", "spearheaded",
    "standardized", "streamlined", "strengthened", "structured", "surpassed",
    "transformed", "tripled", "upgraded", "validated",
}

WEAK_PHRASES = [
    "responsible for",
    "worked on",
    "helped with",
    "assisted with",
    "assisted in",
    "duties included",
    "tasked with",
    "handled",
    "in charge of",
    "participated in",
    "familiar with",
    "tried to",
]

CLICHE_BUZZWORDS = [
    "hardworking",
    "hard-working",
    "team player",
    "go-getter",
    "self-starter",
    "detail-oriented",
    "synergy",
    "think outside the box",
    "fast learner",
    "results-driven",
    "passionate",
    "dynamic individual",
]

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "will",
    "have", "has", "had", "you", "your", "our", "their", "about", "into", "over", "under",
    "such", "able", "using", "used", "work", "working", "years", "year", "experience",
    "strong", "good", "excellent", "knowledge", "understanding", "skills", "skill",
    "team", "teams", "role", "position", "company", "looking", "candidate", "must",
    "should", "required", "preferred", "plus", "including", "build", "building", "develop",
    "developing", "design", "designing", "maintain", "maintaining", "across", "within",
    "well", "both", "more", "most", "other", "than", "then", "also", "who", "what",
    "when", "where", "which", "while", "how", "all", "any", "can", "may", "not", "but",
    "per", "etc", "via", "new", "high", "level", "fast", "paced", "environment",
}

_SECTION_PATTERNS = {
    "summary": r"\b(summary|professional summary|profile|about me|objective)\b",
    "experience": r"\b(experience|work experience|professional experience|employment|internship)\b",
    "projects": r"\b(projects|personal projects|key projects)\b",
    "skills": r"\b(skills|technical skills|core competencies|tech stack|technologies)\b",
    "education": r"\b(education|academic|university|b\.?tech|b\.?e\.?|bachelor|master|degree)\b",
}

_QUANT_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?%|\$\s*\d+(?:,\d{3})*(?:\.\d+)?[kKmMbB]?|\b\d+(?:,\d{3})*\+|\b\d+(?:\.\d+)?[xX]\b|\b\d+\s*(?:ms|s|sec|seconds|minutes|hours|days|users|requests|rps|queries|clients|engineers|developers|projects|microservices|endpoints|pages|countries)\b)",
    re.IGNORECASE,
)


def _compile_alias_pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias.lower())
    return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE)


_SKILL_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    canonical: [_compile_alias_pattern(alias) for alias in aliases]
    for canonical, aliases in SKILL_SYNONYMS.items()
}


def extract_skills(text: str) -> set[str]:
    """Return canonical skill names matched in the input text."""
    found: set[str] = set()
    low = text.lower()
    for canonical, patterns in _SKILL_PATTERNS.items():
        if any(pat.search(low) for pat in patterns):
            found.add(canonical)
    return found


def _extract_jd_domain_terms(jd_text: str, already_skills: set[str], limit: int = 12) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9+#.\-]{2,}", jd_text.lower())
    counts = Counter(
        t.strip(".,")
        for t in tokens
        if t.strip(".,") not in _STOPWORDS and len(t.strip(".,")) >= 3
    )
    extra: list[str] = []
    skill_tokens = {part for s in already_skills for part in s.split()}
    for term, freq in counts.most_common(40):
        if term in already_skills or term in skill_tokens:
            continue
        if freq >= 2 or len(extra) < 6:
            extra.append(term)
        if len(extra) >= limit:
            break
    return extra


def _normalize_role_key(target_role: str) -> str:
    if not target_role:
        return ""
    cleaned = re.sub(r"[^a-z0-9]+", "_", target_role.strip().lower()).strip("_")
    if cleaned in ROLE_PROFILES:
        return cleaned
    mapping = {
        "swe": "software_engineer",
        "sde": "software_engineer",
        "software_developer": "software_engineer",
        "frontend": "frontend_developer",
        "front_end": "frontend_developer",
        "backend": "backend_developer",
        "back_end": "backend_developer",
        "fullstack": "fullstack_developer",
        "full_stack": "fullstack_developer",
        "full_stack_developer": "fullstack_developer",
        "data_science": "data_scientist",
        "ai_engineer": "ml_engineer",
        "machine_learning_engineer": "ml_engineer",
        "devops": "devops_engineer",
        "cloud_engineer": "devops_engineer",
        "pm": "product_manager",
    }
    if cleaned in mapping:
        return mapping[cleaned]
    for key in ROLE_PROFILES:
        if key.split("_")[0] in cleaned:
            return key
    return ""


def _status_from_pct(pct: float) -> str:
    if pct >= 85:
        return "excellent"
    if pct >= 65:
        return "good"
    if pct >= 45:
        return "fair"
    return "needs_work"


def _grade_from_score(score: int) -> str:
    if score >= 90:
        return "A+"
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    if score >= 50:
        return "D"
    return "F"


def analyze_resume(resume_text: str, job_description: str = "", target_role: str = "") -> dict[str, Any]:
    """Run comprehensive deterministic ATS scoring on resume text."""
    text = resume_text.strip()
    low = text.lower()
    words = re.findall(r"\S+", text)
    word_count = len(words)
    estimated_pages = round(max(0.5, word_count / 450.0), 1)

    resume_skills = extract_skills(text)
    role_key = _normalize_role_key(target_role)
    role_profile = ROLE_PROFILES.get(role_key)

    # 1. Keyword & Skill Match (35 points)
    matched_keywords: list[str] = []
    missing_keywords: list[str] = []
    extra_skills: list[str] = []

    if job_description.strip():
        jd_skills = extract_skills(job_description)
        jd_domain_terms = _extract_jd_domain_terms(job_description, jd_skills, limit=10)
        target_keywords = list(dict.fromkeys(sorted(jd_skills) + jd_domain_terms))
        for kw in target_keywords:
            if kw in resume_skills or re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", low):
                matched_keywords.append(kw)
            else:
                missing_keywords.append(kw)
        extra_skills = sorted(s for s in resume_skills if s not in jd_skills)
        total_kw = len(target_keywords)
        match_pct = round((len(matched_keywords) / total_kw) * 100, 1) if total_kw else 75.0
        keyword_score = round((match_pct / 100.0) * 35)
        if total_kw and len(resume_skills) >= 6 and keyword_score < 12:
            keyword_score = min(35, keyword_score + 4)
        kw_summary = f"Matched {len(matched_keywords)}/{total_kw} job description keywords ({match_pct}%)."
    elif role_profile:
        core = role_profile["core_skills"]
        bonus = role_profile["bonus_skills"]
        matched_core = [s for s in core if s in resume_skills]
        matched_bonus = [s for s in bonus if s in resume_skills]
        missing_keywords = [s for s in core if s not in resume_skills]
        matched_keywords = matched_core + matched_bonus
        extra_skills = sorted(s for s in resume_skills if s not in set(core) | set(bonus))
        core_ratio = len(matched_core) / max(1, len(core))
        bonus_ratio = len(matched_bonus) / max(1, len(bonus))
        match_pct = round(min(100.0, (core_ratio * 0.75 + bonus_ratio * 0.25) * 100), 1)
        keyword_score = min(35, round(core_ratio * 26 + bonus_ratio * 9))
        kw_summary = f"Matched {len(matched_core)}/{len(core)} core {role_profile['label']} skills."
    else:
        matched_keywords = sorted(resume_skills)
        skill_count = len(resume_skills)
        match_pct = round(min(100.0, (skill_count / 12.0) * 100), 1)
        keyword_score = min(35, round(min(skill_count, 14) / 14 * 35))
        kw_summary = f"Detected {skill_count} recognized industry skills. Add a Job Description for exact keyword matching."

    # 2. Section Completeness (20 points)
    sections_found = {
        name: bool(re.search(pattern, low))
        for name, pattern in _SECTION_PATTERNS.items()
    }
    section_weights = {
        "experience": 6,
        "skills": 5,
        "education": 4,
        "summary": 3,
        "projects": 2,
    }
    section_score = sum(w for sec, w in section_weights.items() if sections_found.get(sec))
    missing_sections = [sec for sec, present in sections_found.items() if not present]
    section_summary = (
        "All core ATS sections present."
        if not missing_sections
        else f"Missing sections: {', '.join(missing_sections)}."
    )

    # 3. Impact & Quantification (20 points)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullet_lines = [ln for ln in lines if re.match(r"^(?:[-*•▪◦‣]|\d+[.)])\s+", ln)]
    if not bullet_lines:
        bullet_lines = [ln for ln in lines if len(ln.split()) >= 7]

    quantified_count = sum(1 for ln in bullet_lines if _QUANT_RE.search(ln))
    total_bullets = len(bullet_lines)
    quant_rate = round((quantified_count / total_bullets) * 100, 1) if total_bullets else 0.0

    verbs_found = sorted({
        verb
        for ln in bullet_lines
        for first_word in [re.sub(r"^[^a-zA-Z]+", "", ln).split()[0].lower() if ln.split() else ""]
        if first_word in STRONG_ACTION_VERBS
        for verb in [first_word]
    })
    weak_found = [phrase for phrase in WEAK_PHRASES if phrase in low]

    quant_pts = min(11, round((min(quant_rate, 60.0) / 60.0) * 11))
    verb_pts = min(9, round((min(len(verbs_found), 6) / 6.0) * 9))
    weak_penalty = min(5, len(weak_found) * 2)
    impact_score = max(0, min(20, quant_pts + verb_pts - weak_penalty))
    impact_summary = f"{quantified_count}/{total_bullets} bullets include metrics; {len(verbs_found)} strong action verbs."

    # 4. ATS Formatting & Readability (15 points)
    formatting_checks: list[dict[str, Any]] = []
    fmt_score = 0

    length_ok = 250 <= word_count <= 950
    if length_ok:
        fmt_score += 5
        formatting_checks.append({"check": "Optimal Word Count", "passed": True, "message": f"{word_count} words (~{estimated_pages} pages) is in the ideal 250-950 range."})
    else:
        fmt_score += 2 if word_count >= 120 else 0
        formatting_checks.append({"check": "Optimal Word Count", "passed": False, "message": f"{word_count} words detected. Aim for 300-850 words for optimal 1-2 page ATS scannability."})

    bullet_ok = len([ln for ln in lines if re.match(r"^(?:[-*•▪◦‣]|\d+[.)])\s+", ln)]) >= 4
    if bullet_ok:
        fmt_score += 4
        formatting_checks.append({"check": "Structured Bullet Points", "passed": True, "message": "Uses clear bullet points for achievements."})
    else:
        formatting_checks.append({"check": "Structured Bullet Points", "passed": False, "message": "Few or no bullet points detected. Use concise bullets instead of dense paragraphs."})

    first_person = re.findall(r"\b(?:i|me|my|myself)\b", low)
    no_first_person = len(first_person) <= 1
    if no_first_person:
        fmt_score += 3
        formatting_checks.append({"check": "Professional Third-Person Tone", "passed": True, "message": "Avoids casual first-person pronouns (I, me, my)."})
    else:
        formatting_checks.append({"check": "Professional Third-Person Tone", "passed": False, "message": f"Found {len(first_person)} first-person pronouns (I/me/my). Remove them for standard ATS style."})

    buzz_found = [bz for bz in CLICHE_BUZZWORDS if bz in low]
    no_buzzwords = len(buzz_found) == 0
    if no_buzzwords:
        fmt_score += 3
        formatting_checks.append({"check": "No Empty Buzzwords", "passed": True, "message": "Avoids generic clichés like 'team player' or 'hardworking'."})
    else:
        formatting_checks.append({"check": "No Empty Buzzwords", "passed": False, "message": f"Replace generic buzzwords ({', '.join(buzz_found[:3])}) with concrete achievements."})

    # 5. Contact & Links Hygiene (10 points)
    has_email = bool(re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text))
    has_phone = bool(re.search(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,4}\)?[\s\-.]?)\d{3,4}[\s\-.]?\d{4}", text))
    has_linkedin = "linkedin.com" in low
    has_github_or_portfolio = "github.com" in low or bool(re.search(r"https?://", low))

    contact_score = (3 if has_email else 0) + (3 if has_phone else 0) + (2 if has_linkedin else 0) + (2 if has_github_or_portfolio else 0)
    formatting_checks.append({
        "check": "Contact Information",
        "passed": has_email and has_phone,
        "message": "Email and phone number detected." if (has_email and has_phone) else "Missing email and/or phone number.",
    })
    formatting_checks.append({
        "check": "Professional Profiles (LinkedIn/GitHub)",
        "passed": has_linkedin or has_github_or_portfolio,
        "message": "LinkedIn/GitHub/portfolio link detected." if (has_linkedin or has_github_or_portfolio) else "Add LinkedIn and GitHub/portfolio URLs.",
    })

    overall_score = max(0, min(100, keyword_score + section_score + impact_score + fmt_score + contact_score))
    grade = _grade_from_score(overall_score)

    if overall_score >= 85:
        verdict = "Strong ATS match! Your resume is well-structured, keyword-rich, and impact-driven."
    elif overall_score >= 70:
        verdict = "Good ATS foundation. Adding missing keywords and more quantified metrics will push this to 85+."
    elif overall_score >= 55:
        verdict = "Moderate ATS readiness. Several important keywords, metrics, or structural improvements are needed."
    else:
        verdict = "Needs significant optimization to pass automated ATS screening filters."

    # Build prioritized recommendations
    recommendations: list[dict[str, str]] = []
    if missing_keywords:
        recommendations.append({
            "priority": "high",
            "category": "Keywords",
            "title": "Add missing target keywords",
            "suggestion": f"Incorporate relevant missing skills naturally into your Skills and Experience sections: {', '.join(missing_keywords[:8])}.",
        })
    if quant_rate < 40:
        recommendations.append({
            "priority": "high",
            "category": "Impact",
            "title": "Quantify your achievements",
            "suggestion": f"Only {quantified_count} of {total_bullets} bullets contain metrics. Add numbers, percentages, latency/cost savings, or user counts (e.g., 'Reduced API latency by 35%').",
        })
    if weak_found:
        recommendations.append({
            "priority": "high",
            "category": "Action Verbs",
            "title": "Replace passive phrasing",
            "suggestion": f"Replace weak phrases ({', '.join(weak_found[:4])}) with strong action verbs like Architected, Engineered, Automated, or Scaled.",
        })
    if missing_sections:
        recommendations.append({
            "priority": "medium",
            "category": "Structure",
            "title": "Include standard ATS sections",
            "suggestion": f"Add clearly labeled headings for: {', '.join(s.title() for s in missing_sections)}.",
        })
    if not (has_email and has_phone):
        recommendations.append({
            "priority": "high",
            "category": "Contact",
            "title": "Complete contact details",
            "suggestion": "Ensure a valid email address and phone number appear clearly at the top of your resume.",
        })
    if not has_linkedin:
        recommendations.append({
            "priority": "low",
            "category": "Links",
            "title": "Add LinkedIn profile URL",
            "suggestion": "Include a clean LinkedIn URL (and GitHub/portfolio for technical roles) in the header.",
        })
    if not length_ok:
        recommendations.append({
            "priority": "medium",
            "category": "Length",
            "title": "Adjust resume length",
            "suggestion": f"Current word count is {word_count}. Target 350-750 words for 1-page resumes or up to 900 words for senior 2-page resumes.",
        })

    score_breakdown = [
        {
            "name": "Keyword & Skill Match",
            "score": keyword_score,
            "max_score": 35,
            "percentage": round((keyword_score / 35) * 100, 1),
            "status": _status_from_pct((keyword_score / 35) * 100),
            "summary": kw_summary,
        },
        {
            "name": "Section Completeness",
            "score": section_score,
            "max_score": 20,
            "percentage": round((section_score / 20) * 100, 1),
            "status": _status_from_pct((section_score / 20) * 100),
            "summary": section_summary,
        },
        {
            "name": "Impact & Quantification",
            "score": impact_score,
            "max_score": 20,
            "percentage": round((impact_score / 20) * 100, 1),
            "status": _status_from_pct((impact_score / 20) * 100),
            "summary": impact_summary,
        },
        {
            "name": "Formatting & Readability",
            "score": fmt_score,
            "max_score": 15,
            "percentage": round((fmt_score / 15) * 100, 1),
            "status": _status_from_pct((fmt_score / 15) * 100),
            "summary": f"{word_count} words (~{estimated_pages} pages).",
        },
        {
            "name": "Contact & Links",
            "score": contact_score,
            "max_score": 10,
            "percentage": round((contact_score / 10) * 100, 1),
            "status": _status_from_pct((contact_score / 10) * 100),
            "summary": "Header contact details and profile links check.",
        },
    ]

    return {
        "overall_score": overall_score,
        "grade": grade,
        "summary_verdict": verdict,
        "word_count": word_count,
        "estimated_pages": estimated_pages,
        "target_role": target_role or (role_profile["label"] if role_profile else ""),
        "score_breakdown": score_breakdown,
        "keyword_analysis": {
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
            "extra_skills_found": extra_skills,
            "match_percentage": match_pct,
            "total_jd_keywords": len(matched_keywords) + len(missing_keywords),
        },
        "impact_analysis": {
            "quantified_bullets_count": quantified_count,
            "total_bullets_count": total_bullets,
            "quantification_rate": quant_rate,
            "strong_verbs_found": verbs_found,
            "weak_phrases_found": weak_found,
        },
        "formatting_checks": formatting_checks,
        "recommendations": recommendations,
    }
