import { useEffect, useMemo, useState } from "react";
import { Download, Pencil, Plus, Search, Trash2, Upload } from "lucide-react";
import type { RoleDef, StudentRec, TeamAssessment } from "../types";
import { shortRole, StatusBadge } from "../components/Badge";
import { Pagination } from "../components/Pagination";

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

const PAGE_SIZE = 10;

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
  const [subTab, setSubTab] = useState<"directory" | "form" | "csv">("directory");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");
  const [roleFilter, setRoleFilter] = useState<string>("ALL");
  const [page, setPage] = useState(1);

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

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return students.filter((st) => {
      if (roleFilter !== "ALL" && st.primaryRole !== roleFilter) return false;
      if (statusFilter === "INCOMPATIBLE" && !st.highlyIncompatible) return false;
      if (statusFilter === "CLASH" && !st.inClash) return false;
      if (statusFilter === "UNASSIGNED" && !st.isUnassigned) return false;
      if (
        statusFilter === "ALIGNED" &&
        (st.isUnassigned || st.highlyIncompatible || st.inClash)
      ) {
        return false;
      }
      if (!q) return true;
      const hay = `${st.studentID} ${st.studentName} ${st.teamName || "unassigned"} ${st.primaryRole || ""} ${st.skills.map((s) => s.name).join(" ")}`.toLowerCase();
      return hay.includes(q);
    });
  }, [students, search, statusFilter, roleFilter]);

  useEffect(() => {
    setPage(1);
  }, [search, statusFilter, roleFilter, students.length]);

  const paged = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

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
    setSubTab("form");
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
      setSubTab("directory");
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
      setCsvResult(`Imported ${res.imported} student(s).`);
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
      <div className="row-wrap" style={{ justifyContent: "space-between" }}>
        <div className="subtab-bar">
          <button
            type="button"
            className={`subtab-btn ${subTab === "directory" ? "active" : ""}`}
            onClick={() => setSubTab("directory")}
          >
            Directory ({students.length})
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "form" ? "active" : ""}`}
            onClick={() => setSubTab("form")}
          >
            {editingId ? `Edit ${editingId}` : "Add Student"}
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "csv" ? "active" : ""}`}
            onClick={() => setSubTab("csv")}
          >
            CSV Import
          </button>
        </div>

        {subTab === "directory" && (
          <div className="row-wrap">
            <div style={{ position: "relative" }}>
              <Search
                size={13}
                style={{
                  position: "absolute",
                  left: 9,
                  top: "50%",
                  transform: "translateY(-50%)",
                  color: "var(--ink-muted)",
                }}
              />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ID, name, skill..."
                style={{ paddingLeft: 28, width: 195 }}
              />
            </div>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="ALL">All Statuses</option>
              <option value="INCOMPATIBLE">Rank 3 Risk</option>
              <option value="CLASH">Clashing</option>
              <option value="UNASSIGNED">Unassigned</option>
              <option value="ALIGNED">Aligned</option>
            </select>
            <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
              <option value="ALL">All Roles</option>
              {roles.map((r) => (
                <option key={r.name} value={r.name}>
                  {shortRole(r.name)}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* SUBTAB 1: Paginated Student Directory Table */}
      {subTab === "directory" && (
        <div className="card">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Student</th>
                  <th>Team</th>
                  <th>Rank 1</th>
                  <th>Rank 2 / 3</th>
                  <th>Assigned</th>
                  <th>Status</th>
                  <th>Skills (1–5)</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {paged.length === 0 ? (
                  <tr>
                    <td colSpan={9} style={{ textAlign: "center", padding: 24, color: "var(--ink-muted)" }}>
                      No students match the filter.
                    </td>
                  </tr>
                ) : (
                  paged.map((st) => {
                    const r2 = st.ranks.find((r) => r.rank === 2);
                    const r3 = st.ranks.find((r) => r.rank === 3);
                    return (
                      <tr key={st.studentID}>
                        <td className="mono" style={{ color: "var(--ink-muted)" }}>
                          {st.studentID}
                        </td>
                        <td>
                          <strong>{st.studentName}</strong>
                        </td>
                        <td>
                          {st.teamName ? (
                            <span>{st.teamName}</span>
                          ) : (
                            <span style={{ color: "var(--ink-muted)" }}>Unassigned</span>
                          )}
                        </td>
                        <td>{shortRole(st.primaryRole)}</td>
                        <td style={{ color: "var(--ink-muted)", fontSize: 12 }}>
                          {shortRole(r2?.role)} / {shortRole(r3?.role)}
                        </td>
                        <td>
                          {st.assignedRole ? (
                            <span
                              style={{
                                fontWeight: st.highlyIncompatible ? 700 : 500,
                                color: st.highlyIncompatible ? "var(--crimson-text)" : "inherit",
                              }}
                            >
                              {shortRole(st.assignedRole)}
                              {st.assignedRank ? (
                                <span className="mono" style={{ fontSize: 11, marginLeft: 3 }}>
                                  (R{st.assignedRank})
                                </span>
                              ) : null}
                            </span>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td>
                          {st.highlyIncompatible ? (
                            <StatusBadge status="HighlyIncompatibleAssignment" compact />
                          ) : st.inClash ? (
                            <StatusBadge status="TeamWithInterestClash" compact />
                          ) : st.isUnassigned ? (
                            <span className="badge badge-neutral">Unassigned</span>
                          ) : (
                            <span className="badge badge-ok">Aligned</span>
                          )}
                        </td>
                        <td className="mono" style={{ fontSize: 11, color: "var(--ink-muted)" }}>
                          {st.skills.map((sk) => `${sk.name}:${sk.proficiencyLevel}`).join(", ") || "—"}
                        </td>
                        <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                          <div className="row-wrap" style={{ justifyContent: "flex-end", gap: 4 }}>
                            <button
                              type="button"
                              className="btn btn-outline-ink btn-icon"
                              title={`Edit ${st.studentName}`}
                              onClick={() => startEdit(st)}
                            >
                              <Pencil size={12} />
                            </button>
                            <button
                              type="button"
                              className="btn btn-outline-ink btn-icon"
                              title={`Delete ${st.studentName}`}
                              onClick={() => onDeleteStudent(st.studentID)}
                            >
                              <Trash2 size={12} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>

          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            totalItems={filtered.length}
            onPageChange={setPage}
          />
        </div>
      )}

      {/* SUBTAB 2: Add / Edit Form */}
      {subTab === "form" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">
                {editingId ? `Edit Student ${editingId}` : "Add Student"}
              </h2>
              <p className="card-subtitle">
                Skills format: <span className="mono">Name:1-5[:SupportsRole]</span> separated by semicolons.
              </p>
            </div>
            {editingId && (
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                onClick={() => {
                  resetForm();
                  setSubTab("directory");
                }}
              >
                Cancel Edit
              </button>
            )}
          </div>
          {formErr && (
            <div className="banner banner-error" style={{ marginBottom: 10 }}>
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
                  placeholder="S051"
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
                      {shortRole(r.name)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Rank 2 (Alternative)</label>
                <select value={rank2} onChange={(e) => setRank2(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {shortRole(r.name)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Rank 3</label>
                <select value={rank3} onChange={(e) => setRank3(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {shortRole(r.name)}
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
                      {shortRole(r.name)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Team</label>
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
                <label>Assigned Role</label>
                <select
                  value={assignedRole}
                  disabled={!teamName}
                  onChange={(e) => setAssignedRole(e.target.value)}
                >
                  <option value="">Not set</option>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {shortRole(r.name)}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="form-grid">
              <div className="field">
                <label>Skills</label>
                <input
                  value={skillsText}
                  onChange={(e) => setSkillsText(e.target.value)}
                  placeholder="React:4:FrontendField;Python:3:BackendField"
                />
              </div>
              <div className="field">
                <label>Experience</label>
                <input
                  value={experienceText}
                  onChange={(e) => setExperienceText(e.target.value)}
                  placeholder="Web Development Internship"
                />
              </div>
            </div>
            <div>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                <Plus size={14} />
                {editingId ? "Update Student" : "Add Student"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* SUBTAB 3: CSV Import */}
      {subTab === "csv" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Import students.csv</h2>
              <p className="card-subtitle mono">
                studentID,studentName,rank1,rank2,rank3,skills,experience
              </p>
            </div>
            <a className="btn btn-outline-ink btn-sm" href="/api/csv/samples/students" download>
              <Download size={13} />
              Sample CSV
            </a>
          </div>
          <form onSubmit={handleCsvUpload} className="row-wrap">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={!csvFile}>
              <Upload size={13} />
              Validate &amp; Import
            </button>
          </form>
          {csvResult && (
            <div className="banner banner-info" style={{ marginTop: 10 }}>
              {csvResult}
            </div>
          )}
          {csvMessage && (
            <div className="banner banner-error" style={{ marginTop: 10, flexDirection: "column" }}>
              <strong>{csvMessage}</strong>
              {csvErrors.map((er, idx) => (
                <div key={idx} className="mono" style={{ fontSize: 11.5 }}>
                  Row {er.row} ({er.field}): {er.message}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
