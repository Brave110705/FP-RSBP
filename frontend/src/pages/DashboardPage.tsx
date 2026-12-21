import { Database, FolderPlus, Layers, Users } from "lucide-react";
import type { DashboardData, NavTab } from "../types";
import { StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";

interface DashboardPageProps {
  data: DashboardData | null;
  onLoadSection6: () => void;
  onLoadExtended: () => void;
  onNavigate: (tab: NavTab) => void;
}

export function DashboardPage({
  data,
  onLoadSection6,
  onLoadExtended,
  onNavigate,
}: DashboardPageProps) {
  if (!data || data.isEmpty) {
    return (
      <div className="card">
        <h2 className="card-title">Welcome to TeamFit KBSE</h2>
        <p className="card-subtitle" style={{ marginTop: 8, marginBottom: 16 }}>
          The Neo4j knowledge graph is currently empty. Load a demo dataset to run live semantic
          team compatibility reasoning, or import your own CSV files under Students / Teams.
        </p>
        <div className="row-wrap">
          <button type="button" className="btn btn-primary" onClick={onLoadSection6}>
            <Database size={16} />
            Load Section 6 demo dataset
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
          <div className="stat-label">Active Project</div>
          <div style={{ fontSize: 18, fontWeight: 700, marginTop: 8 }}>
            {data.projectName || "Unnamed Project"}
          </div>
          <div className="card-subtitle mono" style={{ marginTop: 4 }}>
            Team size: {data.teamSize} members
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Total Students</div>
          <div className="stat-value">{data.totalStudents}</div>
          <div className="card-subtitle">
            <span className="mono">{data.unassignedStudents}</span> unassigned
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Total Teams</div>
          <div className="stat-value">{data.totalTeams}</div>
          <div className="card-subtitle">Assessed live via Neo4j Cypher</div>
        </div>
        <div className="card">
          <div className="stat-label">Incompatible Assignments</div>
          <div className="stat-value">{cc.HighlyIncompatibleAssignment ?? 0}</div>
          <div className="card-subtitle">Assigned role ranked #3 or lower</div>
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
              ["Understaffed", cc.Understaffed ?? 0],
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
              <h2 className="card-title">Project Role Requirements</h2>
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
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Role</th>
                  <th>Label</th>
                  <th>Required Capacity</th>
                </tr>
              </thead>
              <tbody>
                {data.requirements.map((req) => (
                  <tr key={req.role}>
                    <td className="mono">{req.role}</td>
                    <td>{req.label}</td>
                    <td className="mono">{req.requiredCapacity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="row-wrap" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn-primary" onClick={onLoadSection6}>
              <Database size={15} />
              Load Section 6 demo dataset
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
            <h2 className="card-title">Live Team Overview</h2>
            <p className="card-subtitle">Every classification and explanation comes directly from Neo4j.</p>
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
                <strong>
                  {t.teamName}{" "}
                  <span className="mono" style={{ fontWeight: 400, fontSize: 13 }}>
                    ({t.memberCount} members)
                  </span>
                </strong>
                <div className="row-wrap">
                  {t.classifications.map((c) => (
                    <StatusBadge key={c} status={c} />
                  ))}
                  {t.isUnderstaffed && <StatusBadge status="Understaffed" />}
                  {t.hasIncompatibleAssignment && (
                    <StatusBadge status="HighlyIncompatibleAssignment" />
                  )}
                </div>
              </div>
              <ExplainExpander label="Explain classifications" items={t.explanations} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
