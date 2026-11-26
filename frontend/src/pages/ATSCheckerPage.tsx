import { useEffect, useState } from "react";
import { ArrowUpRight, CheckCircle2, FileUp, GitCompare, ScanSearch, Sparkles, XCircle } from "lucide-react";
import { ScoreOrb3D } from "../components/three/ScoreOrb3D";
import { api } from "../services/api";
import type { ATSCompareResponse, ATSReportResponse, ResumeResponse, RoleProfile, UserPublic } from "../types/api";

interface ATSCheckerPageProps {
  user: UserPublic | null;
  notify: (msg: string, isError?: boolean) => void;
}

type CheckerTab = "file" | "text" | "builder" | "compare";

export function ATSCheckerPage({ user, notify }: ATSCheckerPageProps) {
  const [tab, setTab] = useState<CheckerTab>("text");
  const [roles, setRoles] = useState<RoleProfile[]>([]);
  const [resumes, setResumes] = useState<ResumeResponse[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [targetRole, setTargetRole] = useState("backend_developer");
  const [jobDescription, setJobDescription] = useState(
    "Looking for a Backend Developer skilled in Python, FastAPI, MongoDB, PostgreSQL, Docker, Redis, AWS, REST APIs, Git, and unit testing."
  );
  const [file, setFile] = useState<File | null>(null);
  const [resumeText, setResumeText] = useState("");
  const [beforeText, setBeforeText] = useState("");
  const [afterText, setAfterText] = useState("");
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<ATSReportResponse | null>(null);
  const [compareResult, setCompareResult] = useState<ATSCompareResponse | null>(null);

  useEffect(() => {
    api.getRoles().then(setRoles).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (user) {
      api
        .listResumes()
        .then((list) => {
          setResumes(list);
          if (list.length > 0 && !selectedResumeId) {
            setSelectedResumeId(list[0].id);
          }
        })
        .catch(() => undefined);
    } else {
      setResumes([]);
    }
  }, [user?.id]);

  const loadSampleComparison = () => {
    setBeforeText(
      "Arjun Mehta\narjun@example.com\nI am a hardworking team player looking for a backend job.\nI was responsible for building Python scripts and worked on database tasks."
    );
    setAfterText(
      "Arjun Mehta\narjun@example.com | +91 9876543210 | linkedin.com/in/arjunmehta | github.com/arjunmehta\n\nSUMMARY\nBackend Developer skilled in Python, FastAPI, MongoDB, PostgreSQL, Docker, and AWS.\n\nSKILLS\nBackend: Python, FastAPI, REST API, MongoDB, PostgreSQL, Redis, Docker, AWS, Git, Unit Testing\n\nEXPERIENCE\nBackend Engineer | FinScale Labs | 2024 - Present\n- Architected FastAPI microservices handling 40,000+ daily requests and cut latency by 45%.\n- Automated Docker CI/CD pipelines and achieved 90% Pytest coverage."
    );
    notify("Loaded Before vs After demo resumes!");
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (tab === "compare") {
        const cmp = await api.compareResumes({
          before_text: beforeText,
          after_text: afterText,
          job_description: jobDescription,
          target_role: targetRole,
        });
        setCompareResult(cmp);
        setReport(null);
        notify("Before vs After comparison complete!");
        return;
      }

      let res: ATSReportResponse;
      if (tab === "file") {
        if (!file) throw new Error("Please select a .pdf, .docx, or .txt resume file.");
        res = await api.analyzeFile(file, jobDescription, targetRole, true);
      } else if (tab === "builder") {
        if (!selectedResumeId) throw new Error("Please select a saved resume.");
        res = await api.analyzeBuilderResume(selectedResumeId, {
          job_description: jobDescription,
          target_role: targetRole,
          include_ai_feedback: true,
        });
      } else {
        if (resumeText.trim().length < 30) throw new Error("Paste at least 30 characters of resume text.");
        res = await api.analyzeText({
          resume_text: resumeText,
          job_description: jobDescription,
          target_role: targetRole,
          include_ai_feedback: true,
        });
      }
      setReport(res);
      setCompareResult(null);
      notify(`ATS Score: ${res.overall_score}/100 (Grade ${res.grade})`);
    } catch (err) {
      notify(err instanceof Error ? err.message : "ATS analysis failed", true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container page-wrap">
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: "2rem" }}>ATS Checker & Comparison Lab</h1>
          <p style={{ color: "var(--text-secondary)", margin: "6px 0 0" }}>
            Score any PDF, DOCX, TXT, pasted text, or saved builder resume against real job descriptions.
          </p>
        </div>

        <div className="tabs">
          <button className={`tab-btn ${tab === "text" ? "active" : ""}`} onClick={() => setTab("text")}>
            Paste Text
          </button>
          <button className={`tab-btn ${tab === "file" ? "active" : ""}`} onClick={() => setTab("file")}>
            Upload File
          </button>
          <button className={`tab-btn ${tab === "builder" ? "active" : ""}`} onClick={() => setTab("builder")}>
            Saved Resume
          </button>
          <button className={`tab-btn ${tab === "compare" ? "active" : ""}`} onClick={() => setTab("compare")}>
            Before vs After
          </button>
        </div>
      </div>

      <form onSubmit={handleAnalyze} className="glass-card" style={{ padding: 24, marginBottom: 24 }}>
        <div className="two-col" style={{ marginBottom: 16 }}>
          <div>
            <label className="field-label">Target Role Benchmark</label>
            <select className="select" value={targetRole} onChange={(e) => setTargetRole(e.target.value)}>
              <option value="">Auto / None</option>
              {roles.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label">Job Description (Optional but Recommended)</label>
            <textarea
              className="textarea"
              style={{ minHeight: 86 }}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste target job description here for exact keyword matching..."
            />
          </div>
        </div>

        {tab === "file" && (
          <div style={{ marginBottom: 16 }}>
            <label className="field-label">Upload Resume (.pdf, .docx, .txt — max 5 MB)</label>
            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: 12,
                padding: 18,
                borderRadius: 12,
                border: "1px dashed rgba(34, 211, 238, 0.45)",
                background: "rgba(6, 10, 26, 0.6)",
                cursor: "pointer",
              }}
            >
              <FileUp size={20} color="#22d3ee" />
              <span>{file ? `${file.name} (${Math.round(file.size / 1024)} KB)` : "Click to choose a PDF, DOCX, or TXT file"}</span>
              <input
                type="file"
                accept=".pdf,.docx,.txt"
                style={{ display: "none" }}
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>
          </div>
        )}

        {tab === "text" && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
              <label className="field-label" style={{ margin: 0 }}>Resume Plain Text</label>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  setResumeText(
                    "Priya Patel\npriya@example.com | +91 9876543210 | linkedin.com/in/priyapatel | github.com/priyapatel\n\nSUMMARY\nBackend Engineer with 3+ years building Python, FastAPI, MongoDB, and Docker microservices.\n\nSKILLS\nPython, FastAPI, MongoDB, PostgreSQL, Docker, REST API, Git, AWS\n\nEXPERIENCE\nSoftware Engineer | FinScale | 2023 - Present\n- Architected FastAPI microservices serving 50,000+ daily requests and cut p95 latency by 42%.\n- Automated Docker CI/CD workflows reducing deployment time by 60%.\n\nEDUCATION\nB.Tech CSE | NIT Surat | 2023"
                  )
                }
              >
                Fill Sample Resume
              </button>
            </div>
            <textarea
              className="textarea"
              style={{ minHeight: 170 }}
              value={resumeText}
              onChange={(e) => setResumeText(e.target.value)}
              placeholder="Paste your full resume text here..."
            />
          </div>
        )}

        {tab === "builder" && (
          <div style={{ marginBottom: 16 }}>
            <label className="field-label">Select Saved Resume</label>
            {user ? (
              <select className="select" value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)}>
                {resumes.length === 0 && <option value="">No saved resumes found</option>}
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.template})
                  </option>
                ))}
              </select>
            ) : (
              <p style={{ color: "var(--amber)", margin: 0 }}>Sign in or click "1-Click Demo" in the top bar to scan saved builder resumes.</p>
            )}
          </div>
        )}

        {tab === "compare" && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <span style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                Measure exact ATS uplift between a draft and your optimized resume.
              </span>
              <button type="button" className="btn btn-secondary btn-sm" onClick={loadSampleComparison}>
                Load Demo Comparison
              </button>
            </div>
            <div className="two-col">
              <div>
                <label className="field-label">Before (Draft Text)</label>
                <textarea
                  className="textarea"
                  style={{ minHeight: 160 }}
                  value={beforeText}
                  onChange={(e) => setBeforeText(e.target.value)}
                  placeholder="Paste original draft resume..."
                />
              </div>
              <div>
                <label className="field-label">After (Optimized Text)</label>
                <textarea
                  className="textarea"
                  style={{ minHeight: 160 }}
                  value={afterText}
                  onChange={(e) => setAfterText(e.target.value)}
                  placeholder="Paste improved resume..."
                />
              </div>
            </div>
          </div>
        )}

        <button className="btn btn-primary" type="submit" disabled={loading}>
          {tab === "compare" ? <GitCompare size={17} /> : <ScanSearch size={17} />}
          <span>{loading ? "Analyzing..." : tab === "compare" ? "Compare ATS Scores" : "Run ATS Analysis"}</span>
        </button>
      </form>

      {/* Compare Output */}
      {compareResult && (
        <div className="glass-card" style={{ padding: 24, marginBottom: 24 }}>
          <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 16, marginBottom: 20 }}>
            <div>
              <div className="pill pill-green" style={{ marginBottom: 8 }}>
                <ArrowUpRight size={14} />
                <span>{compareResult.score_delta >= 0 ? `+${compareResult.score_delta}` : compareResult.score_delta} Points Uplift</span>
              </div>
              <h2 style={{ fontSize: "1.45rem" }}>{compareResult.summary}</h2>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
              <div style={{ textAlign: "center" }}>
                <div className="field-label">Before</div>
                <div style={{ fontSize: "2rem", fontWeight: 800, color: "#fda4af" }}>{compareResult.before_score}</div>
              </div>
              <span style={{ fontSize: "1.5rem", color: "var(--text-muted)" }}>→</span>
              <div style={{ textAlign: "center" }}>
                <div className="field-label">After</div>
                <div style={{ fontSize: "2rem", fontWeight: 800, color: "#6ee7b7" }}>{compareResult.after_score}</div>
              </div>
            </div>
          </div>

          <div className="two-col">
            <div>
              <h3 style={{ fontSize: "1.05rem", marginBottom: 10 }}>Category Breakdown Delta</h3>
              <div style={{ display: "grid", gap: 10 }}>
                {compareResult.category_deltas.map((cd) => (
                  <div key={cd.category} style={{ padding: 12, borderRadius: 10, background: "rgba(6,10,26,0.6)", border: "1px solid var(--border-subtle)" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.88rem" }}>
                      <strong>{cd.category}</strong>
                      <span className={`pill ${cd.delta >= 0 ? "pill-green" : "pill-red"}`}>
                        {cd.before_score} → {cd.after_score} / {cd.max_score} ({cd.delta >= 0 ? `+${cd.delta}` : cd.delta})
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h3 style={{ fontSize: "1.05rem", marginBottom: 10 }}>Newly Matched Keywords</h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 16 }}>
                {compareResult.newly_matched_keywords.length > 0 ? (
                  compareResult.newly_matched_keywords.map((k) => (
                    <span key={k} className="pill pill-green">+ {k}</span>
                  ))
                ) : (
                  <span style={{ color: "var(--text-secondary)" }}>None</span>
                )}
              </div>
              <h3 style={{ fontSize: "1.05rem", marginBottom: 10 }}>Still Missing</h3>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {compareResult.still_missing_keywords.map((k) => (
                  <span key={k} className="pill pill-red">{k}</span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Full ATS Report Output */}
      {report && (
        <div style={{ display: "grid", gap: 20 }}>
          <div className="glass-card" style={{ padding: 24, display: "grid", gridTemplateColumns: "200px 1fr", gap: 24, alignItems: "center" }}>
            <ScoreOrb3D score={report.overall_score} grade={report.grade} />
            <div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 10 }}>
                <span className="pill pill-cyan">{report.word_count} words (~{report.estimated_pages} pages)</span>
                {report.target_role && <span className="pill pill-indigo">{report.target_role}</span>}
                <span className="pill pill-green">AI: {report.ai_provider}</span>
              </div>
              <h2 style={{ fontSize: "1.45rem", marginBottom: 8 }}>{report.summary_verdict}</h2>

              <div style={{ display: "grid", gap: 10, marginTop: 14 }}>
                {report.score_breakdown.map((cat) => (
                  <div key={cat.name}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginBottom: 4 }}>
                      <span>
                        <strong>{cat.name}</strong> — <span style={{ color: "var(--text-secondary)" }}>{cat.summary}</span>
                      </span>
                      <span style={{ fontFamily: "var(--font-mono)", fontWeight: 700 }}>
                        {cat.score}/{cat.max_score}
                      </span>
                    </div>
                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{
                          width: `${cat.percentage}%`,
                          background: cat.percentage >= 80 ? "#10b981" : cat.percentage >= 60 ? "#22d3ee" : "#f59e0b",
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="two-col">
            <div className="glass-card" style={{ padding: 22 }}>
              <h3 style={{ fontSize: "1.1rem", marginBottom: 12 }}>
                Keyword Match ({report.keyword_analysis.match_percentage}%)
              </h3>
              <div className="field-label">Matched Keywords</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 7, marginBottom: 14 }}>
                {report.keyword_analysis.matched_keywords.map((kw) => (
                  <span key={kw} className="pill pill-green">{kw}</span>
                ))}
              </div>
              <div className="field-label">Missing Keywords</div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 7, marginBottom: 14 }}>
                {report.keyword_analysis.missing_keywords.length > 0 ? (
                  report.keyword_analysis.missing_keywords.map((kw) => (
                    <span key={kw} className="pill pill-red">{kw}</span>
                  ))
                ) : (
                  <span style={{ color: "#6ee7b7", fontSize: "0.86rem" }}>No critical missing keywords!</span>
                )}
              </div>
              {report.keyword_analysis.extra_skills_found.length > 0 && (
                <>
                  <div className="field-label">Bonus Skills Detected</div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 7 }}>
                    {report.keyword_analysis.extra_skills_found.slice(0, 12).map((kw) => (
                      <span key={kw} className="pill pill-indigo">{kw}</span>
                    ))}
                  </div>
                </>
              )}
            </div>

            <div className="glass-card" style={{ padding: 22 }}>
              <h3 style={{ fontSize: "1.1rem", marginBottom: 12 }}>Formatting & Impact Checks</h3>
              <div style={{ display: "grid", gap: 9, marginBottom: 14 }}>
                {report.formatting_checks.map((fc) => (
                  <div key={fc.check} style={{ display: "flex", alignItems: "flex-start", gap: 9, fontSize: "0.86rem" }}>
                    {fc.passed ? <CheckCircle2 size={17} color="#10b981" style={{ flexShrink: 0, marginTop: 2 }} /> : <XCircle size={17} color="#f43f5e" style={{ flexShrink: 0, marginTop: 2 }} />}
                    <div>
                      <strong>{fc.check}:</strong> <span style={{ color: "var(--text-secondary)" }}>{fc.message}</span>
                    </div>
                  </div>
                ))}
              </div>
              <div style={{ paddingTop: 12, borderTop: "1px solid var(--border-subtle)", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                Quantified bullets: <strong>{report.impact_analysis.quantified_bullets_count}/{report.impact_analysis.total_bullets_count}</strong> ({report.impact_analysis.quantification_rate}%) • Strong verbs: <strong>{report.impact_analysis.strong_verbs_found.length}</strong>
              </div>
            </div>
          </div>

          <div className="two-col">
            <div className="glass-card" style={{ padding: 22 }}>
              <h3 style={{ fontSize: "1.1rem", marginBottom: 12 }}>Prioritized Recommendations</h3>
              <div style={{ display: "grid", gap: 10 }}>
                {report.recommendations.map((rec, i) => (
                  <div key={i} style={{ padding: 12, borderRadius: 10, background: "rgba(6,10,26,0.6)", border: "1px solid var(--border-subtle)" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                      <span className={`pill ${rec.priority === "high" ? "pill-red" : rec.priority === "medium" ? "pill-amber" : "pill-cyan"}`}>
                        {rec.priority}
                      </span>
                      <strong>{rec.title}</strong>
                    </div>
                    <p style={{ margin: 0, fontSize: "0.85rem", color: "var(--text-secondary)" }}>{rec.suggestion}</p>
                  </div>
                ))}
              </div>
            </div>

            {report.ai_feedback && (
              <div className="glass-card" style={{ padding: 22 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
                  <Sparkles size={18} color="#22d3ee" />
                  <h3 style={{ fontSize: "1.1rem" }}>AI Recruiter Feedback</h3>
                </div>
                {report.ai_feedback.top_strengths && (
                  <>
                    <div className="field-label">Top Strengths</div>
                    <ul style={{ margin: "0 0 12px", paddingLeft: 18, color: "#a7f3d0", fontSize: "0.86rem" }}>
                      {report.ai_feedback.top_strengths.map((s, idx) => <li key={idx}>{s}</li>)}
                    </ul>
                  </>
                )}
                {report.ai_feedback.critical_gaps && (
                  <>
                    <div className="field-label">Critical Gaps</div>
                    <ul style={{ margin: "0 0 12px", paddingLeft: 18, color: "#fecdd3", fontSize: "0.86rem" }}>
                      {report.ai_feedback.critical_gaps.map((g, idx) => <li key={idx}>{g}</li>)}
                    </ul>
                  </>
                )}
                {report.ai_feedback.quick_wins && (
                  <>
                    <div className="field-label">Quick Wins</div>
                    <ul style={{ margin: 0, paddingLeft: 18, color: "var(--text-secondary)", fontSize: "0.86rem" }}>
                      {report.ai_feedback.quick_wins.map((w, idx) => <li key={idx}>{w}</li>)}
                    </ul>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
