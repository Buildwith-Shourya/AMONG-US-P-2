"""Streamlit Community Cloud entrypoint for ResumeForge 3D (AI Resume Builder & ATS Checker)."""

from __future__ import annotations

import asyncio
import html
import json
from pathlib import Path
import sys
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="ResumeForge 3D — AI Resume Builder & ATS Checker",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.services.ai_service import (  # noqa: E402
    enhance_bullets,
    generate_cover_letter,
    generate_interview_questions,
    generate_summary,
    generate_tailor_suggestions,
    get_ai_ats_feedback,
)
from app.services.ats_engine import ROLE_PROFILES, analyze_resume  # noqa: E402
from app.services.parser import (  # noqa: E402
    extract_text_from_upload,
    parse_resume_text_to_structured,
    resume_dict_to_plain_text,
)
from app.services.pdf_generator import generate_resume_pdf  # noqa: E402


def _sync_streamlit_secrets() -> None:
    """Optionally load API keys from Streamlit Cloud secrets if configured."""
    try:
        for key in ("AI_PROVIDER", "GEMINI_API_KEY", "GEMINI_MODEL", "OPENAI_API_KEY", "OPENAI_MODEL"):
            if key in st.secrets and str(st.secrets[key]).strip():
                setattr(settings, key, str(st.secrets[key]).strip())
    except Exception:
        pass


_sync_streamlit_secrets()


def _run_async(coro: Any) -> Any:
    """Run an async coroutine safely inside Streamlit's synchronous script runner."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# Custom dark glassmorphism styling
st.markdown(
    """
<style>
  .stApp {
    background:
      radial-gradient(circle at 12% 15%, rgba(99, 102, 241, 0.16), transparent 42%),
      radial-gradient(circle at 88% 80%, rgba(34, 211, 238, 0.12), transparent 42%),
      #060814;
    color: #f8fafc;
  }
  .glass-box {
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 16px;
    padding: 18px 20px;
    backdrop-filter: blur(14px);
    margin-bottom: 14px;
  }
  .kw-pill {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    margin: 3px 4px 3px 0;
    font-family: monospace;
  }
  .kw-green { background: rgba(16, 185, 129, 0.18); border: 1px solid rgba(16, 185, 129, 0.45); color: #6ee7b7; }
  .kw-red { background: rgba(244, 63, 94, 0.18); border: 1px solid rgba(244, 63, 94, 0.45); color: #fda4af; }
  .kw-indigo { background: rgba(99, 102, 241, 0.2); border: 1px solid rgba(99, 102, 241, 0.45); color: #c7d2fe; }
  .paper-preview {
    background: #ffffff;
    color: #111827;
    border-radius: 10px;
    padding: 26px 28px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.55);
    font-size: 0.88rem;
    line-height: 1.48;
  }
  .paper-sec {
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    border-bottom: 1.5px solid #334155;
    margin: 12px 0 6px;
    padding-bottom: 2px;
  }
</style>
""",
    unsafe_allow_html=True,
)


def render_hero_3d(height: int = 410) -> None:
    """Embed interactive Three.js 3D Holographic Resume Scanner."""
    html_code = """
    <div id="hero3d" style="width:100%;height:390px;border-radius:18px;overflow:hidden;position:relative;
      border:1px solid rgba(99,102,241,0.35);
      background:radial-gradient(circle at 50% 50%, rgba(99,102,241,0.18), rgba(6,8,20,0.92));">
      <div id="fallback3d" style="display:none;height:100%;place-items:center;text-align:center;color:#e2e8f0;font-family:sans-serif;">
        <div>
          <div style="color:#6ee7b7;font-weight:700;margin-bottom:6px;">ATS SCORE: 94%</div>
          <div style="font-size:1.2rem;font-weight:700;">ResumeForge 3D Holographic Scanner</div>
        </div>
      </div>
      <div style="position:absolute;bottom:12px;left:12px;right:12px;display:flex;justify-content:space-between;align-items:center;
        padding:8px 12px;border-radius:10px;background:rgba(6,8,20,0.72);border:1px solid rgba(148,163,184,0.22);
        color:#94a3b8;font-family:sans-serif;font-size:12px;pointer-events:none;">
        <span>Interactive Three.js ATS Hologram — Move cursor to tilt</span>
        <span style="color:#67e8f9;font-weight:700;">WebGL Live</span>
      </div>
    </div>
    <script src="https://unpkg.com/three@0.170.0/build/three.min.js"></script>
    <script>
      (function () {
        const el = document.getElementById("hero3d");
        const fb = document.getElementById("fallback3d");
        if (!window.THREE) { fb.style.display = "grid"; return; }
        try {
          const w = el.clientWidth || 540;
          const h = el.clientHeight || 390;
          const scene = new THREE.Scene();
          const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 100);
          camera.position.set(0, 0.05, 6.0);

          const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
          renderer.setSize(w, h);
          el.appendChild(renderer.domElement);

          scene.add(new THREE.AmbientLight(0xffffff, 1.15));
          const kLight = new THREE.PointLight(0x22d3ee, 28, 25);
          kLight.position.set(3.5, 3, 4.5);
          scene.add(kLight);
          const rLight = new THREE.PointLight(0x6366f1, 24, 25);
          rLight.position.set(-3.5, -2.5, 3.5);
          scene.add(rLight);

          // Resume CanvasTexture
          const c = document.createElement("canvas");
          c.width = 512; c.height = 680;
          const ctx = c.getContext("2d");
          const g = ctx.createLinearGradient(0, 0, 512, 680);
          g.addColorStop(0, "#0f172a"); g.addColorStop(1, "#111b38");
          ctx.fillStyle = g; ctx.fillRect(0, 0, 512, 680);
          ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 5; ctx.strokeRect(10, 10, 492, 660);
          ctx.fillStyle = "#f8fafc"; ctx.font = "bold 30px sans-serif"; ctx.fillText("ARJUN MEHTA", 36, 68);
          ctx.fillStyle = "#22d3ee"; ctx.font = "600 17px sans-serif"; ctx.fillText("Backend Engineer • Python & FastAPI", 36, 98);
          ctx.fillStyle = "rgba(16,185,129,0.22)"; ctx.fillRect(352, 38, 124, 42);
          ctx.strokeStyle = "#10b981"; ctx.lineWidth = 2; ctx.strokeRect(352, 38, 124, 42);
          ctx.fillStyle = "#6ee7b7"; ctx.font = "bold 20px monospace"; ctx.fillText("ATS 94%", 368, 66);
          ctx.fillStyle = "rgba(99,102,241,0.55)"; ctx.fillRect(36, 122, 440, 2);
          ctx.fillStyle = "#818cf8"; ctx.font = "bold 15px sans-serif"; ctx.fillText("VERIFIED KEYWORDS", 36, 165);
          ["Python", "FastAPI", "MongoDB", "Docker", "AWS", "Redis"].forEach((s, idx) => {
            const x = 36 + (idx % 3) * 145, y = 185 + Math.floor(idx / 3) * 42;
            ctx.fillStyle = "rgba(34,211,238,0.16)"; ctx.fillRect(x, y, 128, 28);
            ctx.strokeStyle = "rgba(34,211,238,0.55)"; ctx.lineWidth = 1.5; ctx.strokeRect(x, y, 128, 28);
            ctx.fillStyle = "#a5f3fc"; ctx.font = "600 14px monospace"; ctx.fillText(s, x + 14, y + 19);
          });
          ctx.fillStyle = "#818cf8"; ctx.font = "bold 15px sans-serif"; ctx.fillText("IMPACT & METRICS", 36, 315);
          [340, 376, 412, 448, 484, 520, 556].forEach((y, i) => {
            ctx.fillStyle = "#10b981"; ctx.beginPath(); ctx.arc(42, y + 6, 4, 0, Math.PI * 2); ctx.fill();
            ctx.fillStyle = i % 2 === 0 ? "rgba(110,231,183,0.42)" : "rgba(226,232,240,0.3)";
            ctx.fillRect(58, y, i % 2 === 0 ? 405 : 340, 12);
          });
          ctx.fillStyle = "#64748b"; ctx.font = "13px monospace";
          ctx.fillText("SINGLE-COLUMN • PARSER SAFE • 100% ATS READY", 36, 636);

          const tex = new THREE.CanvasTexture(c);
          const group = new THREE.Group();
          scene.add(group);
          const edgeMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.7, roughness: 0.25 });
          const faceMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.28, metalness: 0.15 });
          const card = new THREE.Mesh(new THREE.BoxGeometry(2.3, 3.05, 0.08), [edgeMat, edgeMat, edgeMat, edgeMat, faceMat, edgeMat]);
          group.add(card);

          const laser = new THREE.Mesh(
            new THREE.BoxGeometry(2.58, 0.045, 0.15),
            new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.92 })
          );
          laser.position.z = 0.06;
          group.add(laser);

          const ring1 = new THREE.Mesh(
            new THREE.TorusGeometry(2.2, 0.015, 16, 100),
            new THREE.MeshBasicMaterial({ color: 0x6366f1, transparent: true, opacity: 0.45 })
          );
          ring1.rotation.x = Math.PI / 2.6; ring1.rotation.y = 0.35;
          scene.add(ring1);

          const ring2 = new THREE.Mesh(
            new THREE.TorusGeometry(2.52, 0.012, 16, 100),
            new THREE.MeshBasicMaterial({ color: 0x22d3ee, transparent: true, opacity: 0.32 })
          );
          ring2.rotation.x = -Math.PI / 3.1; ring2.rotation.z = 0.5;
          scene.add(ring2);

          const nodeGeo = new THREE.OctahedronGeometry(0.13, 0);
          const nodeMat = new THREE.MeshStandardMaterial({ color: 0x22d3ee, emissive: 0x0ea5e9, emissiveIntensity: 0.65 });
          const nodes = [];
          for (let i = 0; i < 6; i++) {
            const m = new THREE.Mesh(nodeGeo, nodeMat);
            scene.add(m);
            nodes.push({ m, r: 1.9 + (i % 3) * 0.3, s: 0.45 + i * 0.08, o: (i * Math.PI) / 3 });
          }

          let tx = 0, ty = -0.18;
          el.addEventListener("pointermove", (e) => {
            const rect = el.getBoundingClientRect();
            ty = ((e.clientX - rect.left) / rect.width - 0.5) * 0.72;
            tx = -((e.clientY - rect.top) / rect.height - 0.5) * 0.48;
          });
          el.addEventListener("pointerleave", () => { tx = 0; ty = -0.18; });

          const clock = new THREE.Clock();
          function animate() {
            requestAnimationFrame(animate);
            const t = clock.getElapsedTime();
            group.rotation.y += (ty + Math.sin(t * 0.7) * 0.1 - group.rotation.y) * 0.07;
            group.rotation.x += (tx + Math.cos(t * 0.6) * 0.05 - group.rotation.x) * 0.07;
            group.position.y = Math.sin(t * 1.3) * 0.12;
            laser.position.y = Math.sin(t * 1.45) * 1.38;
            ring1.rotation.z = t * 0.22;
            ring2.rotation.y = -t * 0.18;
            nodes.forEach((n) => {
              const a = t * n.s + n.o;
              n.m.position.set(Math.cos(a) * n.r, Math.sin(a * 1.3) * 0.75, Math.sin(a) * 0.85);
              n.m.rotation.x = t; n.m.rotation.y = t * 0.8;
            });
            renderer.render(scene, camera);
          }
          animate();
        } catch (err) {
          fb.style.display = "grid";
        }
      })();
    </script>
    """
    components.html(html_code, height=height)


def render_score_orb_3d(score: int, grade: str = "", label: str = "ATS SCORE") -> None:
    """Embed compact Three.js 3D ATS Score Orb."""
    accent_hex = "0x10b981" if score >= 80 else "0xf59e0b" if score >= 60 else "0xf43f5e"
    accent_css = "#6ee7b7" if score >= 80 else "#fcd34d" if score >= 60 else "#fda4af"
    html_code = f"""
    <div id="orbWrap" style="position:relative;width:190px;height:190px;margin:0 auto;">
      <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;
        pointer-events:none;font-family:sans-serif;text-shadow:0 2px 12px rgba(0,0,0,0.9);">
        <span style="font-size:11px;color:#94a3b8;font-weight:700;letter-spacing:0.08em;">{html.escape(label)}</span>
        <span style="font-size:38px;font-weight:800;color:{accent_css};line-height:1.05;">{score}</span>
        <span style="font-size:11px;padding:2px 8px;border-radius:999px;background:rgba(6,8,20,0.8);
          border:1px solid {accent_css};color:{accent_css};">Grade {html.escape(grade or '-')}</span>
      </div>
    </div>
    <script src="https://unpkg.com/three@0.170.0/build/three.min.js"></script>
    <script>
      (function () {{
        if (!window.THREE) return;
        try {{
          const wrap = document.getElementById("orbWrap");
          const scene = new THREE.Scene();
          const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 50);
          camera.position.z = 4.2;
          const renderer = new THREE.WebGLRenderer({{ alpha: true, antialias: true }});
          renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
          renderer.setSize(190, 190);
          wrap.prepend(renderer.domElement);

          const core = new THREE.Mesh(
            new THREE.IcosahedronGeometry(0.95, 1),
            new THREE.MeshBasicMaterial({{ color: {accent_hex}, wireframe: true, transparent: true, opacity: 0.4 }})
          );
          scene.add(core);
          const ring1 = new THREE.Mesh(
            new THREE.TorusGeometry(1.25, 0.025, 12, 72),
            new THREE.MeshBasicMaterial({{ color: {accent_hex}, transparent: true, opacity: 0.8 }})
          );
          scene.add(ring1);
          const ring2 = new THREE.Mesh(
            new THREE.TorusGeometry(1.42, 0.015, 12, 72),
            new THREE.MeshBasicMaterial({{ color: 0x22d3ee, transparent: true, opacity: 0.48 }})
          );
          ring2.rotation.x = Math.PI / 3;
          scene.add(ring2);

          const clock = new THREE.Clock();
          function animate() {{
            requestAnimationFrame(animate);
            const t = clock.getElapsedTime();
            core.rotation.y = t * 0.45; core.rotation.x = t * 0.25;
            ring1.rotation.z = t * 0.65; ring1.rotation.x = Math.sin(t * 0.5) * 0.4;
            ring2.rotation.y = -t * 0.55;
            renderer.render(scene, camera);
          }}
          animate();
        }} catch (e) {{}}
      }})();
    </script>
    """
    components.html(html_code, height=200)


def _default_demo_resume() -> dict[str, Any]:
    return {
        "title": "Optimized Backend Resume",
        "template": "modern",
        "target_role": "backend_developer",
        "personal_info": {
            "full_name": "Arjun Mehta",
            "email": "arjun@hackathon.dev",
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
        "skills": [
            {"category": "Backend & APIs", "items": ["Python", "FastAPI", "REST API", "Unit Testing"]},
            {"category": "Databases & Cloud", "items": ["MongoDB", "PostgreSQL", "Redis", "Docker", "AWS", "Git"]},
        ],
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
                    "Optimized PostgreSQL queries and indexing, cutting p95 API latency by 45%.",
                    "Containerized microservices with Docker on AWS and added Pytest suites achieving 88% coverage.",
                ],
            }
        ],
        "projects": [
            {
                "name": "Distributed Job Queue",
                "tech_stack": ["Python", "FastAPI", "Redis", "Docker"],
                "link": "https://github.com/arjunmehta/job-queue",
                "start_date": "2025",
                "end_date": "2025",
                "bullets": ["Engineered async worker pipeline processing 500+ jobs/sec with automatic retries."],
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
        "certifications": [{"name": "AWS Cloud Practitioner", "issuer": "Amazon Web Services", "date": "2025", "link": ""}],
        "achievements": ["Solved 450+ DSA problems across LeetCode and Codeforces"],
        "languages": ["English", "Hindi"],
    }


def _init_state() -> None:
    if "resume_draft" not in st.session_state:
        st.session_state.resume_draft = _default_demo_resume()
    if "scan_history" not in st.session_state:
        st.session_state.scan_history = []
    if "last_ats_report" not in st.session_state:
        st.session_state.last_ats_report = None


def _load_demo_session() -> None:
    demo = _default_demo_resume()
    st.session_state.resume_draft = demo
    jd = "Looking for a Backend Developer skilled in Python, FastAPI, MongoDB, PostgreSQL, Docker, Redis, AWS, REST APIs, and Git."
    draft_text = (
        "Arjun Mehta\narjun@hackathon.dev\nHardworking team player.\n"
        "Responsible for building Python scripts and worked on database tasks."
    )
    opt_text = resume_dict_to_plain_text(demo)
    rep_before = analyze_resume(draft_text, job_description=jd, target_role="backend_developer")
    rep_after = analyze_resume(opt_text, job_description=jd, target_role="backend_developer")
    fb_after, prov = _run_async(get_ai_ats_feedback(opt_text, jd, rep_after))
    rep_after["ai_feedback"] = fb_after
    rep_after["ai_provider"] = prov
    rep_after["source_name"] = demo["title"]
    rep_before["source_name"] = "Before - Draft Resume"
    st.session_state.scan_history = [rep_before, rep_after]
    st.session_state.last_ats_report = rep_after


def _render_paper_html(resume: dict[str, Any]) -> str:
    info = resume.get("personal_info") or {}
    name = html.escape(info.get("full_name") or resume.get("title") or "Your Name")
    headline = html.escape(info.get("headline") or "")
    contacts = [
        html.escape(v.strip())
        for v in [
            info.get("email", ""),
            info.get("phone", ""),
            info.get("location", ""),
            info.get("linkedin", ""),
            info.get("github", ""),
            info.get("portfolio", ""),
        ]
        if v and v.strip()
    ]
    tpl = resume.get("template", "classic")
    accent = "#1d4ed8" if tpl == "modern" else "#111827"
    align = "center" if tpl == "classic" else "left"
    font = 'Georgia, "Times New Roman", serif' if tpl == "classic" else "Inter, system-ui, sans-serif"

    parts = [
        f'<div class="paper-preview" style="font-family:{font};">',
        f'<div style="text-align:{align};margin-bottom:8px;">',
        f'<div style="font-size:1.35rem;font-weight:800;color:{accent};">{name}</div>',
        f'<div style="font-size:0.86rem;color:#4b5563;font-style:italic;">{headline}</div>' if headline else "",
        f'<div style="font-size:0.75rem;color:#4b5563;margin-top:4px;">{" | ".join(contacts)}</div>' if contacts else "",
        "</div>",
    ]
    if (resume.get("summary") or "").strip():
        parts.append(f'<div class="paper-sec" style="color:{accent};border-bottom-color:{accent};">Professional Summary</div>')
        parts.append(f'<p style="margin:0;">{html.escape(resume["summary"].strip())}</p>')

    skills = [g for g in (resume.get("skills") or []) if g.get("items")]
    if skills:
        parts.append(f'<div class="paper-sec" style="color:{accent};border-bottom-color:{accent};">Skills</div>')
        for g in skills:
            cat = html.escape(g.get("category") or "Skills")
            items = html.escape(", ".join(g["items"]))
            parts.append(f"<div><strong>{cat}:</strong> {items}</div>")

    exps = resume.get("experience") or []
    if exps:
        parts.append(f'<div class="paper-sec" style="color:{accent};border-bottom-color:{accent};">Experience</div>')
        for e in exps:
            left = html.escape(" - ".join(p for p in [e.get("role", ""), e.get("company", "")] if p))
            end = "Present" if e.get("current") else e.get("end_date", "")
            right = html.escape(" - ".join(p for p in [e.get("start_date", ""), end] if p))
            parts.append(f'<div style="display:flex;justify-content:space-between;font-weight:700;margin-top:6px;"><span>{left}</span><span style="color:#4b5563;font-weight:500;">{right}</span></div>')
            bullets = "".join(f"<li>{html.escape(b)}</li>" for b in (e.get("bullets") or []) if b.strip())
            if bullets:
                parts.append(f'<ul style="margin:3px 0 0;padding-left:18px;">{bullets}</ul>')

    projs = resume.get("projects") or []
    if projs:
        parts.append(f'<div class="paper-sec" style="color:{accent};border-bottom-color:{accent};">Projects</div>')
        for p in projs:
            stack = ", ".join(p.get("tech_stack") or [])
            head = html.escape(" | ".join(x for x in [p.get("name", ""), stack] if x))
            parts.append(f'<div style="font-weight:700;margin-top:5px;">{head}</div>')
            bullets = "".join(f"<li>{html.escape(b)}</li>" for b in (p.get("bullets") or []) if b.strip())
            if bullets:
                parts.append(f'<ul style="margin:3px 0 0;padding-left:18px;">{bullets}</ul>')

    edus = resume.get("education") or []
    if edus:
        parts.append(f'<div class="paper-sec" style="color:{accent};border-bottom-color:{accent};">Education</div>')
        for ed in edus:
            deg = " in ".join(x for x in [ed.get("degree", ""), ed.get("field_of_study", "")] if x)
            top = html.escape(" - ".join(x for x in [ed.get("institution", ""), deg] if x))
            parts.append(f'<div style="font-weight:700;margin-top:4px;">{top}</div>')

    parts.append("</div>")
    return "".join(parts)


def _render_ats_report_ui(report: dict[str, Any]) -> None:
    c1, c2 = st.columns([1, 2.2])
    with c1:
        render_score_orb_3d(report["overall_score"], report["grade"])
    with c2:
        st.markdown(f"### {report['summary_verdict']}")
        st.caption(
            f"Word Count: **{report['word_count']}** (~{report['estimated_pages']} pages) | "
            f"Target Role: **{report.get('target_role') or 'General'}** | "
            f"AI Engine: **{report.get('ai_provider', 'rule_based')}**"
        )
        for cat in report["score_breakdown"]:
            st.markdown(f"**{cat['name']}** — {cat['score']}/{cat['max_score']} ({cat['summary']})")
            st.progress(min(100, max(0, int(cat["percentage"]))) / 100.0)

    k1, k2 = st.columns(2)
    with k1:
        st.markdown("#### Keyword Analysis")
        kw = report["keyword_analysis"]
        st.write(f"Match Rate: **{kw['match_percentage']}%**")
        matched_html = "".join(f'<span class="kw-pill kw-green">{html.escape(k)}</span>' for k in kw["matched_keywords"])
        missing_html = "".join(f'<span class="kw-pill kw-red">{html.escape(k)}</span>' for k in kw["missing_keywords"])
        st.markdown(f"**Matched:**<br>{matched_html or 'None'}", unsafe_allow_html=True)
        st.markdown(f"**Missing:**<br>{missing_html or 'No critical gaps!'}", unsafe_allow_html=True)

    with k2:
        st.markdown("#### Formatting & Impact")
        imp = report["impact_analysis"]
        st.write(
            f"Quantified Bullets: **{imp['quantified_bullets_count']}/{imp['total_bullets_count']}** "
            f"({imp['quantification_rate']}%) | Strong Verbs: **{len(imp['strong_verbs_found'])}**"
        )
        for chk in report["formatting_checks"]:
            icon = "✅" if chk["passed"] else "❌"
            st.markdown(f"{icon} **{chk['check']}**: {chk['message']}")

    r1, r2 = st.columns(2)
    with r1:
        st.markdown("#### Prioritized Recommendations")
        for rec in report["recommendations"]:
            st.info(f"**[{rec['priority'].upper()}] {rec['title']}**\n\n{rec['suggestion']}")
    with r2:
        fb = report.get("ai_feedback")
        if fb:
            st.markdown("#### AI Recruiter Feedback")
            if fb.get("top_strengths"):
                st.success("**Top Strengths**\n- " + "\n- ".join(fb["top_strengths"]))
            if fb.get("critical_gaps"):
                st.warning("**Critical Gaps**\n- " + "\n- ".join(fb["critical_gaps"]))
            if fb.get("quick_wins"):
                st.markdown("**Quick Wins:**\n- " + "\n- ".join(fb["quick_wins"]))


def main() -> None:
    _init_state()

    with st.sidebar:
        st.markdown("## ⚡ ResumeForge 3D")
        st.caption(f"AI Provider: `{settings.active_ai_provider}`")
        page = st.radio(
            "Workspace",
            [
                "3D Overview & Dashboard",
                "ATS Checker",
                "Before vs After Compare",
                "Resume Builder & PDF",
                "AI Career Studio",
            ],
        )
        st.divider()
        if st.button("⚡ Load 1-Click Hackathon Demo", use_container_width=True, type="primary"):
            _load_demo_session()
            st.success("Loaded demo resume & Before/After ATS scans!")

    # PAGE 1: 3D OVERVIEW & DASHBOARD
    if page == "3D Overview & Dashboard":
        left, right = st.columns([1.05, 0.95], gap="large")
        with left:
            st.markdown("# Build Resumes That Beat Every ATS Filter")
            st.write(
                "Interactive **Three.js 3D** ATS scanner, single-column PDF builder (`classic`, `modern`, `minimal`), "
                "Before/After score comparison, and AI Career Studio running live on Streamlit Cloud."
            )
            m1, m2, m3 = st.columns(3)
            scans = st.session_state.scan_history
            best_score = max((s["overall_score"] for s in scans), default=0)
            m1.metric("ATS Scans", len(scans))
            m2.metric("Best ATS Score", f"{best_score}/100" if scans else "—")
            m3.metric("Templates", "3 ATS-Safe")

            if scans:
                st.markdown("#### Session ATS Score Trend")
                st.bar_chart({s.get("source_name", f"Scan {i+1}"): s["overall_score"] for i, s in enumerate(scans)})
            else:
                st.info("Click **Load 1-Click Hackathon Demo** in the sidebar to populate Before/After analytics immediately.")

        with right:
            render_hero_3d()

    # PAGE 2: ATS CHECKER
    elif page == "ATS Checker":
        st.markdown("# ATS Resume Checker")
        role_options = [""] + list(ROLE_PROFILES.keys())
        c1, c2 = st.columns([1, 2])
        with c1:
            target_role = st.selectbox(
                "Target Role Benchmark",
                role_options,
                format_func=lambda k: "Auto / None" if not k else ROLE_PROFILES[k]["label"],
            )
        with c2:
            jd = st.text_area(
                "Job Description (optional, recommended for exact keyword matching)",
                value="Looking for a Backend Developer skilled in Python, FastAPI, MongoDB, PostgreSQL, Docker, Redis, AWS, REST APIs, and Git.",
                height=100,
            )

        mode = st.radio("Input Mode", ["Paste Resume Text", "Upload PDF / DOCX / TXT", "Scan Current Builder Draft"], horizontal=True)
        resume_text_input = ""
        uploaded_file = None
        source_name = "Pasted Resume"

        if mode == "Paste Resume Text":
            resume_text_input = st.text_area(
                "Paste Resume Text",
                value=resume_dict_to_plain_text(st.session_state.resume_draft),
                height=220,
            )
        elif mode == "Upload PDF / DOCX / TXT":
            uploaded_file = st.file_uploader("Upload Resume (max 5 MB)", type=["pdf", "docx", "txt"])
        else:
            resume_text_input = resume_dict_to_plain_text(st.session_state.resume_draft)
            source_name = st.session_state.resume_draft.get("title", "Builder Resume")
            st.caption(f"Scanning current builder resume: **{source_name}**")

        if st.button("Run ATS Analysis", type="primary"):
            try:
                if mode == "Upload PDF / DOCX / TXT":
                    if uploaded_file is None:
                        st.error("Please upload a .pdf, .docx, or .txt file first.")
                        st.stop()
                    source_name = uploaded_file.name
                    resume_text_input = extract_text_from_upload(uploaded_file.name, uploaded_file.getvalue())

                if len(resume_text_input.strip()) < 30:
                    st.error("Please provide at least 30 characters of resume text.")
                else:
                    report = analyze_resume(resume_text_input, job_description=jd, target_role=target_role)
                    ai_fb, ai_prov = _run_async(get_ai_ats_feedback(resume_text_input, jd, report))
                    report["ai_feedback"] = ai_fb
                    report["ai_provider"] = ai_prov
                    report["source_name"] = source_name
                    st.session_state.last_ats_report = report
                    st.session_state.scan_history.append(report)
            except Exception as exc:
                st.error(f"Analysis error: {exc}")

        if st.session_state.last_ats_report:
            st.divider()
            _render_ats_report_ui(st.session_state.last_ats_report)

    # PAGE 3: BEFORE VS AFTER COMPARE
    elif page == "Before vs After Compare":
        st.markdown("# Before vs After ATS Score Comparison")
        jd_cmp = st.text_area(
            "Target Job Description",
            value="Backend Developer with Python, FastAPI, MongoDB, PostgreSQL, Docker, AWS, Redis.",
            height=90,
        )
        col_b, col_a = st.columns(2)
        with col_b:
            before_txt = st.text_area(
                "Before (Draft Resume)",
                value="Arjun Mehta\narjun@example.com\nI am a hardworking team player.\nResponsible for building Python scripts and worked on database tasks.",
                height=210,
            )
        with col_a:
            after_txt = st.text_area(
                "After (Optimized Resume)",
                value=resume_dict_to_plain_text(st.session_state.resume_draft),
                height=210,
            )

        if st.button("Compare ATS Scores", type="primary"):
            b_res = analyze_resume(before_txt, job_description=jd_cmp, target_role="backend_developer")
            a_res = analyze_resume(after_txt, job_description=jd_cmp, target_role="backend_developer")
            delta = a_res["overall_score"] - b_res["overall_score"]
            newly_matched = sorted(
                set(a_res["keyword_analysis"]["matched_keywords"]) - set(b_res["keyword_analysis"]["matched_keywords"])
            )

            m1, m2, m3 = st.columns(3)
            m1.metric("Before Score", f"{b_res['overall_score']}/100 ({b_res['grade']})")
            m2.metric("After Score", f"{a_res['overall_score']}/100 ({a_res['grade']})", delta=f"{delta:+d} pts")
            m3.metric("Newly Matched Keywords", len(newly_matched))

            st.markdown("**Newly Matched Keywords:**")
            st.markdown(
                "".join(f'<span class="kw-pill kw-green">+ {html.escape(k)}</span>' for k in newly_matched) or "None",
                unsafe_allow_html=True,
            )

    # PAGE 4: RESUME BUILDER & PDF EXPORT
    elif page == "Resume Builder & PDF":
        st.markdown("# Live Resume Builder & ATS PDF Studio")
        imp_col, tpl_col, dl_col = st.columns([1.4, 1, 1.2])
        with imp_col:
            imp_file = st.file_uploader("Import existing PDF/DOCX/TXT into Builder", type=["pdf", "docx", "txt"], key="builder_imp")
            if imp_file is not None and st.button("Parse Uploaded File into Builder"):
                try:
                    raw = extract_text_from_upload(imp_file.name, imp_file.getvalue())
                    st.session_state.resume_draft = parse_resume_text_to_structured(raw, title=imp_file.name.rsplit(".", 1)[0])
                    st.success(f"Imported '{imp_file.name}' into builder!")
                except Exception as exc:
                    st.error(str(exc))

        draft = st.session_state.resume_draft
        with tpl_col:
            draft["template"] = st.selectbox("PDF Template", ["classic", "modern", "minimal"], index=["classic", "modern", "minimal"].index(draft.get("template", "modern")))
            draft["title"] = st.text_input("Resume Title", value=draft.get("title", "My Resume"))

        with dl_col:
            pdf_bytes = generate_resume_pdf(draft)
            txt_bytes = resume_dict_to_plain_text(draft).encode("utf-8")
            st.download_button(
                "⬇ Download ATS PDF",
                data=pdf_bytes,
                file_name=f"{draft.get('title', 'resume').replace(' ', '_')}.pdf",
                mime="application/pdf",
                use_container_width=True,
                type="primary",
            )
            st.download_button(
                "⬇ Download Plain TXT",
                data=txt_bytes,
                file_name=f"{draft.get('title', 'resume').replace(' ', '_')}.txt",
                mime="text/plain",
                use_container_width=True,
            )

        ed_col, prev_col = st.columns([1.05, 0.95], gap="large")
        with ed_col:
            info = draft["personal_info"]
            st.markdown("### Personal Info")
            p1, p2 = st.columns(2)
            info["full_name"] = p1.text_input("Full Name", value=info.get("full_name", ""))
            info["headline"] = p2.text_input("Headline", value=info.get("headline", ""))
            info["email"] = p1.text_input("Email", value=info.get("email", ""))
            info["phone"] = p2.text_input("Phone", value=info.get("phone", ""))
            info["location"] = p1.text_input("Location", value=info.get("location", ""))
            info["linkedin"] = p2.text_input("LinkedIn URL", value=info.get("linkedin", ""))
            info["github"] = p1.text_input("GitHub URL", value=info.get("github", ""))
            info["portfolio"] = p2.text_input("Portfolio URL", value=info.get("portfolio", ""))

            st.markdown("### Professional Summary")
            if st.button("✨ AI Generate Summary"):
                all_sk = [s for g in draft.get("skills", []) for s in g.get("items", [])]
                res_sum, _ = _run_async(generate_summary(info.get("headline") or "Software Engineer", all_sk, 2))
                draft["summary"] = res_sum["summary"]
            draft["summary"] = st.text_area("Summary", value=draft.get("summary", ""), height=90)

            st.markdown("### Skills")
            skills_raw = st.text_area(
                "Format: Category: skill1, skill2 (one category per line)",
                value="\n".join(f"{g.get('category', 'Skills')}: {', '.join(g.get('items', []))}" for g in draft.get("skills", [])),
                height=85,
            )
            parsed_skills = []
            for ln in skills_raw.splitlines():
                if ":" in ln:
                    cat, rest = ln.split(":", 1)
                    items = [x.strip() for x in rest.split(",") if x.strip()]
                    if items:
                        parsed_skills.append({"category": cat.strip(), "items": items})
                elif ln.strip():
                    parsed_skills.append({"category": "Technical Skills", "items": [x.strip() for x in ln.split(",") if x.strip()]})
            draft["skills"] = parsed_skills

            st.markdown("### Experience")
            for idx, exp in enumerate(draft.get("experience", [])):
                with st.expander(f"{exp.get('role') or 'Role'} @ {exp.get('company') or 'Company'}", expanded=(idx == 0)):
                    e1, e2 = st.columns(2)
                    exp["role"] = e1.text_input("Role", value=exp.get("role", ""), key=f"exp_role_{idx}")
                    exp["company"] = e2.text_input("Company", value=exp.get("company", ""), key=f"exp_comp_{idx}")
                    exp["start_date"] = e1.text_input("Start Date", value=exp.get("start_date", ""), key=f"exp_sd_{idx}")
                    exp["end_date"] = e2.text_input("End Date", value=exp.get("end_date", ""), key=f"exp_ed_{idx}")
                    b_txt = st.text_area("Bullets (one per line)", value="\n".join(exp.get("bullets", [])), key=f"exp_b_{idx}", height=90)
                    exp["bullets"] = [b.strip() for b in b_txt.splitlines() if b.strip()]
                    if st.button("🪄 Enhance These Bullets", key=f"enh_{idx}") and exp["bullets"]:
                        enh, _ = _run_async(enhance_bullets(exp["bullets"], role=exp["role"]))
                        exp["bullets"] = [item["improved"] for item in enh]
                        st.success("Bullets enhanced!")

            if st.button("+ Add Experience Role"):
                draft.setdefault("experience", []).append(
                    {"company": "", "role": "", "location": "", "start_date": "", "end_date": "", "current": False, "bullets": []}
                )

        with prev_col:
            st.markdown(f"#### Live A4 Preview (`{draft['template']}`)")
            st.markdown(_render_paper_html(draft), unsafe_allow_html=True)

    # PAGE 5: AI CAREER STUDIO
    elif page == "AI Career Studio":
        st.markdown("# AI Career & Resume Studio")
        t1, t2, t3, t4 = st.tabs(["Bullet Enhancer", "Summary Writer", "Cover Letter", "Interview Prep"])

        with t1:
            b_role = st.text_input("Target Role", value="Backend Developer", key="ai_b_role")
            b_lines = st.text_area(
                "Weak Bullets (one per line)",
                value="responsible for building backend APIs\nworked on database optimization",
                height=120,
            )
            if st.button("Enhance Bullets", type="primary"):
                bullets = [x.strip() for x in b_lines.splitlines() if x.strip()]
                if bullets:
                    res, prov = _run_async(enhance_bullets(bullets, role=b_role))
                    st.caption(f"Provider: `{prov}`")
                    for item in res:
                        st.success(f"**Improved:** {item['improved']}\n\n*Before:* {item['original']} — _{item['tip']}_")

        with t2:
            s_role = st.text_input("Target Role", value="Full-Stack Developer", key="ai_s_role")
            s_skills = st.text_input("Skills (comma separated)", value="React, TypeScript, Python, FastAPI, MongoDB, Docker")
            s_yrs = st.number_input("Experience (years)", min_value=0, max_value=30, value=2)
            if st.button("Generate Summary", type="primary"):
                res, prov = _run_async(generate_summary(s_role, [x.strip() for x in s_skills.split(",") if x.strip()], float(s_yrs)))
                st.caption(f"Provider: `{prov}`")
                st.success(res["summary"])
                for idx, alt in enumerate(res.get("alternatives", []), 1):
                    st.info(f"**Alternative {idx}:** {alt}")

        with t3:
            c_comp = st.text_input("Company Name", value="FinScale Labs")
            c_role = st.text_input("Role Title", value="Backend Developer")
            c_tone = st.selectbox("Tone", ["professional", "enthusiastic", "concise"])
            c_jd = st.text_area("Job Description", value="Hiring a Backend Developer proficient in Python, FastAPI, MongoDB, Docker, and AWS.", height=100)
            c_res = st.text_area("Resume Text", value=resume_dict_to_plain_text(st.session_state.resume_draft), height=140)
            if st.button("Generate Cover Letter", type="primary"):
                res, prov = _run_async(generate_cover_letter(c_res, c_jd, c_comp, c_role, c_tone))
                st.caption(f"Provider: `{prov}` | Subject: **{res['subject_line']}**")
                st.text_area("Cover Letter Draft", value=res["cover_letter"], height=260)

        with t4:
            iq_role = st.text_input("Role", value="backend_developer", key="iq_role")
            iq_jd = st.text_area("Job Description", value="Backend Developer with Python, FastAPI, MongoDB, PostgreSQL, Docker, AWS, Redis.", height=90, key="iq_jd")
            iq_res = st.text_area("Resume Text", value=resume_dict_to_plain_text(st.session_state.resume_draft), height=140, key="iq_res")
            if st.button("Generate Interview Questions", type="primary"):
                ats_r = analyze_resume(iq_res, job_description=iq_jd, target_role=iq_role)
                iq_out, prov = _run_async(generate_interview_questions(iq_res, iq_jd, iq_role, 8, ats_r))
                st.caption(f"Provider: `{prov}` | Focus Topics: {', '.join(iq_out['focus_topics'])}")
                for grp_name, key in [("Technical Questions", "technical_questions"), ("Behavioral (STAR)", "behavioral_questions"), ("Resume Deep-Dive", "resume_deep_dive")]:
                    st.markdown(f"### {grp_name}")
                    for q in iq_out[key]:
                        with st.expander(q["question"]):
                            st.write(f"**Why asked:** {q['why_asked']}")
                            st.write(f"**Answer hint:** {q['answer_hint']}")


if __name__ == "__main__":
    main()
