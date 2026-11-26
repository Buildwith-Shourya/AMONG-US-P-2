import type { ResumeData } from "../types/api";

interface ResumePreviewPaperProps {
  resume: ResumeData;
}

export function ResumePreviewPaper({ resume }: ResumePreviewPaperProps) {
  const info = resume.personal_info;
  const tplClass = `tpl-${resume.template || "classic"}`;
  const isClassic = resume.template === "classic";

  const contacts = [
    info.email,
    info.phone,
    info.location,
    info.linkedin,
    info.github,
    info.portfolio,
  ].filter((v) => v && v.trim().length > 0);

  return (
    <div className={`resume-paper-frame ${tplClass}`}>
      {/* Header */}
      <div style={{ textAlign: isClassic ? "center" : "left", marginBottom: 10 }}>
        <div
          style={{
            fontSize: "1.45rem",
            fontWeight: 800,
            color: resume.template === "modern" ? "#1d4ed8" : "#111827",
            letterSpacing: "-0.01em",
          }}
        >
          {info.full_name || resume.title || "Your Name"}
        </div>
        {info.headline && (
          <div style={{ fontSize: "0.9rem", color: "#4b5563", fontStyle: "italic", marginTop: 2 }}>
            {info.headline}
          </div>
        )}
        {contacts.length > 0 && (
          <div style={{ fontSize: "0.76rem", color: "#4b5563", marginTop: 5, wordBreak: "break-word" }}>
            {contacts.join("  |  ")}
          </div>
        )}
      </div>

      {/* Summary */}
      {resume.summary.trim() && (
        <section>
          <div className="paper-sec-title">Professional Summary</div>
          <p style={{ margin: 0, color: "#1f2937" }}>{resume.summary}</p>
        </section>
      )}

      {/* Skills */}
      {resume.skills.some((s) => s.items.length > 0) && (
        <section>
          <div className="paper-sec-title">Skills</div>
          <div style={{ display: "grid", gap: 4 }}>
            {resume.skills.map(
              (group, idx) =>
                group.items.length > 0 && (
                  <div key={idx}>
                    <strong>{group.category || "Technical Skills"}: </strong>
                    <span>{group.items.join(", ")}</span>
                  </div>
                )
            )}
          </div>
        </section>
      )}

      {/* Experience */}
      {resume.experience.length > 0 && (
        <section>
          <div className="paper-sec-title">Experience</div>
          <div style={{ display: "grid", gap: 10 }}>
            {resume.experience.map((exp, idx) => (
              <div key={idx}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 10, fontWeight: 700 }}>
                  <span>{[exp.role, exp.company].filter(Boolean).join(" — ") || "Role"}</span>
                  <span style={{ fontWeight: 500, color: "#4b5563", fontSize: "0.78rem", whiteSpace: "nowrap" }}>
                    {[exp.location, [exp.start_date, exp.current ? "Present" : exp.end_date].filter(Boolean).join(" - ")]
                      .filter(Boolean)
                      .join(" | ")}
                  </span>
                </div>
                {exp.bullets.length > 0 && (
                  <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                    {exp.bullets.filter(Boolean).map((b, bIdx) => (
                      <li key={bIdx} style={{ marginBottom: 2 }}>
                        {b}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Projects */}
      {resume.projects.length > 0 && (
        <section>
          <div className="paper-sec-title">Projects</div>
          <div style={{ display: "grid", gap: 8 }}>
            {resume.projects.map((proj, idx) => (
              <div key={idx}>
                <div style={{ fontWeight: 700 }}>
                  {proj.name || "Project"}
                  {proj.tech_stack.length > 0 && (
                    <span style={{ fontWeight: 500, color: "#4b5563" }}>
                      {" "}
                      | {proj.tech_stack.join(", ")}
                    </span>
                  )}
                </div>
                {proj.link && (
                  <div style={{ fontSize: "0.75rem", color: "#2563eb" }}>{proj.link}</div>
                )}
                {proj.bullets.length > 0 && (
                  <ul style={{ margin: "3px 0 0", paddingLeft: 18 }}>
                    {proj.bullets.filter(Boolean).map((b, bIdx) => (
                      <li key={bIdx}>{b}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Education */}
      {resume.education.length > 0 && (
        <section>
          <div className="paper-sec-title">Education</div>
          <div style={{ display: "grid", gap: 6 }}>
            {resume.education.map((edu, idx) => (
              <div key={idx}>
                <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
                  <span>{[edu.institution, [edu.degree, edu.field_of_study].filter(Boolean).join(" in ")].filter(Boolean).join(" — ")}</span>
                  <span style={{ fontWeight: 500, color: "#4b5563", fontSize: "0.78rem" }}>
                    {[[edu.start_date, edu.end_date].filter(Boolean).join(" - "), edu.gpa ? `GPA: ${edu.gpa}` : ""]
                      .filter(Boolean)
                      .join(" | ")}
                  </span>
                </div>
                {edu.highlights.length > 0 && (
                  <ul style={{ margin: "3px 0 0", paddingLeft: 18 }}>
                    {edu.highlights.filter(Boolean).map((h, hIdx) => (
                      <li key={hIdx}>{h}</li>
                    ))}
                  </ul>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Certifications & Achievements & Languages */}
      {resume.certifications.length > 0 && (
        <section>
          <div className="paper-sec-title">Certifications</div>
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {resume.certifications.map((c, idx) => (
              <li key={idx}>{[c.name, c.issuer, c.date].filter(Boolean).join(" — ")}</li>
            ))}
          </ul>
        </section>
      )}

      {resume.achievements.filter(Boolean).length > 0 && (
        <section>
          <div className="paper-sec-title">Achievements</div>
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {resume.achievements.filter(Boolean).map((a, idx) => (
              <li key={idx}>{a}</li>
            ))}
          </ul>
        </section>
      )}

      {resume.languages.filter(Boolean).length > 0 && (
        <section>
          <div className="paper-sec-title">Languages</div>
          <div>{resume.languages.filter(Boolean).join(", ")}</div>
        </section>
      )}
    </div>
  );
}
