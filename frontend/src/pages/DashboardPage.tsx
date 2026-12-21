import { BookOpen, Database, FolderPlus, Layers, Users } from "lucide-react";
import type { DashboardData, NavTab } from "../types";
import { StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface DashboardPageProps {
  data: DashboardData | null;
  onLoadFullKb: () => void;
  onLoadSection6: () => void;
  onLoadExtended: () => void;
  onNavigate: (tab: NavTab) => void;
}

export function DashboardPage({
  data,
  onLoadFullKb,
  onLoadSection6,
  onLoadExtended,
  onNavigate,
}: DashboardPageProps) {
  if (!data || data.isEmpty) {
    return (
      <div className="card">
        <h2 className="card-title">Welcome to TeamFit KBSE</h2>
        <p className="card-subtitle" style={{ marginTop: 8, marginBottom: 16 }}>
          The Neo4j knowledge graph is currently empty. Load the full 20-student knowledge base
          (default) or one of the smaller scenarios to run live Cypher reasoning.
        </p>
        <div className="row-wrap">
          <button type="button" className="btn btn-primary" onClick={onLoadFullKb}>
            <BookOpen size={16} />
            Load full knowledge base (20 students)
          </button>
          <button type="button" className="btn btn-outline-ink" onClick={onLoadSection6}>
            <Database size={16} />
            Load Section 6 dataset
          </button>
          <button type="button" className="btn btn-outline-ink" onClick={onLoadExtended}>
            <Layers size={16} />
            Load extended dataset (14 students)
          </button>
        </div>
      </div>
    );
  }

  const cc = data.classificationCounts;

  return (
    <div className="stack">
      <div className="grid-stats">
        <div className="card">
          <div className="stat-label">Project Scope</div>
          <div style={{ fontSize: 18, fontWeight: 700, marginTop: 8 }}>
            {data.selectedProject || `All Projects (${data.projects.length})`}
          </div>
          <div className="card-subtitle mono" style={{ marginTop: 4 }}>
            {data.selectedProject ? `Team size: ${data.teamSize} members` : `${data.totalTeams} teams total`}
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Average Team Score</div>
          <div className="stat-value">{data.averageScore}/100</div>
          <div className="card-subtitle">Live Query #12 compatibility formula</div>
        </div>
        <div className="card">
          <div className="stat-label">Total Students</div>
          <div className="stat-value">{data.totalStudents}</div>
          <div className="card-subtitle">
            <span className="mono">{data.unassignedStudents}</span> unassigned
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Incompatible Assignments</div>
          <div className="stat-value">{cc.HighlyIncompatibleAssignment ?? 0}</div>
          <div className="card-subtitle">Query #10 / OWL Rule 3 (Rank &ge; 3)</div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Team Classification Breakdown</h2>
              <p className="card-subtitle">
                Teams can hold multiple classifications simultaneously (e.g., Clash + Missing).
              </p>
            </div>
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              onClick={() => onNavigate("teams")}
            >
              <Users size={14} />
              View Teams
            </button>
          </div>
          <div className="stack" style={{ gap: 10 }}>
            {[
              ["DiverseTeam", cc.DiverseTeam ?? 0],
              ["BalancedTeam", cc.BalancedTeam ?? 0],
              ["TeamWithInterestClash", cc.TeamWithInterestClash ?? 0],
              ["TeamWithMissingRole", cc.TeamWithMissingRole ?? 0],
              ["TeamWithUnderfilledRole", cc.TeamWithUnderfilledRole ?? 0],
              ["HighlyIncompatibleAssignment", cc.HighlyIncompatibleAssignment ?? 0],
            ].map(([label, count]) => (
              <div
                key={String(label)}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "6px 0",
                  borderBottom: "1px solid var(--ink-border)",
                }}
              >
                <StatusBadge status={String(label)} />
                <span className="mono" style={{ fontWeight: 700, fontSize: 16 }}>
                  {count}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Projects &amp; Role Requirements</h2>
              <p className="card-subtitle">Required primary-interest capacities per team</p>
            </div>
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              onClick={() => onNavigate("teams")}
            >
              <FolderPlus size={14} />
              Edit Requirements
            </button>
          </div>
          <div className="stack" style={{ gap: 12 }}>
            {data.projects
              .filter((p) => !data.selectedProject || p.projectName === data.selectedProject)
              .map((proj) => (
                <div
                  key={proj.projectName}
                  style={{
                    padding: 10,
                    borderRadius: 8,
                    border: "1px solid var(--ink-border)",
                    backgroundColor: "rgba(1, 51, 40, 0.04)",
                  }}
                >
                  <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 6 }}>
                    <strong>{proj.projectName}</strong>
                    <span className="mono" style={{ fontSize: 12.5 }}>
                      Size: {proj.teamSize} · {proj.teamCount ?? 0} team(s)
                    </span>
                  </div>
                  <div className="row-wrap" style={{ gap: 6 }}>
                    {proj.requirements.map((r) => (
                      <span key={r.role} className="mono badge badge-neutral">
                        {r.role}: {r.requiredCapacity}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
          </div>

          <div className="row-wrap" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn-primary" onClick={onLoadFullKb}>
              <BookOpen size={15} />
              Load full knowledge base (20 students)
            </button>
            <button type="button" className="btn btn-outline-ink" onClick={onLoadSection6}>
              <Database size={15} />
              Load Section 6 dataset
            </button>
            <button type="button" className="btn btn-outline-ink" onClick={onLoadExtended}>
              <Layers size={15} />
              Load extended dataset
            </button>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Live Team Overview &amp; Compatibility Scores</h2>
            <p className="card-subtitle">
              Scores (0–100), classifications, and reasoning traces computed live by Neo4j Cypher.
            </p>
          </div>
        </div>
        <div className="stack">
          {data.teams.map((t) => (
            <div
              key={t.teamName}
              style={{
                padding: 14,
                borderRadius: 8,
                border: "1px solid var(--ink-border)",
                backgroundColor: "rgba(1, 51, 40, 0.04)",
              }}
            >
              <div className="row-wrap" style={{ justifyContent: "space-between" }}>
                <div className="row-wrap">
                  <strong>{t.teamName}</strong>
                  <span className="mono badge badge-neutral">{t.projectName}</span>
                  <span className="mono badge badge-ok">
                    Score: {t.compatibilityScore}/100
                  </span>
                </div>
                <div className="row-wrap">
                  {t.classifications.map((c) => (
                    <StatusBadge key={c} status={c} />
                  ))}
                  {t.hasIncompatibleAssignment && (
                    <StatusBadge status="HighlyIncompatibleAssignment" />
                  )}
                </div>
              </div>
              <p style={{ margin: "8px 0 0", fontSize: 13.5 }}>{t.reasoningTrace}</p>
              <ExplainExpander label="Explain detailed classifications" items={t.explanations} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
