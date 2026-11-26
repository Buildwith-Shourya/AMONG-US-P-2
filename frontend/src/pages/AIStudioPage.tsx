import { useEffect, useState } from "react";
import { Copy, FileText, HelpCircle, MessageSquare, Sparkles, Wand2 } from "lucide-react";
import { api } from "../services/api";
import type { CoverLetterResponse, EnhanceBulletsResponse, GenerateSummaryResponse, InterviewPrepResponse, ResumeResponse, UserPublic } from "../types/api";

interface AIStudioPageProps {
  user: UserPublic | null;
  notify: (msg: string, isError?: boolean) => void;
}

type StudioTab = "bullets" | "summary" | "cover_letter" | "interview";

export function AIStudioPage({ user, notify }: AIStudioPageProps) {
  const [tab, setTab] = useState<StudioTab>("bullets");
  const [resumes, setResumes] = useState<ResumeResponse[]>([]);
  const [loading, setLoading] = useState(false);

  // Bullets state
  const [bulletsInput, setBulletsInput] = useState("responsible for building backend APIs\nworked on database optimization and bug fixes");
  const [bulletRole, setBulletRole] = useState("Backend Developer");
  const [bulletsOut, setBulletsOut] = useState<EnhanceBulletsResponse | null>(null);

  // Summary state
  const [sumRole, setSumRole] = useState("Full-Stack Developer");
  const [sumSkills, setSumSkills] = useState("React, TypeScript, Python, FastAPI, MongoDB, Docker");
  const [sumYears, setSumYears] = useState(2);
  const [sumOut, setSumOut] = useState<GenerateSummaryResponse | null>(null);

  // Cover letter state
  const [clResumeId, setClResumeId] = useState("");
  const [clResumeText, setClResumeText] = useState("Arjun Mehta\nBackend Developer skilled in Python, FastAPI, MongoDB, Docker, AWS.");
  const [clCompany, setClCompany] = useState("FinScale Labs");
  const [clRole, setClRole] = useState("Backend Developer");
  const [clTone, setClTone] = useState<"professional" | "enthusiastic" | "concise">("professional");
  const [clJd, setClJd] = useState("Hiring a Backend Developer proficient in Python, FastAPI, MongoDB, PostgreSQL, Docker, and AWS.");
  const [clOut, setClOut] = useState<CoverLetterResponse | null>(null);

  // Interview prep state
  const [iqResumeText, setIqResumeText] = useState(
    "Arjun Mehta\nBackend Developer skilled in Python, FastAPI, MongoDB, Docker.\n- Architected FastAPI microservices cutting latency by 45%."
  );
  const [iqJd, setIqJd] = useState("Backend Developer with Python, FastAPI, MongoDB, PostgreSQL, Docker, AWS, Redis.");
  const [iqRole, setIqRole] = useState("backend_developer");
  const [iqOut, setIqOut] = useState<InterviewPrepResponse | null>(null);

  useEffect(() => {
    if (user) {
      api.listResumes().then(setResumes).catch(() => undefined);
    } else {
      setResumes([]);
    }
  }, [user?.id]);

  const handleBullets = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const bullets = bulletsInput.split("\n").map((s) => s.trim()).filter(Boolean);
      const res = await api.enhanceBullets({ bullets, role: bulletRole });
      setBulletsOut(res);
      notify(`Enhanced ${res.enhanced.length} bullets!`);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed", true);
    } finally {
      setLoading(false);
    }
  };

  const handleSummary = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.generateSummary({
        target_role: sumRole,
        skills: sumSkills.split(",").map((s) => s.trim()).filter(Boolean),
        experience_years: sumYears,
      });
      setSumOut(res);
      notify("Generated summary options!");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed", true);
    } finally {
      setLoading(false);
    }
  };

  const handleCoverLetter = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.generateCoverLetter({
        resume_id: clResumeId || undefined,
        resume_text: clResumeId ? "" : clResumeText,
        job_description: clJd,
        company_name: clCompany,
        role_title: clRole,
        tone: clTone,
      });
      setClOut(res);
      notify("Cover letter generated!");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed", true);
    } finally {
      setLoading(false);
    }
  };

  const handleInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.generateInterviewQuestions({
        resume_text: iqResumeText,
        job_description: iqJd,
        target_role: iqRole,
        num_questions: 8,
      });
      setIqOut(res);
      notify("Interview prep questions generated!");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed", true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container page-wrap">
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: "2rem" }}>AI Career & Resume Studio</h1>
          <p style={{ color: "var(--text-secondary)", margin: "6px 0 0" }}>
            Hybrid AI tools — works offline instantly and upgrades automatically with Gemini or OpenAI keys.
          </p>
        </div>

        <div className="tabs">
          <button className={`tab-btn ${tab === "bullets" ? "active" : ""}`} onClick={() => setTab("bullets")}>
            Bullet Enhancer
          </button>
          <button className={`tab-btn ${tab === "summary" ? "active" : ""}`} onClick={() => setTab("summary")}>
            Summary Writer
          </button>
          <button className={`tab-btn ${tab === "cover_letter" ? "active" : ""}`} onClick={() => setTab("cover_letter")}>
            Cover Letter
          </button>
          <button className={`tab-btn ${tab === "interview" ? "active" : ""}`} onClick={() => setTab("interview")}>
            Interview Prep
          </button>
        </div>
      </div>

      {tab === "bullets" && (
        <div className="two-col">
          <form onSubmit={handleBullets} className="glass-card" style={{ padding: 22, display: "grid", gap: 14 }}>
            <h3 style={{ fontSize: "1.15rem" }}>Rewrite Weak Bullets Into Impact Statements</h3>
            <div>
              <label className="field-label">Target Role</label>
              <input className="input" value={bulletRole} onChange={(e) => setBulletRole(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Bullets (one per line)</label>
              <textarea className="textarea" style={{ minHeight: 150 }} value={bulletsInput} onChange={(e) => setBulletsInput(e.target.value)} />
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading}>
              <Wand2 size={16} />
              <span>{loading ? "Enhancing..." : "Enhance Bullets"}</span>
            </button>
          </form>

          <div className="glass-card" style={{ padding: 22 }}>
            <h3 style={{ fontSize: "1.15rem", marginBottom: 14 }}>Enhanced Output</h3>
            {bulletsOut ? (
              <div style={{ display: "grid", gap: 12 }}>
                <span className="pill pill-cyan">Provider: {bulletsOut.provider_used}</span>
                {bulletsOut.enhanced.map((item, idx) => (
                  <div key={idx} style={{ padding: 14, borderRadius: 12, background: "rgba(6,10,26,0.65)", border: "1px solid var(--border-subtle)" }}>
                    <div style={{ fontSize: "0.78rem", color: "#fda4af", marginBottom: 6 }}>Before: {item.original}</div>
                    <div style={{ fontSize: "0.94rem", color: "#a7f3d0", fontWeight: 600, marginBottom: 6 }}>After: {item.improved}</div>
                    <div style={{ fontSize: "0.78rem", color: "var(--text-secondary)" }}>Tip: {item.tip}</div>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-secondary)" }}>Submit weak bullets on the left to see XYZ-style rewrites.</p>
            )}
          </div>
        </div>
      )}

      {tab === "summary" && (
        <div className="two-col">
          <form onSubmit={handleSummary} className="glass-card" style={{ padding: 22, display: "grid", gap: 14 }}>
            <h3 style={{ fontSize: "1.15rem" }}>ATS Professional Summary Generator</h3>
            <div>
              <label className="field-label">Target Role</label>
              <input className="input" value={sumRole} onChange={(e) => setSumRole(e.target.value)} required />
            </div>
            <div>
              <label className="field-label">Core Skills (comma separated)</label>
              <input className="input" value={sumSkills} onChange={(e) => setSumSkills(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Years of Experience</label>
              <input className="input" type="number" min={0} max={30} value={sumYears} onChange={(e) => setSumYears(Number(e.target.value))} />
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading}>
              <Sparkles size={16} />
              <span>{loading ? "Generating..." : "Generate Summary"}</span>
            </button>
          </form>

          <div className="glass-card" style={{ padding: 22 }}>
            <h3 style={{ fontSize: "1.15rem", marginBottom: 14 }}>Generated Summaries</h3>
            {sumOut ? (
              <div style={{ display: "grid", gap: 12 }}>
                <div style={{ padding: 14, borderRadius: 12, background: "rgba(16,185,129,0.1)", border: "1px solid rgba(16,185,129,0.35)" }}>
                  <div className="field-label">Recommended Primary</div>
                  <p style={{ margin: 0, lineHeight: 1.55 }}>{sumOut.summary}</p>
                </div>
                {sumOut.alternatives.map((alt, idx) => (
                  <div key={idx} style={{ padding: 14, borderRadius: 12, background: "rgba(6,10,26,0.65)", border: "1px solid var(--border-subtle)" }}>
                    <div className="field-label">Alternative {idx + 1}</div>
                    <p style={{ margin: 0, color: "var(--text-secondary)", lineHeight: 1.5 }}>{alt}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-secondary)" }}>Generate 3 tailored summary options from your role and skills.</p>
            )}
          </div>
        </div>
      )}

      {tab === "cover_letter" && (
        <div className="two-col">
          <form onSubmit={handleCoverLetter} className="glass-card" style={{ padding: 22, display: "grid", gap: 12 }}>
            <h3 style={{ fontSize: "1.15rem" }}>Tailored Cover Letter Generator</h3>
            {user && resumes.length > 0 && (
              <div>
                <label className="field-label">Use Saved Builder Resume (optional)</label>
                <select className="select" value={clResumeId} onChange={(e) => setClResumeId(e.target.value)}>
                  <option value="">Use Pasted Resume Text Below</option>
                  {resumes.map((r) => (
                    <option key={r.id} value={r.id}>{r.title}</option>
                  ))}
                </select>
              </div>
            )}
            {!clResumeId && (
              <div>
                <label className="field-label">Resume Text</label>
                <textarea className="textarea" style={{ minHeight: 90 }} value={clResumeText} onChange={(e) => setClResumeText(e.target.value)} />
              </div>
            )}
            <div className="two-col" style={{ gap: 10 }}>
              <div>
                <label className="field-label">Company Name</label>
                <input className="input" value={clCompany} onChange={(e) => setClCompany(e.target.value)} />
              </div>
              <div>
                <label className="field-label">Role Title</label>
                <input className="input" value={clRole} onChange={(e) => setClRole(e.target.value)} />
              </div>
            </div>
            <div>
              <label className="field-label">Tone</label>
              <select className="select" value={clTone} onChange={(e) => setClTone(e.target.value as "professional" | "enthusiastic" | "concise")}>
                <option value="professional">Professional</option>
                <option value="enthusiastic">Enthusiastic</option>
                <option value="concise">Concise</option>
              </select>
            </div>
            <div>
              <label className="field-label">Job Description</label>
              <textarea className="textarea" style={{ minHeight: 90 }} value={clJd} onChange={(e) => setClJd(e.target.value)} required />
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading}>
              <FileText size={16} />
              <span>{loading ? "Writing..." : "Generate Cover Letter"}</span>
            </button>
          </form>

          <div className="glass-card" style={{ padding: 22 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 style={{ fontSize: "1.15rem" }}>Cover Letter Draft</h3>
              {clOut && (
                <button
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    navigator.clipboard?.writeText(`${clOut.subject_line}\n\n${clOut.cover_letter}`);
                    notify("Copied cover letter!");
                  }}
                >
                  <Copy size={14} />
                  <span>Copy</span>
                </button>
              )}
            </div>
            {clOut ? (
              <div style={{ display: "grid", gap: 12 }}>
                <div className="pill pill-indigo">Subject: {clOut.subject_line}</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {clOut.highlighted_skills.map((s) => (
                    <span key={s} className="pill pill-green">{s}</span>
                  ))}
                </div>
                <pre style={{ whiteSpace: "pre-wrap", fontFamily: "var(--font-sans)", lineHeight: 1.6, margin: 0, padding: 16, borderRadius: 12, background: "rgba(6,10,26,0.65)", border: "1px solid var(--border-subtle)" }}>
                  {clOut.cover_letter}
                </pre>
              </div>
            ) : (
              <p style={{ color: "var(--text-secondary)" }}>Fill company, role, and JD on the left to generate a tailored cover letter.</p>
            )}
          </div>
        </div>
      )}

      {tab === "interview" && (
        <div className="two-col">
          <form onSubmit={handleInterview} className="glass-card" style={{ padding: 22, display: "grid", gap: 12 }}>
            <h3 style={{ fontSize: "1.15rem" }}>Interview Prep Coach</h3>
            <div>
              <label className="field-label">Target Role</label>
              <input className="input" value={iqRole} onChange={(e) => setIqRole(e.target.value)} />
            </div>
            <div>
              <label className="field-label">Resume Text</label>
              <textarea className="textarea" style={{ minHeight: 120 }} value={iqResumeText} onChange={(e) => setIqResumeText(e.target.value)} required />
            </div>
            <div>
              <label className="field-label">Job Description</label>
              <textarea className="textarea" style={{ minHeight: 100 }} value={iqJd} onChange={(e) => setIqJd(e.target.value)} />
            </div>
            <button className="btn btn-primary" type="submit" disabled={loading}>
              <MessageSquare size={16} />
              <span>{loading ? "Preparing..." : "Generate Interview Questions"}</span>
            </button>
          </form>

          <div className="glass-card" style={{ padding: 22 }}>
            <h3 style={{ fontSize: "1.15rem", marginBottom: 12 }}>Tailored Questions & Answer Hints</h3>
            {iqOut ? (
              <div style={{ display: "grid", gap: 14 }}>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {iqOut.focus_topics.map((t) => (
                    <span key={t} className="pill pill-cyan">{t}</span>
                  ))}
                </div>
                {[
                  { title: "Technical Questions", list: iqOut.technical_questions },
                  { title: "Behavioral (STAR)", list: iqOut.behavioral_questions },
                  { title: "Resume Deep-Dive", list: iqOut.resume_deep_dive },
                ].map((grp) => (
                  <div key={grp.title}>
                    <div className="field-label">{grp.title}</div>
                    <div style={{ display: "grid", gap: 8 }}>
                      {grp.list.map((q, idx) => (
                        <div key={idx} style={{ padding: 12, borderRadius: 10, background: "rgba(6,10,26,0.65)", border: "1px solid var(--border-subtle)" }}>
                          <div style={{ display: "flex", gap: 8, fontWeight: 600, marginBottom: 4 }}>
                            <HelpCircle size={16} color="#22d3ee" style={{ flexShrink: 0, marginTop: 2 }} />
                            <span>{q.question}</span>
                          </div>
                          <div style={{ fontSize: "0.78rem", color: "#fcd34d", marginBottom: 3 }}>Why asked: {q.why_asked}</div>
                          <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Hint: {q.answer_hint}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-secondary)" }}>Generate technical, STAR behavioral, and resume deep-dive questions tailored to your gaps.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
