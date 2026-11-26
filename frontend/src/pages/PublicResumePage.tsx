import { useEffect, useState } from "react";
import { ArrowLeft, Download } from "lucide-react";
import { ResumePreviewPaper } from "../components/ResumePreviewPaper";
import { api } from "../services/api";
import type { ResumeResponse } from "../types/api";

interface PublicResumePageProps {
  slug: string;
  onBackHome: () => void;
}

export function PublicResumePage({ slug, onBackHome }: PublicResumePageProps) {
  const [resume, setResume] = useState<ResumeResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .getPublicResume(slug)
      .then(setResume)
      .catch((err) => setError(err instanceof Error ? err.message : "Shared resume not found"))
      .finally(() => setLoading(false));
  }, [slug]);

  return (
    <div className="container page-wrap" style={{ maxWidth: 920 }}>
      <div className="page-header">
        <button className="btn btn-secondary btn-sm" onClick={onBackHome}>
          <ArrowLeft size={15} />
          <span>Back to ResumeForge 3D</span>
        </button>

        {resume && (
          <a
            className="btn btn-cyan btn-sm"
            href={api.getPublicResumePdfUrl(slug, resume.template)}
            target="_blank"
            rel="noreferrer"
          >
            <Download size={15} />
            <span>Download ATS PDF</span>
          </a>
        )}
      </div>

      {loading && <div className="glass-card" style={{ padding: 40, textAlign: "center" }}>Loading shared resume...</div>}
      {error && (
        <div className="glass-card" style={{ padding: 40, textAlign: "center", color: "#fda4af" }}>
          <h3>Unavailable</h3>
          <p>{error}</p>
        </div>
      )}
      {resume && <ResumePreviewPaper resume={resume} />}
    </div>
  );
}
