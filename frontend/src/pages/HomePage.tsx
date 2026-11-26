import { ArrowRight, CheckCircle2, FileText, ScanSearch, Share2, Sparkles, Wand2, Zap } from "lucide-react";
import { Hero3DCanvas } from "../components/three/Hero3DCanvas";
import type { AppPage } from "../components/Navbar";

interface HomePageProps {
  onNavigate: (page: AppPage) => void;
  onQuickDemo: () => Promise<void>;
  demoLoading: boolean;
}

export function HomePage({ onNavigate, onQuickDemo, demoLoading }: HomePageProps) {
  const features = [
    {
      icon: <ScanSearch size={22} color="#22d3ee" />,
      title: "100-Point ATS Engine",
      desc: "Upload PDF/DOCX/TXT or paste text to inspect keyword match, impact metrics, action verbs, and formatting hygiene.",
    },
    {
      icon: <FileText size={22} color="#818cf8" />,
      title: "Live Builder & PDF Export",
      desc: "Edit structured sections with instant A4 preview across Classic, Modern, and Minimal 100% ATS-safe templates.",
    },
    {
      icon: <Wand2 size={22} color="#6ee7b7" />,
      title: "AI Career Studio",
      desc: "Rewrite weak bullets, generate summaries, craft tailored cover letters, and practice role-specific interview Q&As.",
    },
    {
      icon: <Sparkles size={22} color="#fcd34d" />,
      title: "Before vs After Compare",
      desc: "Prove resume improvement live with exact +score_delta and newly matched keywords against any job description.",
    },
    {
      icon: <Share2 size={22} color="#f472b6" />,
      title: "Public Shareable Links",
      desc: "Toggle a public slug for any resume so recruiters and hackathon judges can view and download its PDF instantly.",
    },
    {
      icon: <CheckCircle2 size={22} color="#34d399" />,
      title: "Smart File Import",
      desc: "Already have a PDF or DOCX resume? Import it straight into editable builder sections in one click.",
    },
  ];

  return (
    <div className="container page-wrap">
      <section className="hero-grid">
        <div>
          <div className="eyebrow">
            <Sparkles size={14} />
            <span>Powered by FastAPI • Three.js 3D • Hybrid AI</span>
          </div>
          <h1 className="hero-title">
            Build Resumes That <span className="gradient-text">Beat Every ATS Filter</span>
          </h1>
          <p className="hero-subtitle">
            Craft single-column ATS-ready PDFs, benchmark your score against real job descriptions, compare
            Before/After uplift, and generate cover letters & interview prep in one unified workspace.
          </p>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 12, marginBottom: 24 }}>
            <button className="btn btn-cyan" onClick={onQuickDemo} disabled={demoLoading}>
              <Zap size={17} />
              <span>{demoLoading ? "Seeding Demo..." : "Launch 1-Click Hackathon Demo"}</span>
            </button>
            <button className="btn btn-primary" onClick={() => onNavigate("ats")}>
              <ScanSearch size={17} />
              <span>Check ATS Score</span>
            </button>
            <button className="btn btn-secondary" onClick={() => onNavigate("builder")}>
              <span>Open Resume Builder</span>
              <ArrowRight size={16} />
            </button>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
            <span className="pill pill-green">PDF / DOCX / TXT Parser</span>
            <span className="pill pill-cyan">3 ATS Templates</span>
            <span className="pill pill-indigo">Interactive 3D Hologram</span>
          </div>
        </div>

        <Hero3DCanvas />
      </section>

      <section style={{ marginTop: 28 }}>
        <div className="page-header" style={{ marginBottom: 14 }}>
          <div>
            <h2 style={{ fontSize: "1.6rem" }}>Everything Needed to Go From Draft to Offer</h2>
            <p style={{ color: "var(--text-secondary)", margin: "6px 0 0" }}>
              Every card below is wired directly to the live FastAPI backend.
            </p>
          </div>
        </div>

        <div className="features-grid">
          {features.map((f) => (
            <div key={f.title} className="glass-card glass-card-hover" style={{ padding: 22 }}>
              <div
                style={{
                  width: 44,
                  height: 44,
                  borderRadius: 12,
                  display: "grid",
                  placeItems: "center",
                  background: "rgba(255,255,255,0.05)",
                  border: "1px solid var(--border-subtle)",
                  marginBottom: 14,
                }}
              >
                {f.icon}
              </div>
              <h3 style={{ fontSize: "1.08rem", marginBottom: 8 }}>{f.title}</h3>
              <p style={{ margin: 0, color: "var(--text-secondary)", fontSize: "0.9rem", lineHeight: 1.55 }}>
                {f.desc}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
