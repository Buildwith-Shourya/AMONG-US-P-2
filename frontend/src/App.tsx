import { useEffect, useState } from "react";
import { AuthModal } from "./components/AuthModal";
import { Navbar, type AppPage } from "./components/Navbar";
import { Ambient3DCanvas } from "./components/three/Ambient3DCanvas";
import { AIStudioPage } from "./pages/AIStudioPage";
import { ATSCheckerPage } from "./pages/ATSCheckerPage";
import { BuilderPage } from "./pages/BuilderPage";
import { DashboardPage } from "./pages/DashboardPage";
import { HomePage } from "./pages/HomePage";
import { PublicResumePage } from "./pages/PublicResumePage";
import { api, getStoredToken, setStoredToken } from "./services/api";
import type { HealthResponse, UserPublic } from "./types/api";

interface Toast {
  id: number;
  message: string;
  isError?: boolean;
}

function getPublicSlugFromHash(): string | null {
  const hash = window.location.hash || "";
  const match = hash.match(/^#\/public\/([^/?]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

export default function App() {
  const [page, setPage] = useState<AppPage>(() => (getPublicSlugFromHash() ? "public" : "home"));
  const [publicSlug, setPublicSlug] = useState<string | null>(() => getPublicSlugFromHash());
  const [user, setUser] = useState<UserPublic | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [demoLoading, setDemoLoading] = useState(false);
  const [editingResumeId, setEditingResumeId] = useState<string | null>(null);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const notify = (message: string, isError = false) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, isError }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4200);
  };

  useEffect(() => {
    const onHashChange = () => {
      const slug = getPublicSlugFromHash();
      if (slug) {
        setPublicSlug(slug);
        setPage("public");
      }
    };
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    api.health().then(setHealth).catch(() => undefined);
    if (getStoredToken()) {
      api
        .getMe()
        .then(setUser)
        .catch(() => setStoredToken(null));
    }
  }, []);

  const handleNavigate = (next: AppPage) => {
    if (next !== "public" && window.location.hash.startsWith("#/public/")) {
      window.location.hash = "";
      setPublicSlug(null);
    }
    setPage(next);
  };

  const handleQuickDemo = async () => {
    setDemoLoading(true);
    try {
      const seeded = await api.seedDemo();
      setStoredToken(seeded.access_token);
      const me = await api.getMe();
      setUser(me);
      if (seeded.resumes.length > 0) {
        setEditingResumeId(seeded.resumes[seeded.resumes.length - 1].id);
      }
      notify("Demo workspace ready! Loaded Before & After resumes.");
      setPage("dashboard");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Failed to start demo", true);
    } finally {
      setDemoLoading(false);
    }
  };

  const handleLogout = () => {
    setStoredToken(null);
    setUser(null);
    setEditingResumeId(null);
    notify("Signed out.");
    setPage("home");
  };

  return (
    <>
      <Ambient3DCanvas />
      <div className="app-shell">
        <Navbar
          page={page}
          onNavigate={handleNavigate}
          user={user}
          health={health}
          onOpenAuth={() => setAuthOpen(true)}
          onLogout={handleLogout}
          onQuickDemo={handleQuickDemo}
          demoLoading={demoLoading}
        />

        <main style={{ flex: 1 }}>
          {page === "home" && (
            <HomePage
              onNavigate={handleNavigate}
              onQuickDemo={handleQuickDemo}
              demoLoading={demoLoading}
            />
          )}

          {page === "dashboard" && (
            <DashboardPage
              user={user}
              onNavigate={handleNavigate}
              onEditResume={(id) => {
                setEditingResumeId(id);
                setPage("builder");
              }}
              onQuickDemo={handleQuickDemo}
              onOpenAuth={() => setAuthOpen(true)}
              notify={notify}
            />
          )}

          {page === "ats" && <ATSCheckerPage user={user} notify={notify} />}

          {page === "builder" && (
            <BuilderPage
              user={user}
              initialResumeId={editingResumeId}
              onQuickDemo={handleQuickDemo}
              onOpenAuth={() => setAuthOpen(true)}
              notify={notify}
            />
          )}

          {page === "ai" && <AIStudioPage user={user} notify={notify} />}

          {page === "public" && publicSlug && (
            <PublicResumePage slug={publicSlug} onBackHome={() => handleNavigate("home")} />
          )}
        </main>
      </div>

      <AuthModal
        open={authOpen}
        onClose={() => setAuthOpen(false)}
        onSuccess={setUser}
        onQuickDemo={handleQuickDemo}
        notify={notify}
      />

      <div className="toast-stack" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast-item ${t.isError ? "error" : ""}`}>
            {t.message}
          </div>
        ))}
      </div>
    </>
  );
}
