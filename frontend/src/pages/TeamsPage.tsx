import { useEffect, useState } from "react";
import { Download, Plus, Save, Trash2, Upload, UserPlus } from "lucide-react";
import type { ProjectInfo, RoleDef, StudentRec, TeamAssessment } from "../types";
import { StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface TeamsPageProps {
  teams: TeamAssessment[];
  students: StudentRec[];
  roles: RoleDef[];
  projects: ProjectInfo[];
  selectedProject: string;
  onCreateTeam: (teamName: string, projectName?: string | null) => Promise<void>;
  onDeleteTeam: (teamName: string) => void;
  onAssignStudent: (
    studentID: string,
    teamName: string | null,
    assignedRole?: string | null
  ) => Promise<void>;
  onUpdateRequirements: (payload: {
    projectName: string;
    requirements: { role: string; requiredCapacity: number }[];
  }) => Promise<void>;
  onUploadCsv: (
    kind: "teams" | "requirements",
    file: File,
    projectName?: string | null
  ) => Promise<{ imported: number }>;
}

interface CsvErr {
  row: number;
  field: string;
  message: string;
}

export function TeamsPage({
  teams,
  students,
  roles,
  projects,
  selectedProject,
  onCreateTeam,
  onDeleteTeam,
  onAssignStudent,
  onUpdateRequirements,
  onUploadCsv,
}: TeamsPageProps) {
  const [newTeamName, setNewTeamName] = useState("");
  const [newTeamProj, setNewTeamProj] = useState(
    selectedProject || projects[0]?.projectName || ""
  );
  const [assignStudentId, setAssignStudentId] = useState(students[0]?.studentID || "");
  const [assignTeamName, setAssignTeamName] = useState(teams[0]?.teamName || "");
  const [assignRole, setAssignRole] = useState("");

  const activeProjObj =
    projects.find((p) => p.projectName === (selectedProject || projects[0]?.projectName)) ||
    projects[0];

  const [editProjName, setEditProjName] = useState(
    activeProjObj?.projectName || "KBSE Final Project"
  );
  const [reqMap, setReqMap] = useState<Record<string, number>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [teamsCsv, setTeamsCsv] = useState<File | null>(null);
  const [reqsCsv, setReqsCsv] = useState<File | null>(null);
  const [csvErrMsg, setCsvErrMsg] = useState<string | null>(null);
  const [csvErrs, setCsvErrs] = useState<CsvErr[]>([]);

  useEffect(() => {
    const targetName = selectedProject || projects[0]?.projectName || "";
    if (targetName) {
      setNewTeamProj(targetName);
      setEditProjName(targetName);
    }
  }, [selectedProject, projects]);

  useEffect(() => {
    const proj = projects.find((p) => p.projectName === editProjName);
    if (proj) {
      const m: Record<string, number> = {};
      for (const r of proj.requirements) {
        m[r.role] = r.requiredCapacity;
      }
      setReqMap(m);
    }
  }, [editProjName, projects]);

  useEffect(() => {
    if (!assignStudentId && students[0]) setAssignStudentId(students[0].studentID);
    if (!assignTeamName && teams[0]) setAssignTeamName(teams[0].teamName);
  }, [students, teams, assignStudentId, assignTeamName]);

  const handleCreateTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      await onCreateTeam(newTeamName, newTeamProj || null);
      setNewTeamName("");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Failed to create team");
    }
  };

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      await onAssignStudent(assignStudentId, assignTeamName || null, assignRole || null);
      setMsg("Updated student assignment and re-derived team assessment.");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Assignment failed");
    }
  };

  const handleSaveReqs = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    const list = Object.entries(reqMap)
      .filter(([, cap]) => cap > 0)
      .map(([role, requiredCapacity]) => ({ role, requiredCapacity }));
    if (list.length === 0) {
      setErr("At least one required role must have capacity >= 1.");
      return;
    }
    try {
      await onUpdateRequirements({ projectName: editProjName, requirements: list });
      setMsg(`Requirements updated for ${editProjName} and teams re-assessed in Neo4j.`);
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Failed to update requirements");
    }
  };

  const handleCsv = async (kind: "teams" | "requirements", file: File | null) => {
    if (!file) return;
    setCsvErrMsg(null);
    setCsvErrs([]);
    setMsg(null);
    try {
      const res = await onUploadCsv(kind, file, editProjName || null);
      setMsg(`Imported ${res.imported} row(s) from ${kind}.csv.`);
      if (kind === "teams") setTeamsCsv(null);
      else setReqsCsv(null);
    } catch (ex) {
      const detail = (ex as Error & { detail?: { message?: string; errors?: CsvErr[] } }).detail;
      if (detail && typeof detail === "object") {
        setCsvErrMsg(detail.message || "CSV validation failed");
        setCsvErrs(detail.errors || []);
      } else {
        setCsvErrMsg(ex instanceof Error ? ex.message : "CSV upload failed");
      }
    }
  };

  return (
    <div className="stack">
      {err && <div className="banner banner-error">{err}</div>}
      {msg && <div className="banner banner-info">{msg}</div>}

      <div className="stack">
        {teams.length === 0 ? (
          <div className="card">
            <h2 className="card-title">Team Compatibility Assessment</h2>
            <p className="card-subtitle">No teams in this project scope yet.</p>
          </div>
        ) : (
          teams.map((t) => (
            <div key={t.teamName} className="card">
              <div className="card-header">
                <div>
                  <div className="row-wrap">
                    <h2 className="card-title">{t.teamName}</h2>
                    <span className="mono badge badge-ok">
                      Score: {t.compatibilityScore}/100
                    </span>
                    <span className="mono badge badge-neutral">{t.memberCount} members</span>
                    {t.classifications.map((c) => (
                      <StatusBadge key={c} status={c} />
                    ))}
                    {t.hasIncompatibleAssignment && (
                      <StatusBadge status="HighlyIncompatibleAssignment" />
                    )}
                  </div>
                  <p className="card-subtitle" style={{ marginTop: 6 }}>
                    Project: <strong>{t.projectName}</strong>
                    {t.needsRole.length > 0 && (
                      <>
                        {" "}
                        | Derived <span className="mono">needsRole</span>:{" "}
                        <strong className="mono">{t.needsRole.join(", ")}</strong>
                      </>
                    )}
                    {t.underfilledRoles.length > 0 && (
                      <>
                        {" "}
                        | Underfilled:{" "}
                        <strong className="mono">{t.underfilledRoles.join(", ")}</strong>
                      </>
                    )}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn btn-outline-ink btn-sm"
                  onClick={() => onDeleteTeam(t.teamName)}
                >
                  <Trash2 size={14} />
                  Delete Team
                </button>
              </div>

              <div
                style={{
                  padding: "8px 12px",
                  borderRadius: 8,
                  marginBottom: 12,
                  backgroundColor: "rgba(1, 51, 40, 0.06)",
                  border: "1px solid var(--ink-border)",
                  fontSize: 13.5,
                }}
              >
                <strong>Reasoning Trace (Query #12):</strong> {t.reasoningTrace}
              </div>

              <div className="grid-2">
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Required Role</th>
                        <th>Rank-1 Count vs Capacity</th>
                        <th>Primary-Interest Members</th>
                      </tr>
                    </thead>
                    <tbody>
                      {t.roleDistribution.map((rd) => (
                        <tr key={rd.role}>
                          <td className="mono">{rd.role}</td>
                          <td className="mono">
                            {rd.count} / {rd.capacity}{" "}
                            {rd.isClash && "(Clash)"}
                            {rd.isMissing && "(Missing)"}
                            {rd.isUnderfilled && "(Underfilled)"}
                          </td>
                          <td>{rd.students.join(", ") || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Member</th>
                        <th>Primary Role</th>
                        <th>Assigned Role</th>
                      </tr>
                    </thead>
                    <tbody>
                      {t.members.length === 0 ? (
                        <tr>
                          <td colSpan={3}>No members assigned yet.</td>
                        </tr>
                      ) : (
                        t.members.map((m) => (
                          <tr key={m.studentID}>
                            <td>
                              <span className="mono">{m.studentID}</span> {m.studentName}
                            </td>
                            <td className="mono">{m.primaryRole || "—"}</td>
                            <td>
                              <span className="mono">{m.assignedRole || "—"}</span>{" "}
                              {m.highlyIncompatible && (
                                <StatusBadge status="HighlyIncompatibleAssignment" />
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {t.tieBreakers && t.tieBreakers.length > 0 && (
                <div style={{ marginTop: 14 }}>
                  <div className="stat-label" style={{ marginBottom: 6 }}>
                    Skill-Based Clash Tie-Breaker (Query #11)
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Clashing Role</th>
                          <th>Student</th>
                          <th>Clash Skill Avg</th>
                          <th>Missing Role Candidate</th>
                          <th>Pref Rank</th>
                          <th>Missing Skill Avg</th>
                          <th>Recommendation</th>
                        </tr>
                      </thead>
                      <tbody>
                        {t.tieBreakers.map((tb, idx) => (
                          <tr key={`${tb.studentID}-${tb.candidateMissingRole}-${idx}`}>
                            <td className="mono">{tb.clashingRole}</td>
                            <td>
                              <span className="mono">{tb.studentID}</span> {tb.student}
                            </td>
                            <td className="mono">{tb.clashRoleSkillAvg}</td>
                            <td className="mono">{tb.candidateMissingRole}</td>
                            <td className="mono">
                              {tb.prefRankForMissingRole !== null
                                ? `#${tb.prefRankForMissingRole}`
                                : "—"}
                            </td>
                            <td className="mono">{tb.missingRoleSkillAvg}</td>
                            <td>
                              <strong>{tb.tieBreakerRecommendation}</strong>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <ExplainExpander
                label="Explain team classifications"
                items={t.explanations}
                defaultOpen
              />
            </div>
          ))
        )}
      </div>

      <div className="grid-2">
        <div className="card">
          <h2 className="card-title">Create Team &amp; Assign Member</h2>
          <form onSubmit={handleCreateTeam} className="stack" style={{ marginTop: 12 }}>
            <div className="form-grid">
              <div className="field">
                <label>Team Name</label>
                <input
                  required
                  value={newTeamName}
                  onChange={(e) => setNewTeamName(e.target.value)}
                  placeholder="Team Orange"
                />
              </div>
              <div className="field">
                <label>Belongs to Project</label>
                <select
                  value={newTeamProj}
                  onChange={(e) => setNewTeamProj(e.target.value)}
                >
                  {projects.map((p) => (
                    <option key={p.projectName} value={p.projectName}>
                      {p.projectName}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <button type="submit" className="btn btn-primary">
              <Plus size={15} />
              Create Team
            </button>
          </form>

          <hr style={{ border: "none", borderTop: "1px solid var(--ink-border)", margin: "18px 0" }} />

          <form onSubmit={handleAssign} className="stack">
            <div className="form-grid">
              <div className="field">
                <label>Student</label>
                <select
                  value={assignStudentId}
                  onChange={(e) => setAssignStudentId(e.target.value)}
                >
                  {students.map((s) => (
                    <option key={s.studentID} value={s.studentID}>
                      {s.studentID} — {s.studentName} ({s.teamName || "Unassigned"})
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Target Team</label>
                <select
                  value={assignTeamName}
                  onChange={(e) => setAssignTeamName(e.target.value)}
                >
                  <option value="">Unassign from team</option>
                  {teams.map((t) => (
                    <option key={t.teamName} value={t.teamName}>
                      {t.teamName}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Actual Assigned Role (optional)</label>
                <select
                  value={assignRole}
                  disabled={!assignTeamName}
                  onChange={(e) => setAssignRole(e.target.value)}
                >
                  <option value="">None</option>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>
                      {r.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <button type="submit" className="btn btn-primary" disabled={!assignStudentId}>
              <UserPlus size={15} />
              Apply Assignment
            </button>
          </form>
        </div>

        <div className="card">
          <h2 className="card-title">Edit Project Requirements &amp; Capacities</h2>
          <form onSubmit={handleSaveReqs} className="stack" style={{ marginTop: 12 }}>
            <div className="field">
              <label>Project</label>
              <select
                value={editProjName}
                onChange={(e) => setEditProjName(e.target.value)}
              >
                {projects.map((p) => (
                  <option key={p.projectName} value={p.projectName}>
                    {p.projectName}
                  </option>
                ))}
              </select>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Role</th>
                    <th>Required?</th>
                    <th>Capacity</th>
                  </tr>
                </thead>
                <tbody>
                  {roles.map((r) => {
                    const cap = reqMap[r.name] ?? 0;
                    const enabled = cap > 0;
                    return (
                      <tr key={r.name}>
                        <td className="mono">{r.name}</td>
                        <td>
                          <input
                            type="checkbox"
                            checked={enabled}
                            onChange={(e) =>
                              setReqMap((prev) => ({
                                ...prev,
                                [r.name]: e.target.checked ? prev[r.name] || 1 : 0,
                              }))
                            }
                          />
                        </td>
                        <td>
                          <input
                            type="number"
                            min={1}
                            max={10}
                            disabled={!enabled}
                            value={enabled ? cap : 1}
                            onChange={(e) =>
                              setReqMap((prev) => ({
                                ...prev,
                                [r.name]: Math.max(1, Number(e.target.value) || 1),
                              }))
                            }
                            style={{ width: 80 }}
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <button type="submit" className="btn btn-primary">
              <Save size={15} />
              Save Requirements for {editProjName}
            </button>
          </form>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Import teams.csv</h2>
              <p className="card-subtitle">
                Columns: <span className="mono">teamName,studentID</span> (optional{" "}
                <span className="mono">assignedRole,projectName</span>)
              </p>
            </div>
            <a className="btn btn-outline-ink btn-sm" href="/api/csv/samples/teams" download>
              <Download size={14} />
              Sample CSV
            </a>
          </div>
          <div className="stack">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setTeamsCsv(e.target.files?.[0] || null)}
            />
            <button
              type="button"
              className="btn btn-primary"
              disabled={!teamsCsv}
              onClick={() => handleCsv("teams", teamsCsv)}
            >
              <Upload size={15} />
              Validate &amp; Import teams.csv
            </button>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Import requirements.csv</h2>
              <p className="card-subtitle">
                Updates <span className="mono">{editProjName}</span>. Columns:{" "}
                <span className="mono">role,requiredCapacity</span>
              </p>
            </div>
            <a
              className="btn btn-outline-ink btn-sm"
              href="/api/csv/samples/requirements"
              download
            >
              <Download size={14} />
              Sample CSV
            </a>
          </div>
          <div className="stack">
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setReqsCsv(e.target.files?.[0] || null)}
            />
            <button
              type="button"
              className="btn btn-primary"
              disabled={!reqsCsv}
              onClick={() => handleCsv("requirements", reqsCsv)}
            >
              <Upload size={15} />
              Validate &amp; Import requirements.csv
            </button>
          </div>
        </div>
      </div>

      {csvErrMsg && (
        <div className="banner banner-error" style={{ flexDirection: "column" }}>
          <strong>{csvErrMsg}</strong>
          {csvErrs.length > 0 && (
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
                  {csvErrs.map((er, i) => (
                    <tr key={i}>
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
  );
}
