import { useState } from "react";
import { Download, Pencil, Plus, Trash2, Upload } from "lucide-react";
import type { RoleDef, StudentRec, TeamAssessment } from "../types";
import { proficiencyLabel, StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface StudentsPageProps {
  students: StudentRec[];
  roles: RoleDef[];
  teams: TeamAssessment[];
  onCreateStudent: (payload: {
    studentID: string;
    studentName: string;
    ranks: { rank: number; role: string }[];
    skills: { name: string; proficiencyLevel: number | string; supportsRole?: string | null }[];
    experiences: string[];
    teamName?: string | null;
    assignedRole?: string | null;
  }) => Promise<void>;
  onUpdateStudent: (
    studentID: string,
    payload: {
      studentName: string;
      ranks: { rank: number; role: string }[];
      skills: { name: string; proficiencyLevel: number | string; supportsRole?: string | null }[];
      experiences: string[];
      teamName?: string | null;
      assignedRole?: string | null;
    }
  ) => Promise<void>;
  onDeleteStudent: (studentID: string) => void;
  onUploadCsv: (file: File) => Promise<{ imported: number }>;
}

interface CsvErr {
  row: number;
  field: string;
  message: string;
}

export function StudentsPage({
  students,
  roles,
  teams,
  onCreateStudent,
  onUpdateStudent,
  onDeleteStudent,
  onUploadCsv,
}: StudentsPageProps) {
  const defaultRoles = roles.map((r) => r.name);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [studentID, setStudentID] = useState("");
  const [studentName, setStudentName] = useState("");
  const [rank1, setRank1] = useState(defaultRoles[0] || "FrontendField");
  const [rank2, setRank2] = useState(defaultRoles[1] || "BackendField");
  const [rank3, setRank3] = useState(defaultRoles[2] || "UIUXField");
  const [rank4, setRank4] = useState("");
  const [skillsText, setSkillsText] = useState("");
  const [experienceText, setExperienceText] = useState("");
  const [teamName, setTeamName] = useState("");
  const [assignedRole, setAssignedRole] = useState("");
  const [formErr, setFormErr] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [csvFile, setCsvFile] = useState<File | null>(null);
  const [csvResult, setCsvResult] = useState<string | null>(null);
  const [csvErrors, setCsvErrors] = useState<CsvErr[]>([]);
  const [csvMessage, setCsvMessage] = useState<string | null>(null);

  const resetForm = () => {
    setEditingId(null);
    setStudentID("");
    setStudentName("");
    setRank1(defaultRoles[0] || "FrontendField");
    setRank2(defaultRoles[1] || "BackendField");
    setRank3(defaultRoles[2] || "UIUXField");
    setRank4("");
    setSkillsText("");
    setExperienceText("");
    setTeamName("");
    setAssignedRole("");
    setFormErr(null);
  };

  const startEdit = (st: StudentRec) => {
    setEditingId(st.studentID);
    setStudentID(st.studentID);
    setStudentName(st.studentName);
    const byRank = new Map(st.ranks.map((r) => [r.rank, r.role]));
    setRank1(byRank.get(1) || "FrontendField");
    setRank2(byRank.get(2) || "BackendField");
    setRank3(byRank.get(3) || "UIUXField");
    setRank4(byRank.get(4) || "");
    setSkillsText(
      st.skills
        .map((s) =>
          s.supportsRole
            ? `${s.name}:${s.proficiencyLevel}:${s.supportsRole}`
            : `${s.name}:${s.proficiencyLevel}`
        )
        .join("; ")
    );
    setExperienceText(st.experiences.join("; "));
    setTeamName(st.teamName || "");
    setAssignedRole(st.assignedRole || "");
    setFormErr(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormErr(null);
    const ranks = [
      { rank: 1, role: rank1 },
      { rank: 2, role: rank2 },
      { rank: 3, role: rank3 },
    ];
    if (rank4) ranks.push({ rank: 4, role: rank4 });
    const skills = skillsText
      .split(";")
      .map((s) => s.trim())
      .filter(Boolean)
      .map((item) => {
        const parts = item.split(":");
        return {
          name: parts[0].trim(),
          proficiencyLevel: (parts[1] || "3").trim(),
          supportsRole: parts[2] ? parts[2].trim() : null,
        };
      });
    const experiences = experienceText
      .split(";")
      .map((s) => s.trim())
      .filter(Boolean);

    setSubmitting(true);
    try {
      if (editingId) {
        await onUpdateStudent(editingId, {
          studentName,
          ranks,
          skills,
          experiences,
          teamName: teamName || null,
          assignedRole: teamName && assignedRole ? assignedRole : null,
        });
      } else {
        await onCreateStudent({
          studentID,
          studentName,
          ranks,
          skills,
          experiences,
          teamName: teamName || null,
          assignedRole: teamName && assignedRole ? assignedRole : null,
        });
      }
      resetForm();
    } catch (err) {
      setFormErr(err instanceof Error ? err.message : "Failed to save student");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCsvUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!csvFile) return;
    setCsvResult(null);
    setCsvErrors([]);
    setCsvMessage(null);
    try {
      const res = await onUploadCsv(csvFile);
      setCsvResult(`Imported ${res.imported} student(s) successfully.`);
      setCsvFile(null);
    } catch (err) {
      const detail = (err as Error & { detail?: { message?: string; errors?: CsvErr[] } }).detail;
      if (detail && typeof detail === "object") {
        setCsvMessage(detail.message || "CSV validation failed");
        setCsvErrors(detail.errors || []);
      } else {
        setCsvMessage(err instanceof Error ? err.message : "CSV upload failed");
      }
    }
  };

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Role Recommendations &amp; Student Profiles ({students.length})
            </h2>
            <p className="card-subtitle">
              Primary roles (Rank 1), Rank 2 alternatives, clash-resolving options, numeric 1–5
              skills with role support, and HighlyIncompatibleAssignment alerts (Query #10).
            </p>
          </div>
        </div>
        {students.length === 0 ? (
          <p className="card-subtitle">No students in the graph yet.</p>
        ) : (
          <div className="stack">
            {students.map((st) => (
              <div
                key={st.studentID}
                style={{
                  padding: 14,
                  borderRadius: 8,
                  border: "1px solid var(--ink-border)",
                  backgroundColor: "rgba(1, 51, 40, 0.04)",
                }}
              >
                <div className="row-wrap" style={{ justifyContent: "space-between" }}>
                  <div className="row-wrap">
                    <span className="mono badge badge-neutral">{st.studentID}</span>
                    <strong style={{ fontSize: 16 }}>{st.studentName}</strong>
                    <span className="badge badge-neutral">
                      {st.teamName ? `${st.teamName} (${st.projectName || "Project"})` : "Unassigned"}
                    </span>
                    {st.assignedRole && (
                      <span className="mono badge badge-neutral">
                        Assigned: {st.assignedRole} (Rank #{st.assignedRank ?? "?"})
                      </span>
                    )}
                    {st.highlyIncompatible && (
                      <StatusBadge status="HighlyIncompatibleAssignment" />
                    )}
                    {st.inClash && <StatusBadge status="TeamWithInterestClash" />}
                  </div>
                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-outline-ink btn-sm"
                      onClick={() => startEdit(st)}
                    >
                      <Pencil size={13} />
                      Edit
                    </button>
                    <button
                      type="button"
                      className="btn btn-outline-ink btn-sm"
                      onClick={() => onDeleteStudent(st.studentID)}
                    >
                      <Trash2 size={13} />
                      Delete
                    </button>
                  </div>
                </div>

                <div className="row-wrap" style={{ marginTop: 10, fontSize: 13.5 }}>
                  <span>
                    <strong>Primary Role:</strong>{" "}
                    <span className="mono">{st.primaryRole || "None"}</span>
                  </span>
                  <span>
                    <strong>Rank 2 Alternative:</strong>{" "}
                    <span className="mono">{st.alternativeRoles.join(", ") || "None"}</span>
                  </span>
                  <span>
                    <strong>Full Ranks:</strong>{" "}
                    <span className="mono">
                      {st.ranks.map((r) => `#${r.rank} ${r.role}`).join(" → ")}
                    </span>
                  </span>
                </div>

                {(st.skills.length > 0 || st.experiences.length > 0) && (
                  <div className="row-wrap" style={{ marginTop: 6, fontSize: 12.5 }}>
                    {st.skills.length > 0 && (
                      <span>
                        <strong>Skills:</strong>{" "}
                        {st.skills
                          .map(
                            (sk) =>
                              `${sk.label || sk.name} (${proficiencyLabel(sk.proficiencyLevel)}${
                                sk.supportsRole ? ` → ${sk.supportsRole}` : ""
                              })`
                          )
                          .join(", ")}
                      </span>
                    )}
                    {st.experiences.length > 0 && (
                      <span>
                        <strong>Experience:</strong> {st.experiences.join(", ")}
                      </span>
                    )}
                  </div>
                )}

                {st.inClash && st.clashAlternatives.length > 0 && (
                  <div
                    style={{
                      marginTop: 8,
                      padding: "8px 10px",
                      borderRadius: 8,
                      backgroundColor: "var(--copper-soft)",
                      border: "1px solid var(--copper)",
                      fontSize: 13,
                    }}
                  >
                    <strong>Clash Alternative Options:</strong>{" "}
                    {st.clashAlternatives.map((ca) => (
                      <span key={ca.role} className="mono" style={{ marginRight: 12 }}>
                        #{ca.rank} {ca.role} (team {ca.teamCurrentCount}/
                        {ca.requiredCapacity ?? "?"}
                        {ca.resolvesDeficit ? " — fills open slot" : ""})
                      </span>
                    ))}
                  </div>
                )}

                <ExplainExpander label="Explain recommendation" items={[st.explanation]} />
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                {editingId ? `Edit Student ${editingId}` : "Add Student"}
              </h2>
              <p className="card-subtitle">
                Proficiency accepts 1–5 or Beginner (1) / Intermediate (3) / Advanced (5).
                Optional 3rd part specifies SUPPORTS_ROLE (e.g. React:4:FrontendField).
              </p>
            </div>
            {editingId && (
              <button type="button" className="btn btn-outline-ink btn-sm" onClick={resetForm}>
                Cancel Edit
              </button>
            )}
          </div>
          {formErr && (
            <div className="banner banner-error" style={{ marginBottom: 12 }}>
              {formErr}
            </div>
          )}
          <form onSubmit={handleSubmit} className="stack">
            <div className="form-grid">
              <div className="field">
                <label>Student ID</label>
                <input
                  className="mono"
                  required
                  disabled={Boolean(editingId)}
                  value={studentID}
                  onChange={(e) => setStudentID(e.target.value)}
                  placeholder="S021"
                />
              </div>
              <div className="field">
                <label>Student Name</label>
                <input
                  required
                  value={studentName}
                  onChange={(e) => setStudentName(e.target.value)}
                  placeholder="Bima"
                />
              </div>
              <div className="field">
                <label>Rank 1 (Primary)</label>
                <select value={rank1} onChange={(e) => setRank1(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Rank 2 (Alternative)</label>
                <select value={rank2} onChange={(e) => setRank2(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Rank 3</label>
                <select value={rank3} onChange={(e) => setRank3(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Rank 4 (Optional)</label>
                <select value={rank4} onChange={(e) => setRank4(e.target.value)}>
                  <option value="">None</option>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Team (Optional)</label>
                <select value={teamName} onChange={(e) => setTeamName(e.target.value)}>
                  <option value="">Unassigned</option>
                  {teams.map((t) => (
                    <option key={t.teamName} value={t.teamName}>
                      {t.teamName}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Actual Assigned Role (Optional)</label>
                <select
                  value={assignedRole}
                  disabled={!teamName}
                  onChange={(e) => setAssignedRole(e.target.value)}
                >
                  <option value="">Not set</option>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="form-grid">
              <div className="field">
                <label>Skills (Name:Level or Name:Level:Role)</label>
                <input
                  value={skillsText}
                  onChange={(e) => setSkillsText(e.target.value)}
                  placeholder="React:4:FrontendField;Python:3:BackendField"
                />
              </div>
              <div className="field">
                <label>Experience (semicolon-separated)</label>
                <input
                  value={experienceText}
                  onChange={(e) => setExperienceText(e.target.value)}
                  placeholder="Web Development Internship"
                />
              </div>
            </div>
            <div className="row-wrap">
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                <Plus size={15} />
                {editingId ? "Update Student" : "Add Student"}
              </button>
            </div>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Import students.csv</h2>
              <p className="card-subtitle">
                Columns: <span className="mono">studentID,studentName,rank1,rank2,rank3,skills,experience</span>.
                Accepts numeric 1–5 or Beginner/Intermediate/Advanced proficiency.
              </p>
            </div>
            <a className="btn btn-outline-ink btn-sm" href="/api/csv/samples/students" download>
              <Download size={14} />
              Sample CSV
            </a>
          </div>
          <form onSubmit={handleCsvUpload} className="stack">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            />
            <button type="submit" className="btn btn-primary" disabled={!csvFile}>
              <Upload size={15} />
              Validate &amp; Import students.csv
            </button>
          </form>
          {csvResult && (
            <div className="banner banner-info" style={{ marginTop: 12 }}>
              {csvResult}
            </div>
          )}
          {csvMessage && (
            <div className="banner banner-error" style={{ marginTop: 12, flexDirection: "column" }}>
              <strong>{csvMessage}</strong>
              {csvErrors.length > 0 && (
                <div className="table-wrap" style={{ width: "100%", marginTop: 8 }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Row</th>
                        <th>Field</th>
                        <th>Error</th>
                      </tr>
                    </thead>
                    <tbody>
                      {csvErrors.map((er, idx) => (
                        <tr key={idx}>
                          <td className="mono">{er.row}</td>
                          <td className="mono">{er.field}</td>
                          <td>{er.message}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
