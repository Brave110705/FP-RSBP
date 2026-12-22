import { useEffect, useState } from "react";
import { Play, Plus, RotateCcw, Trash2 } from "lucide-react";
import { api } from "../api";
import type {
  ProjectInfo,
  RoleDef,
  StudentRec,
  TeamAssessment,
  TechnicalRulesMap,
  WhatIfChange,
  WhatIfResult,
} from "../types";
import { ScoreBar, shortRole, StatusBadge } from "../components/Badge";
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
  technicalRules?: TechnicalRulesMap;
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
  technicalRules,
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

  const runSimulation = async (toRun: WhatIfChange[], projOverride?: string | null) => {
    if (toRun.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.simulateWhatIf(
        toRun,
        projOverride !== undefined ? projOverride : selectedProject || null
      );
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

  const runPreset = (presetChanges: WhatIfChange[], projScope: string) => {
    setChanges(presetChanges);
    void runSimulation(presetChanges, projScope);
  };

  const addStage = (e: React.FormEvent) => {
    e.preventDefault();
    let item: WhatIfChange;
    if (changeType === "move_student") {
      item = { type: "move_student", studentID, targetTeamName: targetTeam || null };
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
      item = { type: changeType, projectName: targetProj || null, role, requiredCapacity: capacity };
    } else {
      item = { type: "remove_role", projectName: targetProj || null, role };
    }
    setChanges([...changes, item]);
  };

  const describeChange = (ch: WhatIfChange) => {
    if (ch.type === "move_student") return `Move ${ch.studentID} → ${ch.targetTeamName || "Unassigned"}`;
    if (ch.type === "change_ranks") {
      return `Re-rank ${ch.studentID}: ${(ch.ranks || []).map((r) => `R${r.rank}:${shortRole(r.role)}`).join(", ")}`;
    }
    if (ch.type === "add_role") return `${ch.projectName}: +${shortRole(ch.role)} (×${ch.requiredCapacity})`;
    if (ch.type === "remove_role") return `${ch.projectName}: -${shortRole(ch.role)}`;
    return `${ch.projectName}: ${shortRole(ch.role)} → ×${ch.requiredCapacity}`;
  };

  const hasTeamSilver = teams.some((t) => t.teamName === "Team Silver");
  const hasTeamAmber = teams.some((t) => t.teamName === "Team Amber");

  return (
    <div className="whatif-workspace">
      {/* Left Pane: Presets & Change Builder */}
      <div className="whatif-pane card stack" style={{ gap: 12 }}>
        <div className="row-wrap" style={{ justifyContent: "space-between" }}>
          <div>
            <h2 className="card-title">Stage Changes</h2>
            <p className="card-subtitle">Non-destructive rollback · 0 DB writes</p>
          </div>
          <ExplainExpander
            label="Why?"
            items={[]}
            technicalRule={technicalRules?.what_if_simulation}
          />
        </div>

        {/* 1-Click Presets */}
        <div>
          <div className="rail-section-title">Quick Demo Presets</div>
          <div className="preset-strip">
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              onClick={() =>
                runPreset(
                  [
                    { type: "move_student", studentID: "S002", targetTeamName: null },
                    { type: "move_student", studentID: "S007", targetTeamName: "Team Red", assignedRole: "BackendField" },
                  ],
                  "KBSE Final Project"
                )
              }
            >
              Red: Budi → Gita
            </button>
            {hasTeamSilver && (
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                style={{ borderColor: "var(--emerald-border)", color: "var(--emerald-text)" }}
                onClick={() =>
                  runPreset(
                    [
                      { type: "move_student", studentID: "S002", targetTeamName: "Team Silver", assignedRole: "FrontendField" },
                      { type: "move_student", studentID: "S046", targetTeamName: "Team Red", assignedRole: "BackendField" },
                    ],
                    "KBSE Final Project"
                  )
                }
              >
                Safe Swap: Budi ⇄ Arya
              </button>
            )}
            {hasTeamAmber && (
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                onClick={() =>
                  runPreset(
                    [
                      { type: "move_student", studentID: "S028", targetTeamName: null },
                      { type: "move_student", studentID: "S048", targetTeamName: "Team Amber", assignedRole: "DatabaseField" },
                    ],
                    "Smart Campus Transit"
                  )
                }
              >
                Amber: Hana → Candra
              </button>
            )}
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              style={{ borderColor: "var(--crimson-border)", color: "var(--crimson-text)" }}
              onClick={() =>
                runPreset(
                  [
                    { type: "move_student", studentID: "S001", targetTeamName: "Team Blue" },
                    { type: "move_student", studentID: "S005", targetTeamName: "Team Red" },
                  ],
                  "KBSE Final Project"
                )
              }
            >
              Unsafe: Andi ⇄ Eka
            </button>
          </div>
        </div>

        {/* Custom Change Form */}
        <form onSubmit={addStage} className="stack" style={{ gap: 8, paddingTop: 10, borderTop: "1px solid var(--border)" }}>
          <div className="field">
            <label>Change Type</label>
            <select
              value={changeType}
              onChange={(e) => setChangeType(e.target.value as WhatIfChange["type"])}
            >
              <option value="move_student">Move / Unassign Student</option>
              <option value="change_ranks">Re-rank Student Preferences</option>
              <option value="add_role">Add Required Role</option>
              <option value="remove_role">Remove Required Role</option>
              <option value="change_capacity">Change Role Capacity</option>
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
            <div className="form-grid">
              {[
                { label: "Rank 1", val: rank1, set: setRank1 },
                { label: "Rank 2", val: rank2, set: setRank2 },
                { label: "Rank 3", val: rank3, set: setRank3 },
              ].map((rk) => (
                <div key={rk.label} className="field">
                  <label>{rk.label}</label>
                  <select value={rk.val} onChange={(e) => rk.set(e.target.value)}>
                    {roles.map((r) => (
                      <option key={r.name} value={r.name}>{shortRole(r.name)}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          )}

          {(changeType === "add_role" || changeType === "remove_role" || changeType === "change_capacity") && (
            <div className="form-grid">
              <div className="field">
                <label>Project</label>
                <select value={targetProj} onChange={(e) => setTargetProj(e.target.value)}>
                  {projects.map((p) => (
                    <option key={p.projectName} value={p.projectName}>{p.projectName}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Role</label>
                <select value={role} onChange={(e) => setRole(e.target.value)}>
                  {roles.map((r) => (
                    <option key={r.name} value={r.name}>{shortRole(r.name)}</option>
                  ))}
                </select>
              </div>
            </div>
          )}

          {(changeType === "add_role" || changeType === "change_capacity") && (
            <div className="field">
              <label>Capacity</label>
              <input
                type="number"
                min={1}
                max={10}
                value={capacity}
                onChange={(e) => setCapacity(Math.max(1, Number(e.target.value) || 1))}
              />
            </div>
          )}

          <button type="submit" className="btn btn-outline-ink btn-sm">
            <Plus size={13} />
            Stage Change
          </button>
        </form>

        {/* Staged Queue */}
        <div style={{ paddingTop: 10, borderTop: "1px solid var(--border)" }} className="stack">
          <div className="row-wrap" style={{ justifyContent: "space-between" }}>
            <span className="rail-section-title" style={{ marginBottom: 0 }}>
              Staged ({changes.length})
            </span>
            <div className="row-wrap" style={{ gap: 5 }}>
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                disabled={changes.length === 0}
                onClick={() => {
                  setChanges([]);
                  setResult(null);
                }}
              >
                <RotateCcw size={12} />
                Clear
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={changes.length === 0 || loading}
                onClick={() => runSimulation(changes)}
              >
                <Play size={12} />
                {loading ? "..." : "Simulate"}
              </button>
            </div>
          </div>

          {changes.map((ch, idx) => (
            <div
              key={idx}
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                padding: "5px 8px",
                borderRadius: 5,
                border: "1px solid var(--border)",
                backgroundColor: "var(--bg-canvas)",
              }}
            >
              <span className="mono" style={{ fontSize: 11.5 }}>
                {idx + 1}. {describeChange(ch)}
              </span>
              <button
                type="button"
                className="btn btn-outline-ink btn-icon"
                onClick={() => setChanges(changes.filter((_, i) => i !== idx))}
              >
                <Trash2 size={11} />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Right Pane: Before vs After Comparison */}
      <div className="whatif-pane card stack">
        {error && <div className="banner banner-error">{error}</div>}

        {!result ? (
          <div style={{ padding: "80px 16px", textAlign: "center", color: "var(--ink-muted)" }}>
            <div style={{ fontWeight: 600, color: "var(--ink)", marginBottom: 4 }}>
              Simulation Results
            </div>
            <div style={{ fontSize: 12.5 }}>
              Pick a preset on the left or stage custom changes to inspect Before vs. After scores.
            </div>
          </div>
        ) : (
          <>
            <div className="row-wrap" style={{ justifyContent: "space-between", paddingBottom: 8, borderBottom: "1px solid var(--border)" }}>
              <strong style={{ fontSize: 13.5 }}>Before vs. After Diff</strong>
              <span className="badge badge-ok">
                Rollback Verified · 0 Mutations
              </span>
            </div>

            {result.diff.map((d) => {
              const delta = d.afterScore - d.beforeScore;
              const deltaBadge = delta > 0 ? "badge-ok" : delta < 0 ? "badge-clash" : "badge-neutral";
              return (
                <div
                  key={d.teamName}
                  style={{
                    padding: 12,
                    borderRadius: 6,
                    border: "1px solid var(--border)",
                    backgroundColor: "var(--bg-canvas)",
                  }}
                >
                  <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 10 }}>
                    <div className="row-wrap">
                      <strong>{d.teamName}</strong>
                      <span style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>{d.projectName}</span>
                    </div>
                    <span className={`mono badge ${deltaBadge}`}>
                      {d.beforeScore} → {d.afterScore} ({delta >= 0 ? `+${delta}` : delta})
                    </span>
                  </div>

                  <div className="grid-2" style={{ gap: 10 }}>
                    <div className="card" style={{ padding: 10 }}>
                      <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                        <span className="stat-label">Before</span>
                        <ScoreBar score={d.beforeScore} />
                      </div>
                      <div className="row-wrap" style={{ gap: 4 }}>
                        {d.beforeClassifications.map((c) => (
                          <StatusBadge key={c} status={c} compact />
                        ))}
                      </div>
                      {d.beforeNeedsRole.length > 0 && (
                        <div style={{ marginTop: 6, fontSize: 11.5, color: "var(--ink-muted)" }}>
                          Missing: {d.beforeNeedsRole.map(shortRole).join(", ")}
                        </div>
                      )}
                    </div>

                    <div className="card" style={{ padding: 10, borderColor: "var(--accent-border)" }}>
                      <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                        <span className="stat-label" style={{ color: "var(--accent)" }}>After</span>
                        <ScoreBar score={d.afterScore} />
                      </div>
                      <div className="row-wrap" style={{ gap: 4 }}>
                        {d.afterClassifications.map((c) => (
                          <StatusBadge key={c} status={c} compact />
                        ))}
                      </div>
                      {d.afterNeedsRole.length > 0 && (
                        <div style={{ marginTop: 6, fontSize: 11.5, color: "var(--ink-muted)" }}>
                          Missing: {d.afterNeedsRole.map(shortRole).join(", ")}
                        </div>
                      )}
                    </div>
                  </div>

                  <ExplainExpander
                    label="Why?"
                    items={[d.afterReasoningTrace, ...d.afterExplanations].filter(Boolean)}
                  />
                </div>
              );
            })}
          </>
        )}
      </div>
    </div>
  );
}
