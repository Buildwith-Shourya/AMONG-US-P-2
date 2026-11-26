import { useEffect, useState } from "react";
import { Copy, Download, Edit3, ExternalLink, FilePlus2, ScanSearch, Share2, Trash2, TrendingUp, Zap } from "lucide-react";
import { ScoreOrb3D } from "../components/three/ScoreOrb3D";
import type { AppPage } from "../components/Navbar";
import { api } from "../services/api";
import type { ATSReportResponse, DashboardStats, ResumeResponse, UserPublic } from "../types/api";

interface DashboardPageProps {
  user: UserPublic | null;
  onNavigate: (page: AppPage) => void;
  onEditResume: (resumeId: string) => void;
  onQuickDemo: () => Promise<void>;
  onOpenAuth: () => void;
  notify: (msg: string, isError?: boolean) => void;
}

export function DashboardPage({
  user,
  onNavigate,
  onEditResume,
  onQuickDemo,
  onOpenAuth,
  notify,
}: DashboardPageProps) {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [resumes, setResumes] = useState<ResumeResponse[]>([]);
  const [history, setHistory] = useState<ATSReportResponse[]>([]);
  const [loading, setLoading] = useState(false);

  const loadAll = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const [s, r, h] = await Promise.all([api.getDashboardStats(), api.listResumes(), api.getAtsHistory()]);
      setStats(s);
      setResumes(r);
      setHistory(h);
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to load dashboard", true);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user?.id]);

  if (!user) {
    return (
      <div className="container page-wrap">
        <div className="glass-card" style={{ padding: 42, textAlign: "center", maxWidth: 620, margin: "40px auto" }}>
          <h2 style={{ fontSize: "1.65rem", marginBottom: 10 }}>Sign In to Access Your Dashboard</h2>
          <p style={{ color: "var(--text-secondary)", marginBottom: 24 }}>
            Track ATS score trends, manage multiple resume drafts, toggle public share links, and review past scans.
          </p>
          <div style={{ display: "flex", justifyContent: "center", gap: 12, flexWrap: "wrap" }}>
            <button className="btn btn-cyan" onClick={onQuickDemo}>
              <Zap size={16} />
              <span>1-Click Hackathon Demo</span>
            </button>
            <button className="btn btn-primary" onClick={onOpenAuth}>
              Sign In / Register
            </button>
          </div>
        </div>
      </div>
    );
  }

  const handleToggleShare = async (resume: ResumeResponse) => {
    try {
      const res = await api.toggleShareResume(resume.id, !resume.is_public);
      notify(res.is_public ? "Public share link enabled!" : "Public sharing disabled.");
      if (res.is_public && res.share_slug) {
        const shareUrl = `${window.location.origin}/#/public/${res.share_slug}`;
        navigator.clipboard?.writeText(shareUrl).catch(() => undefined);
      }
      await loadAll();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to update share status", true);
    }
  };

  const handleDuplicate = async (id: string) => {
    try {
      await api.duplicateResume(id);
      notify("Resume duplicated!");
      await loadAll();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to duplicate", true);
    }
  };

  const handleDeleteResume = async (id: string) => {
    try {
      await api.deleteResume(id);
      notify("Resume deleted.");
      await loadAll();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to delete", true);
    }
  };

  const handleDeleteScan = async (id: string) => {
    try {
      await api.deleteAtsHistory(id);
      notify("Scan removed from history.");
      await loadAll();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to remove scan", true);
    }
  };

  return (
    <div className="container page-wrap">
      <div className="page-header">
        <div>
          <h1 style={{ fontSize: "2rem" }}>Command Dashboard</h1>
          <p style={{ color: "var(--text-secondary)", margin: "6px 0 0" }}>
            Signed in as <strong>{user.full_name}</strong> ({user.email})
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn btn-secondary" onClick={() => onNavigate("ats")}>
            <ScanSearch size={16} />
            <span>New ATS Scan</span>
          </button>
          <button className="btn btn-primary" onClick={() => onNavigate("builder")}>
            <FilePlus2 size={16} />
            <span>New Resume</span>
          </button>
        </div>
      </div>

      {/* KPIs */}
      <div className="kpi-grid">
        <div className="glass-card" style={{ padding: 20 }}>
          <div className="field-label">Saved Resumes</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "var(--font-display)" }}>
            {stats?.total_resumes ?? resumes.length}
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Across 3 ATS templates</div>
        </div>
        <div className="glass-card" style={{ padding: 20 }}>
          <div className="field-label">Total ATS Scans</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "var(--font-display)" }}>
            {stats?.total_ats_scans ?? history.length}
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Saved evaluation reports</div>
        </div>
        <div className="glass-card" style={{ padding: 20 }}>
          <div className="field-label">Average ATS Score</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "var(--font-display)", color: "var(--cyan)" }}>
            {stats?.average_ats_score ?? 0}%
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Latest: {stats?.latest_ats_score ?? "—"}</div>
        </div>
        <div className="glass-card" style={{ padding: 20 }}>
          <div className="field-label">Best ATS Score</div>
          <div style={{ fontSize: "2rem", fontWeight: 700, fontFamily: "var(--font-display)", color: "#6ee7b7" }}>
            {stats?.best_ats_score ?? "—"}
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>Personal peak score</div>
        </div>
      </div>

      {/* 3D Best Score Orb + Trend & Missing Skills */}
      <div className="two-col" style={{ marginBottom: 24 }}>
        <div className="glass-card" style={{ padding: 22, display: "grid", gridTemplateColumns: "180px 1fr", gap: 18, alignItems: "center" }}>
          <ScoreOrb3D score={stats?.best_ats_score ?? 0} label="BEST SCORE" />
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <TrendingUp size={18} color="#22d3ee" />
              <h3 style={{ fontSize: "1.1rem" }}>ATS Score Progression</h3>
            </div>
            {stats && stats.score_trend.length > 0 ? (
              <div style={{ display: "grid", gap: 10 }}>
                {stats.score_trend.map((pt) => (
                  <div key={pt.id}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.82rem", marginBottom: 4 }}>
                      <span style={{ color: "var(--text-secondary)" }}>{pt.source_name}</span>
                      <span style={{ fontFamily: "var(--font-mono)", fontWeight: 700 }}>
                        {pt.score}% ({pt.grade})
                      </span>
                    </div>
                    <div className="bar-track">
                      <div
                        className="bar-fill"
                        style={{
                          width: `${pt.score}%`,
                          background: pt.score >= 80 ? "#10b981" : pt.score >= 60 ? "#f59e0b" : "#f43f5e",
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                Run an ATS scan to visualize your score trend.
              </p>
            )}
          </div>
        </div>

        <div className="glass-card" style={{ padding: 22 }}>
          <h3 style={{ fontSize: "1.1rem", marginBottom: 12 }}>Top Recurring Missing Keywords</h3>
          {stats && stats.top_missing_skills.length > 0 ? (
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {stats.top_missing_skills.map((item) => (
                <span key={item.skill} className="pill pill-amber">
                  {item.skill} ×{item.count}
                </span>
              ))}
            </div>
          ) : (
            <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
              No recurring missing keywords detected yet!
            </p>
          )}
          <div style={{ marginTop: 18, paddingTop: 14, borderTop: "1px solid var(--border-subtle)" }}>
            <button className="btn btn-secondary btn-sm" onClick={() => onNavigate("ats")}>
              Compare Before vs After Resume
            </button>
          </div>
        </div>
      </div>

      {/* Resumes List */}
      <div className="glass-card" style={{ padding: 22, marginBottom: 24 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
          <h3 style={{ fontSize: "1.2rem" }}>Your Resumes ({resumes.length})</h3>
          {loading && <span style={{ color: "var(--text-secondary)", fontSize: "0.85rem" }}>Refreshing...</span>}
        </div>

        {resumes.length === 0 ? (
          <p style={{ color: "var(--text-secondary)" }}>No resumes yet. Create one in the Resume Builder!</p>
        ) : (
          <div style={{ display: "grid", gap: 12 }}>
            {resumes.map((r) => (
              <div
                key={r.id}
                style={{
                  padding: 16,
                  borderRadius: 14,
                  background: "rgba(6,10,26,0.65)",
                  border: "1px solid var(--border-subtle)",
                  display: "flex",
                  flexWrap: "wrap",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 12,
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <strong style={{ fontSize: "1.02rem" }}>{r.title}</strong>
                    <span className="pill pill-indigo">{r.template}</span>
                    {r.last_ats_score !== null && (
                      <span className={`pill ${r.last_ats_score >= 80 ? "pill-green" : "pill-amber"}`}>
                        ATS {r.last_ats_score}%
                      </span>
                    )}
                    {r.is_public && r.share_slug && <span className="pill pill-cyan">Public Link</span>}
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: 4 }}>
                    {r.personal_info.full_name || "No name"} • Updated {new Date(r.updated_at).toLocaleString()}
                  </div>
                </div>

                <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                  <button className="btn btn-primary btn-sm" onClick={() => onEditResume(r.id)}>
                    <Edit3 size={14} />
                    <span>Edit</span>
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={() => api.downloadResumePdf(r.id, r.title, r.template)}>
                    <Download size={14} />
                    <span>PDF</span>
                  </button>
                  <button className="btn btn-secondary btn-sm" onClick={() => handleToggleShare(r)}>
                    <Share2 size={14} />
                    <span>{r.is_public ? "Unshare" : "Share"}</span>
                  </button>
                  {r.is_public && r.share_slug && (
                    <a
                      className="btn btn-secondary btn-sm"
                      href={`#/public/${r.share_slug}`}
                      title="Open public shared view"
                    >
                      <ExternalLink size={14} />
                      <span>View Public</span>
                    </a>
                  )}
                  <button className="btn btn-secondary btn-sm" onClick={() => handleDuplicate(r.id)} title="Duplicate">
                    <Copy size={14} />
                  </button>
                  <button className="btn btn-danger btn-sm" onClick={() => handleDeleteResume(r.id)} title="Delete">
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recent ATS Scans */}
      <div className="glass-card" style={{ padding: 22 }}>
        <h3 style={{ fontSize: "1.2rem", marginBottom: 14 }}>Recent ATS Scan History ({history.length})</h3>
        {history.length === 0 ? (
          <p style={{ color: "var(--text-secondary)" }}>No ATS scans saved yet.</p>
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {history.map((scan) => (
              <div
                key={scan.id || scan.created_at}
                style={{
                  padding: 14,
                  borderRadius: 12,
                  background: "rgba(6,10,26,0.55)",
                  border: "1px solid var(--border-subtle)",
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  gap: 12,
                  flexWrap: "wrap",
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className={`pill ${scan.overall_score >= 80 ? "pill-green" : scan.overall_score >= 60 ? "pill-amber" : "pill-red"}`}>
                      {scan.overall_score}/100 ({scan.grade})
                    </span>
                    <strong>{scan.source_name || scan.source_type}</strong>
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: 4 }}>
                    Matched: {scan.keyword_analysis.matched_keywords.length} • Missing: {scan.keyword_analysis.missing_keywords.length} • {new Date(scan.created_at).toLocaleString()}
                  </div>
                </div>
                {scan.id && (
                  <button className="btn btn-danger btn-sm" onClick={() => handleDeleteScan(scan.id!)}>
                    <Trash2 size={14} />
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
