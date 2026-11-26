import { useEffect, useState } from "react";
import { Download, FilePlus2, FileUp, Plus, Save, ScanSearch, Share2, Sparkles, Trash2, Wand2, Zap } from "lucide-react";
import { ResumePreviewPaper } from "../components/ResumePreviewPaper";
import { api } from "../services/api";
import type { ATSReportResponse, ResumeData, ResumeResponse, TemplateId, UserPublic } from "../types/api";

interface BuilderPageProps {
  user: UserPublic | null;
  initialResumeId: string | null;
  onQuickDemo: () => Promise<void>;
  onOpenAuth: () => void;
  notify: (msg: string, isError?: boolean) => void;
}

const EMPTY_RESUME: ResumeData = {
  title: "Untitled ATS Resume",
  template: "modern",
  target_role: "fullstack_developer",
  personal_info: {
    full_name: "",
    email: "",
    phone: "",
    location: "",
    linkedin: "",
    github: "",
    portfolio: "",
    headline: "",
  },
  summary: "",
  experience: [],
  education: [],
  projects: [],
  skills: [{ category: "Technical Skills", items: [] }],
  certifications: [],
  achievements: [],
  languages: [],
};

export function BuilderPage({
  user,
  initialResumeId,
  onQuickDemo,
  onOpenAuth,
  notify,
}: BuilderPageProps) {
  const [resumes, setResumes] = useState<ResumeResponse[]>([]);
  const [activeId, setActiveId] = useState<string | null>(initialResumeId);
  const [draft, setDraft] = useState<ResumeData>(EMPTY_RESUME);
  const [isPublic, setIsPublic] = useState(false);
  const [shareSlug, setShareSlug] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [atsScore, setAtsScore] = useState<ATSReportResponse | null>(null);

  const loadList = async (selectId?: string | null) => {
    if (!user) return;
    try {
      const list = await api.listResumes();
      setResumes(list);
      const targetId = selectId || activeId || list[0]?.id || null;
      const found = list.find((r) => r.id === targetId);
      if (found) {
        setActiveId(found.id);
        const { id: _id, user_id: _uid, last_ats_score: _las, is_public, share_slug, created_at: _c, updated_at: _u, ...rest } = found;
        setDraft(rest);
        setIsPublic(is_public);
        setShareSlug(share_slug);
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to load resumes", true);
    }
  };

  useEffect(() => {
    if (user) {
      loadList(initialResumeId);
    }
  }, [user?.id, initialResumeId]);

  const handleSave = async (): Promise<string | null> => {
    if (!user) {
      onOpenAuth();
      return null;
    }
    setSaving(true);
    try {
      if (activeId) {
        const updated = await api.updateResume(activeId, draft);
        notify("Resume saved!");
        await loadList(updated.id);
        return updated.id;
      } else {
        const created = await api.createResume(draft);
        notify("Resume created!");
        await loadList(created.id);
        return created.id;
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to save resume", true);
      return null;
    } finally {
      setSaving(false);
    }
  };

  const handleNewDraft = () => {
    setActiveId(null);
    setDraft(EMPTY_RESUME);
    setIsPublic(false);
    setShareSlug(null);
    setAtsScore(null);
  };

  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!user) {
      onOpenAuth();
      return;
    }
    try {
      const imported = await api.importResumeFile(file);
      notify(`Imported '${imported.title}' into builder!`);
      await loadList(imported.id);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to import resume", true);
    }
  };

  const handleRunAts = async () => {
    const id = await handleSave();
    if (!id) return;
    try {
      const rep = await api.analyzeBuilderResume(id, { include_ai_feedback: true });
      setAtsScore(rep);
      notify(`Builder ATS Check: ${rep.overall_score}/100 (Grade ${rep.grade})`);
    } catch (err) {
      notify(err instanceof Error ? err.message : "ATS scan failed", true);
    }
  };

  const handleShare = async () => {
    const id = activeId || (await handleSave());
    if (!id) return;
    try {
      const res = await api.toggleShareResume(id, !isPublic);
      setIsPublic(res.is_public);
      setShareSlug(res.share_slug);
      if (res.is_public && res.share_slug) {
        const url = `${window.location.origin}/#/public/${res.share_slug}`;
        navigator.clipboard?.writeText(url).catch(() => undefined);
        notify("Public share link copied to clipboard!");
      } else {
        notify("Public sharing disabled.");
      }
    } catch (err) {
      notify(err instanceof Error ? err.message : "Share toggle failed", true);
    }
  };

  const handleAiSummary = async () => {
    try {
      const allSkills = draft.skills.flatMap((s) => s.items).filter(Boolean);
      const res = await api.generateSummary({
        target_role: draft.personal_info.headline || draft.target_role || "Software Engineer",
        skills: allSkills,
        experience_years: Math.max(1, draft.experience.length),
      });
      setDraft({ ...draft, summary: res.summary });
      notify(`Generated AI summary (${res.provider_used})!`);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Summary generation failed", true);
    }
  };

  const handleEnhanceExpBullets = async (expIdx: number) => {
    const bullets = draft.experience[expIdx]?.bullets.filter(Boolean) || [];
    if (bullets.length === 0) {
      notify("Add at least one bullet first.", true);
      return;
    }
    try {
      const res = await api.enhanceBullets({
        bullets,
        role: draft.experience[expIdx].role || draft.target_role,
      });
      const nextExp = [...draft.experience];
      nextExp[expIdx] = {
        ...nextExp[expIdx],
        bullets: res.enhanced.map((item) => item.improved),
      };
      setDraft({ ...draft, experience: nextExp });
      notify("Bullets enhanced with strong action verbs & metrics!");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Bullet enhancement failed", true);
    }
  };

  return (
    <div className="container page-wrap">
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: "2rem" }}>Live Resume Builder & PDF Studio</h1>
          <p style={{ color: "var(--text-secondary)", margin: "6px 0 0" }}>
            Edit sections on the left and watch the ATS-safe A4 template render live on the right.
          </p>
        </div>

        {!user && (
          <button className="btn btn-cyan" onClick={onQuickDemo}>
            <Zap size={16} />
            <span>Load Demo Resumes</span>
          </button>
        )}
      </div>

      {/* Top Toolbar */}
      <div
        className="glass-card"
        style={{
          padding: 14,
          marginBottom: 20,
          display: "flex",
          flexWrap: "wrap",
          gap: 10,
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center" }}>
          {user && resumes.length > 0 && (
            <select
              className="select"
              style={{ width: 220 }}
              value={activeId || ""}
              onChange={(e) => loadList(e.target.value)}
            >
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title}
                </option>
              ))}
            </select>
          )}
          <button className="btn btn-secondary btn-sm" onClick={handleNewDraft}>
            <FilePlus2 size={14} />
            <span>New</span>
          </button>
          <label className="btn btn-secondary btn-sm" style={{ cursor: "pointer" }}>
            <FileUp size={14} />
            <span>Import PDF/DOCX</span>
            <input type="file" accept=".pdf,.docx,.txt" style={{ display: "none" }} onChange={handleImportFile} />
          </label>
          <select
            className="select"
            style={{ width: 140 }}
            value={draft.template}
            onChange={(e) => setDraft({ ...draft, template: e.target.value as TemplateId })}
          >
            <option value="classic">Classic ATS</option>
            <option value="modern">Modern Blue</option>
            <option value="minimal">Minimal 1-Page</option>
          </select>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <button className="btn btn-primary btn-sm" onClick={handleSave} disabled={saving}>
            <Save size={14} />
            <span>{saving ? "Saving..." : "Save"}</span>
          </button>
          <button className="btn btn-cyan btn-sm" onClick={handleRunAts}>
            <ScanSearch size={14} />
            <span>ATS Check</span>
          </button>
          {activeId && (
            <>
              <button className="btn btn-secondary btn-sm" onClick={() => api.downloadResumePdf(activeId, draft.title, draft.template)}>
                <Download size={14} />
                <span>PDF</span>
              </button>
              <button className="btn btn-secondary btn-sm" onClick={() => api.downloadResumeTxt(activeId, draft.title)}>
                <span>TXT</span>
              </button>
              <button className="btn btn-secondary btn-sm" onClick={handleShare}>
                <Share2 size={14} />
                <span>{isPublic ? "Shared" : "Share"}</span>
              </button>
            </>
          )}
        </div>
      </div>

      {atsScore && (
        <div className="glass-card" style={{ padding: 14, marginBottom: 18, display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
          <div>
            <span className={`pill ${atsScore.overall_score >= 80 ? "pill-green" : "pill-amber"}`}>
              ATS Score: {atsScore.overall_score}/100 (Grade {atsScore.grade})
            </span>{" "}
            <span style={{ color: "var(--text-secondary)", fontSize: "0.88rem", marginLeft: 8 }}>
              {atsScore.summary_verdict}
            </span>
          </div>
          {isPublic && shareSlug && (
            <a className="pill pill-cyan" href={`#/public/${shareSlug}`}>
              Open Public Link
            </a>
          )}
        </div>
      )}

      {/* Split Editor + Live Preview */}
      <div className="builder-layout">
        <div style={{ display: "grid", gap: 16 }}>
          {/* Meta & Personal Info */}
          <div className="glass-card" style={{ padding: 20 }}>
            <h3 style={{ fontSize: "1.08rem", marginBottom: 12 }}>Resume Header & Contact</h3>
            <div className="two-col" style={{ gap: 12 }}>
              <div>
                <label className="field-label">Resume Title</label>
                <input
                  className="input"
                  value={draft.title}
                  onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                />
              </div>
              <div>
                <label className="field-label">Full Name</label>
                <input
                  className="input"
                  value={draft.personal_info.full_name}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, full_name: e.target.value } })}
                />
              </div>
              <div>
                <label className="field-label">Headline</label>
                <input
                  className="input"
                  value={draft.personal_info.headline}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, headline: e.target.value } })}
                  placeholder="Backend Developer | Python & FastAPI"
                />
              </div>
              <div>
                <label className="field-label">Email</label>
                <input
                  className="input"
                  value={draft.personal_info.email}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, email: e.target.value } })}
                />
              </div>
              <div>
                <label className="field-label">Phone</label>
                <input
                  className="input"
                  value={draft.personal_info.phone}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, phone: e.target.value } })}
                />
              </div>
              <div>
                <label className="field-label">Location</label>
                <input
                  className="input"
                  value={draft.personal_info.location}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, location: e.target.value } })}
                />
              </div>
              <div>
                <label className="field-label">LinkedIn</label>
                <input
                  className="input"
                  value={draft.personal_info.linkedin}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, linkedin: e.target.value } })}
                />
              </div>
              <div>
                <label className="field-label">GitHub</label>
                <input
                  className="input"
                  value={draft.personal_info.github}
                  onChange={(e) => setDraft({ ...draft, personal_info: { ...draft.personal_info, github: e.target.value } })}
                />
              </div>
            </div>
          </div>

          {/* Summary */}
          <div className="glass-card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <h3 style={{ fontSize: "1.08rem" }}>Professional Summary</h3>
              <button className="btn btn-secondary btn-sm" onClick={handleAiSummary}>
                <Sparkles size={14} />
                <span>AI Generate</span>
              </button>
            </div>
            <textarea
              className="textarea"
              value={draft.summary}
              onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
              placeholder="Write a 2-3 sentence ATS-optimized summary..."
            />
          </div>

          {/* Skills */}
          <div className="glass-card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 style={{ fontSize: "1.08rem" }}>Skills</h3>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() => setDraft({ ...draft, skills: [...draft.skills, { category: "Tools", items: [] }] })}
              >
                <Plus size={14} />
                <span>Add Category</span>
              </button>
            </div>
            <div style={{ display: "grid", gap: 10 }}>
              {draft.skills.map((grp, idx) => (
                <div key={idx} style={{ display: "grid", gridTemplateColumns: "0.4fr 0.6fr auto", gap: 8 }}>
                  <input
                    className="input"
                    value={grp.category}
                    onChange={(e) => {
                      const next = [...draft.skills];
                      next[idx] = { ...grp, category: e.target.value };
                      setDraft({ ...draft, skills: next });
                    }}
                    placeholder="Category"
                  />
                  <input
                    className="input"
                    value={grp.items.join(", ")}
                    onChange={(e) => {
                      const next = [...draft.skills];
                      next[idx] = { ...grp, items: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) };
                      setDraft({ ...draft, skills: next });
                    }}
                    placeholder="Python, FastAPI, Docker"
                  />
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => setDraft({ ...draft, skills: draft.skills.filter((_, i) => i !== idx) })}
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Experience */}
          <div className="glass-card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 style={{ fontSize: "1.08rem" }}>Experience</h3>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  setDraft({
                    ...draft,
                    experience: [
                      ...draft.experience,
                      { company: "", role: "", location: "", start_date: "", end_date: "", current: false, bullets: [""] },
                    ],
                  })
                }
              >
                <Plus size={14} />
                <span>Add Role</span>
              </button>
            </div>
            <div style={{ display: "grid", gap: 14 }}>
              {draft.experience.map((exp, idx) => (
                <div key={idx} style={{ padding: 14, borderRadius: 12, background: "rgba(6,10,26,0.55)", border: "1px solid var(--border-subtle)" }}>
                  <div className="two-col" style={{ gap: 8, marginBottom: 8 }}>
                    <input
                      className="input"
                      placeholder="Role Title"
                      value={exp.role}
                      onChange={(e) => {
                        const next = [...draft.experience];
                        next[idx] = { ...exp, role: e.target.value };
                        setDraft({ ...draft, experience: next });
                      }}
                    />
                    <input
                      className="input"
                      placeholder="Company"
                      value={exp.company}
                      onChange={(e) => {
                        const next = [...draft.experience];
                        next[idx] = { ...exp, company: e.target.value };
                        setDraft({ ...draft, experience: next });
                      }}
                    />
                    <input
                      className="input"
                      placeholder="Start (e.g. Jan 2024)"
                      value={exp.start_date}
                      onChange={(e) => {
                        const next = [...draft.experience];
                        next[idx] = { ...exp, start_date: e.target.value };
                        setDraft({ ...draft, experience: next });
                      }}
                    />
                    <input
                      className="input"
                      placeholder="End (or leave empty if current)"
                      value={exp.end_date}
                      onChange={(e) => {
                        const next = [...draft.experience];
                        next[idx] = { ...exp, end_date: e.target.value };
                        setDraft({ ...draft, experience: next });
                      }}
                    />
                  </div>
                  <label className="field-label">Bullets (one per line)</label>
                  <textarea
                    className="textarea"
                    style={{ minHeight: 80 }}
                    value={exp.bullets.join("\n")}
                    onChange={(e) => {
                      const next = [...draft.experience];
                      next[idx] = { ...exp, bullets: e.target.value.split("\n") };
                      setDraft({ ...draft, experience: next });
                    }}
                  />
                  <div style={{ display: "flex", justifyContent: "space-between", marginTop: 8 }}>
                    <button className="btn btn-secondary btn-sm" onClick={() => handleEnhanceExpBullets(idx)}>
                      <Wand2 size={14} />
                      <span>AI Enhance Bullets</span>
                    </button>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={() => setDraft({ ...draft, experience: draft.experience.filter((_, i) => i !== idx) })}
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Projects & Education */}
          <div className="glass-card" style={{ padding: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
              <h3 style={{ fontSize: "1.08rem" }}>Projects</h3>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  setDraft({
                    ...draft,
                    projects: [...draft.projects, { name: "", tech_stack: [], link: "", start_date: "", end_date: "", bullets: [""] }],
                  })
                }
              >
                <Plus size={14} />
                <span>Add Project</span>
              </button>
            </div>
            {draft.projects.map((p, idx) => (
              <div key={idx} style={{ padding: 12, borderRadius: 10, background: "rgba(6,10,26,0.55)", border: "1px solid var(--border-subtle)", marginBottom: 10 }}>
                <div className="two-col" style={{ gap: 8, marginBottom: 8 }}>
                  <input
                    className="input"
                    placeholder="Project Name"
                    value={p.name}
                    onChange={(e) => {
                      const next = [...draft.projects];
                      next[idx] = { ...p, name: e.target.value };
                      setDraft({ ...draft, projects: next });
                    }}
                  />
                  <input
                    className="input"
                    placeholder="Tech Stack (comma separated)"
                    value={p.tech_stack.join(", ")}
                    onChange={(e) => {
                      const next = [...draft.projects];
                      next[idx] = { ...p, tech_stack: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) };
                      setDraft({ ...draft, projects: next });
                    }}
                  />
                </div>
                <textarea
                  className="textarea"
                  style={{ minHeight: 65 }}
                  placeholder="Project impact bullets (one per line)"
                  value={p.bullets.join("\n")}
                  onChange={(e) => {
                    const next = [...draft.projects];
                    next[idx] = { ...p, bullets: e.target.value.split("\n") };
                    setDraft({ ...draft, projects: next });
                  }}
                />
              </div>
            ))}

            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", margin: "16px 0 10px" }}>
              <h3 style={{ fontSize: "1.08rem" }}>Education</h3>
              <button
                className="btn btn-secondary btn-sm"
                onClick={() =>
                  setDraft({
                    ...draft,
                    education: [
                      ...draft.education,
                      { institution: "", degree: "", field_of_study: "", location: "", start_date: "", end_date: "", gpa: "", highlights: [] },
                    ],
                  })
                }
              >
                <Plus size={14} />
                <span>Add Education</span>
              </button>
            </div>
            {draft.education.map((edu, idx) => (
              <div key={idx} className="two-col" style={{ gap: 8, marginBottom: 8 }}>
                <input
                  className="input"
                  placeholder="Institution"
                  value={edu.institution}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, institution: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <input
                  className="input"
                  placeholder="Degree (e.g. B.Tech)"
                  value={edu.degree}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, degree: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <input
                  className="input"
                  placeholder="Field of Study"
                  value={edu.field_of_study}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, field_of_study: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
                <input
                  className="input"
                  placeholder="Graduation Year / GPA"
                  value={edu.end_date}
                  onChange={(e) => {
                    const next = [...draft.education];
                    next[idx] = { ...edu, end_date: e.target.value };
                    setDraft({ ...draft, education: next });
                  }}
                />
              </div>
            ))}
          </div>
        </div>

        {/* Live A4 Paper Preview */}
        <div style={{ position: "sticky", top: 86 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <span className="pill pill-cyan">Live A4 ATS Preview ({draft.template})</span>
            <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>Matches exported PDF layout</span>
          </div>
          <ResumePreviewPaper resume={draft} />
        </div>
      </div>
    </div>
  );
}
