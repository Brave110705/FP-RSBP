import { useEffect, useState } from "react";
import { Check, Sparkles } from "lucide-react";
import { api } from "../api";
import type { AutoGenPreview, ProjectInfo } from "../types";
import { StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface AutoGeneratePageProps {
  unassignedCount: number;
  projects: ProjectInfo[];
  selectedProject: string;
  onApplied: () => Promise<void>;
}

export function AutoGeneratePage({
  unassignedCount,
  projects,
  selectedProject,
  onApplied,
}: AutoGeneratePageProps) {
  const [targetProject, setTargetProject] = useState(
    selectedProject || projects[0]?.projectName || ""
  );
  const [preview, setPreview] = useState<AutoGenPreview | null>(null);
  const [loading, setLoading] = useState(false);
  const [applying, setApplying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [appliedMsg, setAppliedMsg] = useState<string | null>(null);

  useEffect(() => {
    const next = selectedProject || projects[0]?.projectName || "";
    if (next) setTargetProject(next);
  }, [selectedProject, projects]);

  const activeProjObj = projects.find((p) => p.projectName === targetProject) || projects[0];
  const teamSize = activeProjObj?.teamSize ?? 0;

  const runPreview = async () => {
    setLoading(true);
    setError(null);
    setAppliedMsg(null);
    try {
      const data = await api.previewAutoGenerate(targetProject || null);
      setPreview(data);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to preview auto-generation");
    } finally {
      setLoading(false);
    }
  };

  const handleApply = async () => {
    if (!preview || preview.optimizedTeams.length === 0) return;
    setApplying(true);
    setError(null);
    try {
      await api.applyAutoGenerate(
        preview.projectName,
        preview.optimizedTeams.map((t) => ({
          teamName: t.teamName,
          members: t.members.map((m) => ({
            studentID: m.studentID,
            assignedRole: m.assignedRole,
          })),
        }))
      );
      setAppliedMsg(
        `Applied ${preview.optimizedTeams.length} generated team(s) to ${preview.projectName}.`
      );
      setPreview(null);
      await onApplied();
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to apply generated teams");
    } finally {
      setApplying(false);
    }
  };

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Auto Team Formation (Optimization vs Random Baseline)</h2>
            <p className="card-subtitle">
              Expands the selected project&apos;s role capacities into slots and solves
              minimum-total-rank assignment with <span className="mono">scipy.optimize.linear_sum_assignment</span>,
              then evaluates both optimized and random teams via Neo4j Cypher.
            </p>
          </div>
          <div className="row-wrap">
            <select
              value={targetProject}
              onChange={(e) => {
                setTargetProject(e.target.value);
                setPreview(null);
              }}
            >
              {projects.map((p) => (
                <option key={p.projectName} value={p.projectName}>
                  {p.projectName} (size {p.teamSize})
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn-primary"
              onClick={runPreview}
              disabled={loading || !targetProject}
            >
              <Sparkles size={15} />
              {loading ? "Computing Preview..." : "Generate Preview + Baseline"}
            </button>
            {preview && preview.optimizedTeams.length > 0 && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleApply}
                disabled={applying}
              >
                <Check size={15} />
                {applying ? "Applying..." : "Apply Preview to Database"}
              </button>
            )}
          </div>
        </div>
        <div className="row-wrap" style={{ fontSize: 13.5 }}>
          <span>
            Target project: <strong>{targetProject || "None"}</strong>
          </span>
          <span>
            Unassigned pool: <strong className="mono">{unassignedCount}</strong>
          </span>
          <span>
            Required team size: <strong className="mono">{teamSize}</strong>
          </span>
          <span>
            Max full teams:{" "}
            <strong className="mono">
              {teamSize > 0 ? Math.floor(unassignedCount / teamSize) : 0}
            </strong>
          </span>
        </div>
      </div>

      {error && <div className="banner banner-error">{error}</div>}
      {appliedMsg && <div className="banner banner-info">{appliedMsg}</div>}
      {preview?.message && <div className="banner banner-info">{preview.message}</div>}

      {preview && preview.optimizedTeams.length > 0 && (
        <>
          {preview.randomBaseline && (
            <div className="card">
              <h3 className="card-title">Side-by-Side Comparison: Optimized vs Random Baseline</h3>
              <div className="table-wrap" style={{ marginTop: 12 }}>
                <table>
                  <thead>
                    <tr>
                      <th>Metric</th>
                      <th>Optimized (linear_sum_assignment)</th>
                      <th>Random Baseline</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>Teams with Interest Clash</td>
                      <td className="mono">{preview.optimizedMetrics.clashes}</td>
                      <td className="mono">{preview.randomBaseline.metrics.clashes}</td>
                    </tr>
                    <tr>
                      <td>Missing Role Slots</td>
                      <td className="mono">{preview.optimizedMetrics.missingRoles}</td>
                      <td className="mono">{preview.randomBaseline.metrics.missingRoles}</td>
                    </tr>
                    <tr>
                      <td>Diverse Teams</td>
                      <td className="mono">{preview.optimizedMetrics.diverseTeams}</td>
                      <td className="mono">{preview.randomBaseline.metrics.diverseTeams}</td>
                    </tr>
                    <tr>
                      <td>Balanced Teams</td>
                      <td className="mono">{preview.optimizedMetrics.balancedTeams}</td>
                      <td className="mono">{preview.randomBaseline.metrics.balancedTeams}</td>
                    </tr>
                    <tr>
                      <td>Average Preference Rank Given</td>
                      <td className="mono">{preview.optimizedMetrics.averageRank}</td>
                      <td className="mono">{preview.randomBaseline.metrics.averageRank}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="stack">
            {preview.optimizedTeams.map((team) => {
              const assessment = preview.optimizedAssessments.find(
                (a) => a.teamName === team.teamName
              );
              return (
                <div key={team.teamName} className="card">
                  <div className="card-header">
                    <div className="row-wrap">
                      <h3 className="card-title">{team.teamName} (Preview)</h3>
                      {assessment && (
                        <span className="mono badge badge-ok">
                          Score: {assessment.compatibilityScore}/100
                        </span>
                      )}
                      {assessment?.classifications.map((c) => (
                        <StatusBadge key={c} status={c} />
                      ))}
                    </div>
                  </div>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Student</th>
                          <th>Assigned Role</th>
                          <th>Rank</th>
                          <th>Why Assigned</th>
                        </tr>
                      </thead>
                      <tbody>
                        {team.members.map((m) => (
                          <tr key={m.studentID}>
                            <td>
                              <span className="mono">{m.studentID}</span> {m.studentName}
                            </td>
                            <td className="mono">{m.assignedRole}</td>
                            <td className="mono">
                              {m.preferenceRank !== null ? `#${m.preferenceRank}` : "Unranked"}
                            </td>
                            <td>{m.explanation}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  {assessment && (
                    <ExplainExpander
                      label="Explain Neo4j team assessment"
                      items={[assessment.reasoningTrace, ...assessment.explanations]}
                    />
                  )}
                </div>
              );
            })}
          </div>

          <div className="card">
            <h3 className="card-title">
              Leftover Unassigned Students ({preview.leftoverStudents.length})
            </h3>
            <p className="card-subtitle" style={{ marginTop: 6 }}>
              {preview.leftoverStudents.length === 0
                ? "None — all unassigned students fit into full teams."
                : preview.leftoverStudents
                    .map((s) => `${s.studentName} (${s.studentID})`)
                    .join(", ")}
            </p>
          </div>
        </>
      )}
    </div>
  );
}
