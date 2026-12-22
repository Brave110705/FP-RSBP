import { useEffect, useMemo, useRef, useState } from "react";
import {
  Download,
  Eye,
  FolderPlus,
  Plus,
  Save,
  Search,
  Trash2,
  Upload,
  UserPlus,
  X,
} from "lucide-react";
import type {
  ProjectCreatePayload,
  ProjectInfo,
  RoleDef,
  StudentRec,
  TeamAssessment,
  TechnicalRulesMap,
} from "../types";
import {
  PenaltyChips,
  ScoreBar,
  shortRole,
  shortTieBreaker,
  StatusBadge,
} from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";
import { Pagination } from "../components/Pagination";

interface TeamsPageProps {
  teams: TeamAssessment[];
  students: StudentRec[];
  roles: RoleDef[];
  projects: ProjectInfo[];
  selectedProject: string;
  isLive?: boolean;
  technicalRules?: TechnicalRulesMap;
  onCreateProject: (payload: ProjectCreatePayload) => Promise<ProjectInfo>;
  onDeleteProject: (projectName: string, teamCount: number) => void;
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

const PAGE_SIZE = 5;

export function TeamsPage({
  teams,
  students,
  roles,
  projects,
  selectedProject,
  isLive = true,
  technicalRules,
  onCreateProject,
  onDeleteProject,
  onCreateTeam,
  onDeleteTeam,
  onAssignStudent,
  onUpdateRequirements,
  onUploadCsv,
}: TeamsPageProps) {
  const [subTab, setSubTab] = useState<"overview" | "manage" | "requirements">("overview");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"ALL" | "BALANCED" | "ISSUES">("ALL");
  const [page, setPage] = useState(1);
  const [inspectedTeamName, setInspectedTeamName] = useState<string | null>(null);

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
  const pendingSelectProjRef = useRef<string | null>(null);
  const [reqMap, setReqMap] = useState<Record<string, number>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [newProjModalOpen, setNewProjModalOpen] = useState(false);
  const [newProjName, setNewProjName] = useState("");
  const [newProjReqMap, setNewProjReqMap] = useState<Record<string, number>>({});
  const [newProjErr, setNewProjErr] = useState<string | null>(null);
  const [creatingProj, setCreatingProj] = useState(false);

  const [teamsCsv, setTeamsCsv] = useState<File | null>(null);
  const [reqsCsv, setReqsCsv] = useState<File | null>(null);
  const [csvErrMsg, setCsvErrMsg] = useState<string | null>(null);
  const [csvErrs, setCsvErrs] = useState<CsvErr[]>([]);

  useEffect(() => {
    if (pendingSelectProjRef.current) {
      const match = projects.find((p) => p.projectName === pendingSelectProjRef.current);
      if (match) {
        setEditProjName(match.projectName);
        setNewTeamProj(match.projectName);
        pendingSelectProjRef.current = null;
        return;
      }
    }
    if (selectedProject && projects.some((p) => p.projectName === selectedProject)) {
      setNewTeamProj(selectedProject);
      setEditProjName(selectedProject);
      return;
    }
    if (projects.length > 0) {
      setEditProjName((prev) =>
        projects.some((p) => p.projectName === prev) ? prev : projects[0].projectName
      );
      setNewTeamProj((prev) =>
        projects.some((p) => p.projectName === prev) ? prev : projects[0].projectName
      );
    } else {
      setEditProjName("");
      setNewTeamProj("");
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

  const filteredTeams = useMemo(() => {
    const q = search.trim().toLowerCase();
    return teams.filter((t) => {
      const isBal = t.classifications.includes("BalancedTeam");
      if (statusFilter === "BALANCED" && !isBal) return false;
      if (statusFilter === "ISSUES" && isBal) return false;
      if (!q) return true;
      const hay = `${t.teamName} ${t.projectName} ${t.members.map((m) => m.studentName).join(" ")}`.toLowerCase();
      return hay.includes(q);
    });
  }, [teams, search, statusFilter]);

  useEffect(() => {
    setPage(1);
  }, [search, statusFilter, selectedProject]);

  const pagedTeams = filteredTeams.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const inspectedTeam = teams.find((t) => t.teamName === inspectedTeamName) || null;

  const handleCreateTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    setMsg(null);
    try {
      await onCreateTeam(newTeamName, newTeamProj || null);
      setNewTeamName("");
      setMsg(`Created team "${newTeamName}".`);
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
      setMsg("Updated student assignment.");
    } catch (ex) {
      setErr(ex instanceof Error ? ex.message : "Assignment failed");
    }
  };

  const openNewProjectModal = () => {
    setNewProjName("");
    setNewProjErr(null);
    const defaults: Record<string, number> = {};
    const defaultRoles = new Set(["FrontendField", "BackendField", "UIUXField"]);
    for (const r of roles) {
      defaults[r.name] = defaultRoles.has(r.name) ? 1 : 0;
    }
    setNewProjReqMap(defaults);
    setNewProjModalOpen(true);
  };

  const handleCreateProjectSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setNewProjErr(null);
    const trimmed = newProjName.trim();
    if (!trimmed) {
      setNewProjErr("Project name is required.");
      return;
    }
    if (projects.some((p) => p.projectName.trim().toLowerCase() === trimmed.toLowerCase())) {
      setNewProjErr(`Project "${trimmed}" already exists.`);
      return;
    }
    const list = Object.entries(newProjReqMap)
      .filter(([, cap]) => cap > 0)
      .map(([role, requiredCapacity]) => ({ role, requiredCapacity }));
    if (list.length === 0) {
      setNewProjErr("Select at least one required role with capacity >= 1.");
      return;
    }
    setCreatingProj(true);
    try {
      pendingSelectProjRef.current = trimmed;
      const created = await onCreateProject({ projectName: trimmed, requirements: list });
      setEditProjName(created.projectName);
      setNewTeamProj(created.projectName);
      setNewProjModalOpen(false);
      setErr(null);
      setMsg(`Created project "${created.projectName}" (${created.requirements.length} required roles).`);
    } catch (ex) {
      pendingSelectProjRef.current = null;
      setNewProjErr(ex instanceof Error ? ex.message : "Failed to create project");
    } finally {
      setCreatingProj(false);
    }
  };

  const selectedEditProject = projects.find((p) => p.projectName === editProjName);
  const selectedEditTeamCount = selectedEditProject?.teamCount ?? teams.filter((t) => t.projectName === editProjName).length;
  const fallbackReadOnlyTip = "Read-only Fallback Snapshot mode — connect to Live Neo4j to modify projects";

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
      setMsg(`Saved requirements for ${editProjName}.`);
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

      {/* Compact Sub-Tab Bar */}
      <div className="row-wrap" style={{ justifyContent: "space-between" }}>
        <div className="subtab-bar">
          <button
            type="button"
            className={`subtab-btn ${subTab === "overview" ? "active" : ""}`}
            onClick={() => setSubTab("overview")}
          >
            Teams ({teams.length})
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "manage" ? "active" : ""}`}
            onClick={() => setSubTab("manage")}
          >
            Create &amp; Assign
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "requirements" ? "active" : ""}`}
            onClick={() => setSubTab("requirements")}
          >
            Requirements &amp; CSV
          </button>
        </div>

        {subTab === "overview" && (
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
                placeholder="Filter team or member..."
                style={{ paddingLeft: 28, width: 200 }}
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as "ALL" | "BALANCED" | "ISSUES")}
            >
              <option value="ALL">All Statuses</option>
              <option value="BALANCED">Balanced Only</option>
              <option value="ISSUES">With Issues</option>
            </select>
          </div>
        )}
      </div>

      {/* SUBTAB 1: Compact Paginated Summary Table */}
      {subTab === "overview" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Team Compatibility Summary</h2>
              <p className="card-subtitle">
                Click any row to inspect role coverage, members, and skill tie-breakers.
              </p>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Team</th>
                  <th>Project</th>
                  <th>Score</th>
                  <th>Members</th>
                  <th>Roles (OK / Clash / Miss)</th>
                  <th>Penalties &amp; Status</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {pagedTeams.length === 0 ? (
                  <tr>
                    <td colSpan={7} style={{ textAlign: "center", color: "var(--ink-muted)", padding: 24 }}>
                      No teams match the active filter.
                    </td>
                  </tr>
                ) : (
                  pagedTeams.map((t) => {
                    const okCnt = t.roleDistribution.filter((r) => r.isMet).length;
                    const clashCnt = t.roleDistribution.filter((r) => r.isClash).length;
                    const missCnt = t.roleDistribution.filter((r) => r.isMissing).length;
                    const selected = inspectedTeamName === t.teamName;
                    return (
                      <tr
                        key={t.teamName}
                        className={`clickable-row ${selected ? "selected-row" : ""}`}
                        onClick={() => setInspectedTeamName(t.teamName)}
                      >
                        <td>
                          <strong>{t.teamName}</strong>
                        </td>
                        <td style={{ color: "var(--ink-muted)" }}>{t.projectName}</td>
                        <td>
                          <ScoreBar score={t.compatibilityScore} />
                        </td>
                        <td className="mono">{t.memberCount}</td>
                        <td className="mono">
                          <span style={{ color: "var(--emerald-text)" }}>{okCnt}</span>
                          {" / "}
                          <span style={{ color: clashCnt > 0 ? "var(--crimson-text)" : "var(--ink-muted)" }}>
                            {clashCnt}
                          </span>
                          {" / "}
                          <span style={{ color: missCnt > 0 ? "var(--amber-text)" : "var(--ink-muted)" }}>
                            {missCnt}
                          </span>
                        </td>
                        <td>
                          <PenaltyChips team={t} />
                        </td>
                        <td
                          style={{ textAlign: "right", whiteSpace: "nowrap" }}
                          onClick={(e) => e.stopPropagation()}
                        >
                          <div className="row-wrap" style={{ justifyContent: "flex-end", gap: 4 }}>
                            <button
                              type="button"
                              className="btn btn-outline-ink btn-sm"
                              onClick={() => setInspectedTeamName(t.teamName)}
                            >
                              <Eye size={12} />
                              Inspect
                            </button>
                            <button
                              type="button"
                              className="btn btn-outline-ink btn-icon"
                              title={`Delete ${t.teamName}`}
                              onClick={() => onDeleteTeam(t.teamName)}
                            >
                              <Trash2 size={13} />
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
            totalItems={filteredTeams.length}
            onPageChange={setPage}
          />
        </div>
      )}

      {/* SUBTAB 2: Create Team & Assign Member */}
      {subTab === "manage" && (
        <div className="grid-2">
          <div className="card">
            <h2 className="card-title">Create Team</h2>
            <form onSubmit={handleCreateTeam} className="stack" style={{ marginTop: 10 }}>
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
                  <label>Project</label>
                  <select value={newTeamProj} onChange={(e) => setNewTeamProj(e.target.value)}>
                    {projects.map((p) => (
                      <option key={p.projectName} value={p.projectName}>
                        {p.projectName}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <button type="submit" className="btn btn-primary">
                  <Plus size={14} />
                  Create Team
                </button>
              </div>
            </form>
          </div>

          <div className="card">
            <h2 className="card-title">Assign Student to Team</h2>
            <form onSubmit={handleAssign} className="stack" style={{ marginTop: 10 }}>
              <div className="form-grid">
                <div className="field">
                  <label>Student</label>
                  <select value={assignStudentId} onChange={(e) => setAssignStudentId(e.target.value)}>
                    {students.map((s) => (
                      <option key={s.studentID} value={s.studentID}>
                        {s.studentID} — {s.studentName} ({s.teamName || "Unassigned"})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Target Team</label>
                  <select value={assignTeamName} onChange={(e) => setAssignTeamName(e.target.value)}>
                    <option value="">Unassign</option>
                    {teams.map((t) => (
                      <option key={t.teamName} value={t.teamName}>
                        {t.teamName}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Assigned Role (optional)</label>
                  <select
                    value={assignRole}
                    disabled={!assignTeamName}
                    onChange={(e) => setAssignRole(e.target.value)}
                  >
                    <option value="">None</option>
                    {roles.map((r) => (
                      <option key={r.name} value={r.name}>
                        {shortRole(r.name)}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <button type="submit" className="btn btn-primary" disabled={!assignStudentId}>
                  <UserPlus size={14} />
                  Apply Assignment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* SUBTAB 3: Requirements & CSV */}
      {subTab === "requirements" && (
        <div className="grid-2">
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Project Role Capacities</h2>
                <p className="card-subtitle">
                  Create projects or edit required role capacities.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={openNewProjectModal}
                disabled={!isLive}
                title={!isLive ? fallbackReadOnlyTip : "Create a new project with initial role capacities"}
              >
                <FolderPlus size={13} />
                + New Project
              </button>
            </div>
            <form onSubmit={handleSaveReqs} className="stack">
              <div className="field">
                <label>Project</label>
                <div className="row-wrap" style={{ gap: 6 }}>
                  <select
                    value={editProjName}
                    onChange={(e) => setEditProjName(e.target.value)}
                    style={{ flex: 1, minWidth: 180 }}
                  >
                    {projects.map((p) => (
                      <option key={p.projectName} value={p.projectName}>
                        {p.projectName}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    className="btn btn-outline-ink btn-sm"
                    disabled={!isLive || !editProjName}
                    title={
                      !isLive
                        ? fallbackReadOnlyTip
                        : selectedEditTeamCount > 0
                        ? `Referenced by ${selectedEditTeamCount} team(s) — remove teams first`
                        : `Delete project "${editProjName}"`
                    }
                    onClick={() => {
                      if (editProjName) onDeleteProject(editProjName, selectedEditTeamCount);
                    }}
                    style={{ color: isLive && editProjName ? "var(--crimson-text)" : undefined }}
                  >
                    <Trash2 size={13} />
                    Delete Project
                  </button>
                </div>
              </div>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Role</th>
                      <th>Required</th>
                      <th>Capacity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roles.map((r) => {
                      const cap = reqMap[r.name] ?? 0;
                      const enabled = cap > 0;
                      return (
                        <tr key={r.name}>
                          <td>{shortRole(r.name)}</td>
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
                              style={{ width: 68 }}
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <div>
                <button type="submit" className="btn btn-primary">
                  <Save size={14} />
                  Save Requirements
                </button>
              </div>
            </form>
          </div>

          <div className="stack">
            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Import teams.csv</h2>
                  <p className="card-subtitle mono">teamName,studentID[,assignedRole,projectName]</p>
                </div>
                <a className="btn btn-outline-ink btn-sm" href="/api/csv/samples/teams" download>
                  <Download size={12} />
                  Sample
                </a>
              </div>
              <div className="row-wrap">
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => setTeamsCsv(e.target.files?.[0] || null)}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={!teamsCsv}
                  onClick={() => handleCsv("teams", teamsCsv)}
                >
                  <Upload size={13} />
                  Import
                </button>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <div>
                  <h2 className="card-title">Import requirements.csv</h2>
                  <p className="card-subtitle mono">role,requiredCapacity ({editProjName})</p>
                </div>
                <a className="btn btn-outline-ink btn-sm" href="/api/csv/samples/requirements" download>
                  <Download size={12} />
                  Sample
                </a>
              </div>
              <div className="row-wrap">
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => setReqsCsv(e.target.files?.[0] || null)}
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={!reqsCsv}
                  onClick={() => handleCsv("requirements", reqsCsv)}
                >
                  <Upload size={13} />
                  Import
                </button>
              </div>
            </div>

            {csvErrMsg && (
              <div className="banner banner-error" style={{ flexDirection: "column" }}>
                <strong>{csvErrMsg}</strong>
                {csvErrs.map((er, i) => (
                  <div key={i} className="mono" style={{ fontSize: 11.5 }}>
                    Row {er.row} ({er.field}): {er.message}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* FOCUSED TEAM DETAIL DRAWER */}
      {inspectedTeam && (
        <div
          className="drawer-backdrop"
          onClick={() => setInspectedTeamName(null)}
          role="dialog"
          aria-modal="true"
        >
          <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <div>
                <div className="row-wrap">
                  <h2 style={{ margin: 0, fontSize: 16 }}>{inspectedTeam.teamName}</h2>
                  <span className="badge badge-neutral">{inspectedTeam.projectName}</span>
                  <ScoreBar score={inspectedTeam.compatibilityScore} />
                </div>
                <div className="row-wrap" style={{ marginTop: 6 }}>
                  {inspectedTeam.classifications.map((c) => (
                    <StatusBadge key={c} status={c} compact />
                  ))}
                  {inspectedTeam.hasIncompatibleAssignment && (
                    <StatusBadge status="HighlyIncompatibleAssignment" compact />
                  )}
                </div>
              </div>
              <button
                type="button"
                className="btn btn-outline-ink btn-icon"
                onClick={() => setInspectedTeamName(null)}
                aria-label="Close drawer"
              >
                <X size={15} />
              </button>
            </div>

            <div className="drawer-body">
              <div>
                <div className="rail-section-title">Penalty Breakdown</div>
                <PenaltyChips team={inspectedTeam} />
                <ExplainExpander
                  label="Why?"
                  items={inspectedTeam.explanations}
                  technicalRule={technicalRules?.compatibility_score}
                />
              </div>

              <div>
                <div className="rail-section-title">Role Coverage</div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Role</th>
                        <th>Ratio</th>
                        <th>Primary Members</th>
                      </tr>
                    </thead>
                    <tbody>
                      {inspectedTeam.roleDistribution.map((rd) => (
                        <tr key={rd.role}>
                          <td>{shortRole(rd.role)}</td>
                          <td
                            className="mono"
                            style={{
                              fontWeight: 700,
                              color: rd.isClash
                                ? "var(--crimson-text)"
                                : rd.isMissing
                                ? "var(--amber-text)"
                                : "var(--emerald-text)",
                            }}
                          >
                            {rd.count}/{rd.capacity}
                          </td>
                          <td>{rd.students.join(", ") || "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div>
                <div className="rail-section-title">Members ({inspectedTeam.members.length})</div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Primary</th>
                        <th>Assigned</th>
                      </tr>
                    </thead>
                    <tbody>
                      {inspectedTeam.members.map((m) => (
                        <tr key={m.studentID}>
                          <td className="mono" style={{ color: "var(--ink-muted)" }}>{m.studentID}</td>
                          <td><strong>{m.studentName}</strong></td>
                          <td>{shortRole(m.primaryRole)}</td>
                          <td>
                            <div className="row-wrap" style={{ gap: 4 }}>
                              <span>{shortRole(m.assignedRole)}</span>
                              {m.highlyIncompatible && (
                                <StatusBadge status="HighlyIncompatibleAssignment" compact />
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {inspectedTeam.tieBreakers && inspectedTeam.tieBreakers.length > 0 && (
                <div>
                  <div className="rail-section-title">Skill Tie-Breaker (Query #11)</div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Student</th>
                          <th>Clash Avg</th>
                          <th>Missing Avg</th>
                          <th>Verdict</th>
                        </tr>
                      </thead>
                      <tbody>
                        {inspectedTeam.tieBreakers.map((tb, idx) => {
                          const short = shortTieBreaker(
                            tb.tieBreakerRecommendation,
                            tb.candidateMissingRole
                          );
                          return (
                            <tr key={`${tb.studentID}-${tb.candidateMissingRole}-${idx}`}>
                              <td>
                                <span className="mono" style={{ color: "var(--ink-muted)", marginRight: 5 }}>
                                  {tb.studentID}
                                </span>
                                {tb.student}
                              </td>
                              <td className="mono">{tb.clashRoleSkillAvg}</td>
                              <td className="mono">
                                {tb.missingRoleSkillAvg}
                                {tb.prefRankForMissingRole ? ` (R${tb.prefRankForMissingRole})` : ""}
                              </td>
                              <td>
                                <span
                                  className={`badge ${short.isPivot ? "badge-ok" : "badge-neutral"}`}
                                  title={tb.tieBreakerRecommendation}
                                >
                                  {short.label}
                                </span>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
      {/* Compact Modal: Create New Project */}
      {newProjModalOpen && (
        <div
          className="modal-backdrop"
          onClick={() => {
            if (!creatingProj) setNewProjModalOpen(false);
          }}
        >
          <div
            className="modal-box"
            style={{ maxWidth: 480 }}
            onClick={(e) => e.stopPropagation()}
          >
            <div className="card-header" style={{ marginBottom: 10 }}>
              <div>
                <h2 className="card-title">Create New Project</h2>
                <p className="card-subtitle">
                  Define project name and initial required role capacities.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-outline-ink btn-icon"
                onClick={() => setNewProjModalOpen(false)}
                disabled={creatingProj}
                aria-label="Close modal"
              >
                <X size={14} />
              </button>
            </div>

            {newProjErr && (
              <div className="banner banner-error" style={{ marginBottom: 10 }}>
                {newProjErr}
              </div>
            )}

            <form onSubmit={handleCreateProjectSubmit} className="stack">
              <div className="field">
                <label>Project Name</label>
                <input
                  required
                  autoFocus
                  value={newProjName}
                  onChange={(e) => setNewProjName(e.target.value)}
                  placeholder="e.g., Campus Marketplace Platform"
                />
              </div>

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Role</th>
                      <th>Required</th>
                      <th>Capacity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {roles.map((r) => {
                      const cap = newProjReqMap[r.name] ?? 0;
                      const enabled = cap > 0;
                      return (
                        <tr key={r.name}>
                          <td>{shortRole(r.name)}</td>
                          <td>
                            <input
                              type="checkbox"
                              checked={enabled}
                              onChange={(e) =>
                                setNewProjReqMap((prev) => ({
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
                                setNewProjReqMap((prev) => ({
                                  ...prev,
                                  [r.name]: Math.max(1, Number(e.target.value) || 1),
                                }))
                              }
                              style={{ width: 64 }}
                            />
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="row-wrap" style={{ justifyContent: "space-between", paddingTop: 4 }}>
                <span className="mono" style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>
                  Team size:{" "}
                  {Object.values(newProjReqMap).reduce((acc, v) => acc + (v > 0 ? v : 0), 0)}
                </span>
                <div className="row-wrap" style={{ gap: 6 }}>
                  <button
                    type="button"
                    className="btn btn-outline-ink"
                    onClick={() => setNewProjModalOpen(false)}
                    disabled={creatingProj}
                  >
                    Cancel
                  </button>
                  <button type="submit" className="btn btn-primary" disabled={creatingProj}>
                    <Plus size={14} />
                    {creatingProj ? "Creating..." : "Create Project"}
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
