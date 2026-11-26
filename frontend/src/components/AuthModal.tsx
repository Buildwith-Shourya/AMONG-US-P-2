import { useState } from "react";
import { X, Zap } from "lucide-react";
import { api, setStoredToken } from "../services/api";
import type { UserPublic } from "../types/api";

interface AuthModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (user: UserPublic) => void;
  onQuickDemo: () => Promise<void>;
  notify: (msg: string, isError?: boolean) => void;
}

export function AuthModal({ open, onClose, onSuccess, onQuickDemo, notify }: AuthModalProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res =
        mode === "register"
          ? await api.register({ full_name: fullName, email, password })
          : await api.login({ email, password });
      setStoredToken(res.access_token);
      onSuccess(res.user);
      notify(`Welcome, ${res.user.full_name}!`);
      onClose();
    } catch (err) {
      notify(err instanceof Error ? err.message : "Authentication failed", true);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="glass-card modal-card" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 18 }}>
          <h2 style={{ fontSize: "1.35rem" }}>{mode === "login" ? "Sign In" : "Create Account"}</h2>
          <button className="btn btn-secondary btn-sm" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        <button
          className="btn btn-cyan"
          style={{ width: "100%", marginBottom: 16 }}
          onClick={async () => {
            await onQuickDemo();
            onClose();
          }}
        >
          <Zap size={16} />
          <span>Instant Hackathon Demo Account</span>
        </button>

        <div className="tabs" style={{ width: "100%", display: "grid", gridTemplateColumns: "1fr 1fr", marginBottom: 16 }}>
          <button type="button" className={`tab-btn ${mode === "login" ? "active" : ""}`} onClick={() => setMode("login")}>
            Login
          </button>
          <button type="button" className={`tab-btn ${mode === "register" ? "active" : ""}`} onClick={() => setMode("register")}>
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 14 }}>
          {mode === "register" && (
            <div>
              <label className="field-label">Full Name</label>
              <input
                className="input"
                placeholder="Arjun Mehta"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                minLength={2}
              />
            </div>
          )}
          <div>
            <label className="field-label">Email</label>
            <input
              className="input"
              type="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="field-label">Password</label>
            <input
              className="input"
              type="password"
              placeholder="Minimum 6 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
            />
          </div>
          <button className="btn btn-primary" type="submit" disabled={loading} style={{ marginTop: 4 }}>
            {loading ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account"}
          </button>
        </form>
      </div>
    </div>
  );
}
