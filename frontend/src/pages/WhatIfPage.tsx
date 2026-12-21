import { useEffect, useState } from "react";
import { Play, Plus, RotateCcw, Trash2 } from "lucide-react";
import { api } from "../api";
import type {
  ProjectInfo,
  RoleDef,
  StudentRec,
  TeamAssessment,
  WhatIfChange,
  WhatIfResult,
} from "../types";
import { StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface WhatIfPageProps {
  students: StudentRec[];
  teams: TeamAssessment[];
  roles: RoleDef[];
  projects: ProjectInfo[];
  selectedProject: string;
  changes: WhatIfChange[];
  setChanges: (next: WhatIfChange[]) => void;
  autoRunSignal: number;
}

export function WhatIfPage({
  students,
  teams,
  roles,
  projects,
  selectedProject,
  changes,
  setChanges,
  autoRunSignal,
}: WhatIfPageProps) {
  const [changeType, setChangeType] = useState<WhatIfChange["type"]>("move_student");
  const [studentID, setStudentID] = useState(students[0]?.studentID || "");
  const [targetTeam, setTargetTeam] = useState(teams[0]?.teamName || "");
  const [targetProj, setTargetProj] = useState(
    selectedProject || projects[0]?.projectName || ""
  );
  const [role, setRole] = useState(roles[0]?.name || "FrontendField");
  const [capacity, setCapacity] = useState(1);
  const [rank1, setRank1] = useState(roles[0]?.name || "FrontendField");
  const [rank2, setRank2] = useState(roles[1]?.name || "BackendField");
  const [rank3, setRank3] = useState(roles[2]?.name || "UIUXField");

  const [result, setResult] = useState<WhatIfResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!studentID && students[0]) setStudentID(students[0].studentID);
    if (!targetTeam && teams[0]) setTargetTeam(teams[0].teamName);
  }, [students, teams, studentID, targetTeam]);

  useEffect(() => {
    const next = selectedProject || projects[0]?.projectName || "";
    if (next) setTargetProj(next);
  }, [selectedProject, projects]);

  const runSimulation = async (toRun: WhatIfChange[]) => {
    if (toRun.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.simulateWhatIf(toRun, selectedProject || null);
      setResult(res);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "What-If simulation failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (autoRunSignal > 0 && changes.length > 0) {
      void runSimulation(changes);
    }
  }, [autoRunSignal]); // eslint-disable-line react-hooks/exhaustive-deps

  const addStage = (e: React.FormEvent) => {
    e.preventDefault();
    let item: WhatIfChange;
    if (changeType === "move_student") {
      item = {
        type: "move_student",
        studentID,
        targetTeamName: targetTeam || null,
      };
    } else if (changeType === "change_ranks") {
      item = {
        type: "change_ranks",
        studentID,
        ranks: [
          { rank: 1, role: rank1 },
          { rank: 2, role: rank2 },
          { rank: 3, role: rank3 },
        ],
      };
    } else if (changeType === "add_role" || changeType === "change_capacity") {
      item = {
        type: changeType,
        projectName: targetProj || null,
        role,
        requiredCapacity: capacity,
      };
    } else {
      item = {
        type: "remove_role",
        projectName: targetProj || null,
        role,
      };
    }
    setChanges([...changes, item]);
  };

  const describeChange = (ch: WhatIfChange) => {
    if (ch.type === "move_student") {
      return `Move ${ch.studentID} → ${ch.targetTeamName || "Unassigned"}`;
    }
    if (ch.type === "change_ranks") {
      return `Re-rank ${ch.studentID}: ${(ch.ranks || [])
        .map((r) => `#${r.rank} ${r.role}`)
        .join(", ")}`;
    }
    if (ch.type === "add_role") {
      return `[${ch.projectName || "Project"}] Add ${ch.role} (capacity ${ch.requiredCapacity})`;
    }
    if (ch.type === "remove_role") {
      return `[${ch.projectName || "Project"}] Remove ${ch.role}`;
    }
    return `[${ch.projectName || "Project"}] Change ${ch.role} capacity → ${ch.requiredCapacity}`;
  };

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Non-Destructive What-If Simulator</h2>
            <p className="card-subtitle">
              Applies staged changes inside an explicit Neo4j transaction, runs the live Cypher
              assessment and Query #12 score, and rolls back (<span className="mono">tx.rollback()</span>)
              so real database state stays untouched.
            </p>
          </div>
        </div>

        <form onSubmit={addStage} className="stack">
          <div className="form-grid">
            <div className="field">
              <label>Change Type</label>
              <select
                value={changeType}
                onChange={(e) => setChangeType(e.target.value as WhatIfChange["type"])}
              >
                <option value="move_student">Move student to team / unassign</option>
                <option value="change_ranks">Change student preference ranks</option>
                <option value="add_role">Add required project role</option>
                <option value="remove_role">Remove required project role</option>
                <option value="change_capacity">Change role capacity</option>
              </select>
            </div>

            {(changeType === "move_student" || changeType === "change_ranks") && (
              <div className="field">
                <label>Student</label>
                <select value={studentID} onChange={(e) => setStudentID(e.target.value)}>
                  {students.map((s) => (
                    <option key={s.studentID} value={s.studentID}>
                      {s.studentID} — {s.studentName} ({s.teamName || "Unassigned"})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {changeType === "move_student" && (
              <div className="field">
                <label>Target Team</label>
                <select value={targetTeam} onChange={(e) => setTargetTeam(e.target.value)}>
                  <option value="">Unassign</option>
                  {teams.map((t) => (
                    <option key={t.teamName} value={t.teamName}>
                      {t.teamName} ({t.projectName})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {changeType === "change_ranks" && (
              <>
                <div className="field">
                  <label>Rank 1</label>
                  <select value={rank1} onChange={(e) => setRank1(e.target.value)}>
                    {roles.map((r) => (
                      <option key={r.name} value={r.name}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Rank 2</label>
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
              </>
            )}

            {(changeType === "add_role" ||
              changeType === "remove_role" ||
              changeType === "change_capacity") && (
              <>
                <div className="field">
                  <label>Target Project</label>
                  <select value={targetProj} onChange={(e) => setTargetProj(e.target.value)}>
                    {projects.map((p) => (
                      <option key={p.projectName} value={p.projectName}>
                        {p.projectName}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label>Role</label>
                  <select value={role} onChange={(e) => setRole(e.target.value)}>
                    {roles.map((r) => (
                      <option key={r.name} value={r.name}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                </div>
              </>
            )}

            {(changeType === "add_role" || changeType === "change_capacity") && (
              <div className="field">
                <label>Required Capacity</label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={capacity}
                  onChange={(e) => setCapacity(Math.max(1, Number(e.target.value) || 1))}
                />
              </div>
            )}
          </div>

          <div className="row-wrap">
            <button type="submit" className="btn btn-outline-ink">
              <Plus size={15} />
              Stage Change
            </button>
          </div>
        </form>

        <div style={{ marginTop: 18 }}>
          <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 8 }}>
            <strong>Staged Changes ({changes.length})</strong>
            <div className="row-wrap">
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                onClick={() => {
                  setChanges([]);
                  setResult(null);
                }}
                disabled={changes.length === 0}
              >
                <RotateCcw size={13} />
                Clear
              </button>
              <button
                type="button"
                className="btn btn-primary"
                disabled={changes.length === 0 || loading}
                onClick={() => runSimulation(changes)}
              >
                <Play size={15} />
                {loading ? "Simulating..." : "Run Simulation (Rollback Safe)"}
              </button>
            </div>
          </div>

          {changes.length === 0 ? (
            <p className="card-subtitle">
              Stage one or more changes above, or click &ldquo;Simulate this&rdquo; from Suggestions.
            </p>
          ) : (
            <div className="stack" style={{ gap: 6 }}>
              {changes.map((ch, idx) => (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "8px 12px",
                    borderRadius: 8,
                    border: "1px solid var(--ink-border)",
                    backgroundColor: "rgba(1, 51, 40, 0.05)",
                  }}
                >
                  <span className="mono" style={{ fontSize: 13 }}>
                    {idx + 1}. {describeChange(ch)}
                  </span>
                  <button
                    type="button"
                    className="btn btn-outline-ink btn-sm"
                    onClick={() => setChanges(changes.filter((_, i) => i !== idx))}
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {result && (
        <div className="stack">
          <div className="banner banner-info">
            <strong>
              Transaction Rolled Back: {result.rolledBack ? "Yes" : "No"} | Real Database Verified
              Unchanged: {result.verifiedUnchanged ? "Yes (100% non-destructive)" : "Mismatch"}
            </strong>
          </div>

          {result.diff.map((d) => (
            <div key={d.teamName} className="card">
              <div className="row-wrap" style={{ justifyContent: "space-between" }}>
                <h3 className="card-title">
                  {d.teamName} ({d.projectName}) — Before vs After Diff
                </h3>
                <span className="mono badge badge-ok">
                  Score: {d.beforeScore} → {d.afterScore}
                </span>
              </div>
              <div className="grid-2" style={{ marginTop: 12 }}>
                <div>
                  <div className="stat-label" style={{ marginBottom: 6 }}>
                    Before Simulation ({d.beforeScore}/100)
                  </div>
                  <div className="row-wrap">
                    {d.beforeClassifications.map((c) => (
                      <StatusBadge key={c} status={c} />
                    ))}
                    {d.beforeClassifications.length === 0 && <span>None</span>}
                  </div>
                  <div style={{ marginTop: 6, fontSize: 13 }}>
                    <span className="mono">needsRole: {d.beforeNeedsRole.join(", ") || "None"}</span>
                  </div>
                  <ExplainExpander
                    label="Before explanations"
                    items={[d.beforeReasoningTrace, ...d.beforeExplanations].filter(Boolean)}
                  />
                </div>

                <div>
                  <div className="stat-label" style={{ marginBottom: 6 }}>
                    After Simulation (Hypothetical: {d.afterScore}/100)
                  </div>
                  <div className="row-wrap">
                    {d.afterClassifications.map((c) => (
                      <StatusBadge key={c} status={c} />
                    ))}
                    {d.afterClassifications.length === 0 && <span>None</span>}
                  </div>
                  <div style={{ marginTop: 6, fontSize: 13 }}>
                    <span className="mono">needsRole: {d.afterNeedsRole.join(", ") || "None"}</span>
                  </div>
                  {(d.addedClassifications.length > 0 || d.removedClassifications.length > 0) && (
                    <div style={{ marginTop: 6, fontSize: 13 }}>
                      {d.addedClassifications.length > 0 && (
                        <div>
                          <strong>+ Added:</strong>{" "}
                          <span className="mono">{d.addedClassifications.join(", ")}</span>
                        </div>
                      )}
                      {d.removedClassifications.length > 0 && (
                        <div>
                          <strong>- Removed:</strong>{" "}
                          <span className="mono">{d.removedClassifications.join(", ")}</span>
                        </div>
                      )}
                    </div>
                  )}
                  <ExplainExpander
                    label="After explanations"
                    items={[d.afterReasoningTrace, ...d.afterExplanations].filter(Boolean)}
                    defaultOpen
                  />
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
