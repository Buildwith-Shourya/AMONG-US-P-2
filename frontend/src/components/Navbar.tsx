import { FileText, LayoutDashboard, LogIn, LogOut, ScanSearch, Sparkles, Wand2, Zap } from "lucide-react";
import type { HealthResponse, UserPublic } from "../types/api";

export type AppPage = "home" | "dashboard" | "ats" | "builder" | "ai" | "public";

interface NavbarProps {
  page: AppPage;
  onNavigate: (page: AppPage) => void;
  user: UserPublic | null;
  health: HealthResponse | null;
  onOpenAuth: () => void;
  onLogout: () => void;
  onQuickDemo: () => void;
  demoLoading: boolean;
}

export function Navbar({
  page,
  onNavigate,
  user,
  health,
  onOpenAuth,
  onLogout,
  onQuickDemo,
  demoLoading,
}: NavbarProps) {
  const navItems: { id: AppPage; label: string; icon: JSX.Element }[] = [
    { id: "home", label: "3D Overview", icon: <Sparkles size={15} /> },
    { id: "dashboard", label: "Dashboard", icon: <LayoutDashboard size={15} /> },
    { id: "ats", label: "ATS Checker", icon: <ScanSearch size={15} /> },
    { id: "builder", label: "Resume Builder", icon: <FileText size={15} /> },
    { id: "ai", label: "AI Studio", icon: <Wand2 size={15} /> },
  ];

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <button className="brand" onClick={() => onNavigate("home")}>
          <span className="brand-badge">
            <Zap size={18} strokeWidth={2.5} />
          </span>
          <span>
            ResumeForge <span style={{ color: "var(--cyan)" }}>3D</span>
          </span>
        </button>

        <nav className="nav-links" aria-label="Primary navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-pill ${page === item.id ? "active" : ""}`}
              onClick={() => onNavigate(item.id)}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="nav-actions">
          {health && (
            <span className="status-chip" title={health.database.detail}>
              <span className="status-dot" />
              <span>API Live</span>
            </span>
          )}

          {!user && (
            <button className="btn btn-cyan btn-sm" onClick={onQuickDemo} disabled={demoLoading}>
              <Zap size={14} />
              <span>{demoLoading ? "Seeding..." : "1-Click Demo"}</span>
            </button>
          )}

          {user ? (
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span className="pill pill-indigo" title={user.email}>
                {user.full_name.split(" ")[0]}
              </span>
              <button className="btn btn-secondary btn-sm" onClick={onLogout} title="Logout">
                <LogOut size={14} />
              </button>
            </div>
          ) : (
            <button className="btn btn-secondary btn-sm" onClick={onOpenAuth}>
              <LogIn size={14} />
              <span>Sign In</span>
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
