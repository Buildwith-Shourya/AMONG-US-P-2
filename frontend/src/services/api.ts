import type {
  ATSCompareResponse,
  ATSReportResponse,
  AuthResponse,
  CoverLetterResponse,
  DashboardStats,
  DemoSeedResponse,
  EnhanceBulletsResponse,
  GenerateSummaryResponse,
  HealthResponse,
  InterviewPrepResponse,
  ResumeData,
  ResumeResponse,
  RoleProfile,
  ShareToggleResponse,
  TailorResponse,
  TemplateId,
  TemplateInfo,
  UserPublic,
} from "../types/api";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const TOKEN_KEY = "resumeforge_jwt";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      if (err?.detail) {
        message = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // ignore parse errors
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

async function downloadBlob(path: string, filename: string): Promise<void> {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    throw new Error(`Download failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  // System & Demo
  health: () => request<HealthResponse>("/health"),
  seedDemo: () => request<DemoSeedResponse>("/api/demo/seed", { method: "POST" }),

  // Auth
  register: (payload: { full_name: string; email: string; password: string }) =>
    request<AuthResponse>("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  getMe: () => request<UserPublic>("/api/auth/me"),

  // Resume Builder
  getTemplates: () => request<TemplateInfo[]>("/api/resumes/templates"),
  listResumes: () => request<ResumeResponse[]>("/api/resumes"),
  getResume: (id: string) => request<ResumeResponse>(`/api/resumes/${id}`),
  createResume: (payload: ResumeData) =>
    request<ResumeResponse>("/api/resumes", { method: "POST", body: JSON.stringify(payload) }),
  updateResume: (id: string, payload: Partial<ResumeData>) =>
    request<ResumeResponse>(`/api/resumes/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteResume: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/resumes/${id}`, { method: "DELETE" }),
  duplicateResume: (id: string) =>
    request<ResumeResponse>(`/api/resumes/${id}/duplicate`, { method: "POST" }),
  importResumeFile: (file: File, title?: string) => {
    const fd = new FormData();
    fd.append("file", file);
    const qs = title ? `?title=${encodeURIComponent(title)}` : "";
    return request<ResumeResponse>(`/api/resumes/import${qs}`, { method: "POST", body: fd });
  },
  downloadResumePdf: (id: string, title: string, template?: TemplateId) => {
    const qs = template ? `?template=${template}` : "";
    const safe = (title || "resume").replace(/[^a-zA-Z0-9_-]+/g, "_");
    return downloadBlob(`/api/resumes/${id}/export/pdf${qs}`, `${safe}.pdf`);
  },
  downloadResumeTxt: (id: string, title: string) => {
    const safe = (title || "resume").replace(/[^a-zA-Z0-9_-]+/g, "_");
    return downloadBlob(`/api/resumes/${id}/export/txt`, `${safe}.txt`);
  },
  toggleShareResume: (id: string, isPublic: boolean) =>
    request<ShareToggleResponse>(`/api/resumes/${id}/share`, {
      method: "POST",
      body: JSON.stringify({ is_public: isPublic }),
    }),

  // Public Resume Sharing
  getPublicResume: (slug: string) => request<ResumeResponse>(`/api/public/resumes/${slug}`),
  getPublicResumePdfUrl: (slug: string, template?: TemplateId) => {
    const qs = template ? `?template=${template}` : "";
    return `${API_BASE}/api/public/resumes/${slug}/pdf${qs}`;
  },

  // ATS Checker & Compare
  getRoles: () => request<RoleProfile[]>("/api/ats/roles"),
  analyzeFile: (file: File, jobDescription = "", targetRole = "", includeAiFeedback = true) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("job_description", jobDescription);
    fd.append("target_role", targetRole);
    fd.append("include_ai_feedback", String(includeAiFeedback));
    return request<ATSReportResponse>("/api/ats/analyze-file", { method: "POST", body: fd });
  },
  analyzeText: (payload: {
    resume_text: string;
    job_description?: string;
    target_role?: string;
    include_ai_feedback?: boolean;
  }) => request<ATSReportResponse>("/api/ats/analyze-text", { method: "POST", body: JSON.stringify(payload) }),
  analyzeBuilderResume: (
    resumeId: string,
    payload: { job_description?: string; target_role?: string; include_ai_feedback?: boolean }
  ) =>
    request<ATSReportResponse>(`/api/ats/analyze-resume/${resumeId}`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  compareResumes: (payload: {
    before_text: string;
    after_text: string;
    job_description?: string;
    target_role?: string;
  }) => request<ATSCompareResponse>("/api/ats/compare", { method: "POST", body: JSON.stringify(payload) }),
  getAtsHistory: () => request<ATSReportResponse[]>("/api/ats/history"),
  deleteAtsHistory: (id: string) =>
    request<{ deleted: boolean; id: string }>(`/api/ats/history/${id}`, { method: "DELETE" }),

  // AI Career Assistant
  enhanceBullets: (payload: { bullets: string[]; role?: string; job_description?: string }) =>
    request<EnhanceBulletsResponse>("/api/ai/enhance-bullets", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  generateSummary: (payload: {
    target_role: string;
    skills: string[];
    experience_years?: number;
    highlights?: string[];
    job_description?: string;
  }) =>
    request<GenerateSummaryResponse>("/api/ai/generate-summary", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  tailorSuggestions: (payload: { resume_text: string; job_description: string }) =>
    request<TailorResponse>("/api/ai/tailor-suggestions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  generateCoverLetter: (payload: {
    resume_text?: string;
    resume_id?: string | null;
    job_description: string;
    company_name?: string;
    role_title?: string;
    tone?: "professional" | "enthusiastic" | "concise";
  }) =>
    request<CoverLetterResponse>("/api/ai/generate-cover-letter", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  generateInterviewQuestions: (payload: {
    resume_text: string;
    job_description?: string;
    target_role?: string;
    num_questions?: number;
  }) =>
    request<InterviewPrepResponse>("/api/ai/interview-questions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  // Dashboard
  getDashboardStats: () => request<DashboardStats>("/api/dashboard/stats"),
};
