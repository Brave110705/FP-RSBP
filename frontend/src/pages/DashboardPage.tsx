import { useEffect, useState } from "react";
import { BookOpen, Database, Layers, Users } from "lucide-react";
import type { DashboardData, NavTab, TechnicalRulesMap } from "../types";
import { PenaltyChips, ScoreBar, shortRole, StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";
import { Pagination } from "../components/Pagination";

interface DashboardPageProps {
  data: DashboardData | null;
  technicalRules?: TechnicalRulesMap;
  onLoadFullKb: () => void;
  onLoadSection6: () => void;
  onLoadExtended: () => void;
  onNavigate: (tab: NavTab) => void;
}

const PAGE_SIZE = 5;

export function DashboardPage({
  data,
  technicalRules,
  onLoadFullKb,
  onLoadSection6,
  onLoadExtended,
  onNavigate,
}: DashboardPageProps) {
  const [page, setPage] = useState(1);

  useEffect(() => {
    setPage(1);
  }, [data?.selectedProject, data?.teams.length]);

  if (!data || data.isEmpty) {
    return (
      <div className="card">
        <h2 className="card-title">Welcome to TeamFit KBSE</h2>
        <p className="card-subtitle" style={{ marginTop: 6, marginBottom: 14 }}>
          Neo4j is empty. Seed the 50-student knowledge base or one of the preset scenarios.
        </p>
        <div className="row-wrap">
          <button type="button" className="btn btn-primary" onClick={onLoadFullKb}>
            <BookOpen size={14} />
            Load full KB (50)
          </button>
          <button type="button" className="btn btn-outline-ink" onClick={onLoadSection6}>
            <Database size={14} />
            Section 6 (7)
          </button>
          <button type="button" className="btn btn-outline-ink" onClick={onLoadExtended}>
            <Layers size={14} />
            Extended (14)
          </button>
        </div>
      </div>
    );
  }

  const cc = data.classificationCounts;
  const pagedTeams = data.teams.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const visibleProjects = data.projects.filter(
    (p) => !data.selectedProject || p.projectName === data.selectedProject
  );

  return (
    <div className="stack">
      {/* Compact 5-Card KPI Strip */}
      <div className="grid-stats">
        <div className="card" style={{ padding: "10px 14px" }}>
          <div className="stat-label">Students</div>
          <div className="stat-value">{data.totalStudents}</div>
          <div className="card-subtitle">
            <span className="mono">{data.unassignedStudents}</span> unassigned
          </div>
        </div>
        <div className="card" style={{ padding: "10px 14px" }}>
          <div className="stat-label">Teams</div>
          <div className="stat-value">{data.totalTeams}</div>
          <div className="card-subtitle">
            <span className="mono">{cc.BalancedTeam ?? 0}</span> balanced
          </div>
        </div>
        <div className="card" style={{ padding: "10px 14px" }}>
          <div className="stat-label">Avg Score</div>
          <div className="stat-value">{data.averageScore}/100</div>
          <div className="card-subtitle">Query #12</div>
        </div>
        <div className="card" style={{ padding: "10px 14px" }}>
          <div className="stat-label">Clashing Teams</div>
          <div className="stat-value" style={{ color: "var(--crimson)" }}>
            {cc.TeamWithInterestClash ?? 0}
          </div>
          <div className="card-subtitle">
            <span className="mono">{cc.TeamWithMissingRole ?? 0}</span> missing roles
          </div>
        </div>
        <div className="card" style={{ padding: "10px 14px" }}>
          <div className="stat-label">Rank 3 Risk</div>
          <div className="stat-value" style={{ color: "var(--crimson)" }}>
            {cc.HighlyIncompatibleAssignment ?? 0}
          </div>
          <div className="card-subtitle">SWRL Rule 3</div>
        </div>
      </div>

      {/* Main Compact 2-Column Overview */}
      <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1.8fr) minmax(260px, 1fr)", gap: 12 }}>
        {/* Left: Paginated Team Score Table */}
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Team Compatibility Overview</h2>
              <p className="card-subtitle">Scannable score &amp; penalty breakdown</p>
            </div>
            <div className="row-wrap">
              <ExplainExpander
                label="Formula"
                items={[
                  "Starts at 100, clamped at 0: -20 per clashing role, -25 per missing required role, -15 per underfilled role, -15 per Rank >= 3 assignment.",
                ]}
                technicalRule={technicalRules?.compatibility_score}
              />
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                onClick={() => onNavigate("teams")}
              >
                <Users size={13} />
                All Teams
              </button>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Team</th>
                  <th>Project</th>
                  <th>Score</th>
                  <th>Penalties</th>
                </tr>
              </thead>
              <tbody>
                {pagedTeams.map((t) => (
                  <tr key={t.teamName} className="clickable-row" onClick={() => onNavigate("teams")}>
                    <td>
                      <strong>{t.teamName}</strong>
                    </td>
                    <td style={{ color: "var(--ink-muted)", fontSize: 12 }}>{t.projectName}</td>
                    <td>
                      <ScoreBar score={t.compatibilityScore} />
                    </td>
                    <td>
                      <PenaltyChips team={t} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            totalItems={data.teams.length}
            onPageChange={setPage}
          />
        </div>

        {/* Right: Projects & Classifications Compact Stack */}
        <div className="stack">
          <div className="card">
            <div className="card-header" style={{ marginBottom: 8 }}>
              <h2 className="card-title">Classifications</h2>
            </div>
            <div className="stack" style={{ gap: 6 }}>
              {[
                ["BalancedTeam", cc.BalancedTeam ?? 0],
                ["DiverseTeam", cc.DiverseTeam ?? 0],
                ["TeamWithInterestClash", cc.TeamWithInterestClash ?? 0],
                ["TeamWithMissingRole", cc.TeamWithMissingRole ?? 0],
                ["HighlyIncompatibleAssignment", cc.HighlyIncompatibleAssignment ?? 0],
              ].map(([label, count]) => (
                <div
                  key={String(label)}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    padding: "4px 0",
                    borderBottom: "1px solid var(--border)",
                  }}
                >
                  <StatusBadge status={String(label)} compact />
                  <span className="mono" style={{ fontWeight: 700 }}>
                    {count}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <div className="card-header" style={{ marginBottom: 8 }}>
              <h2 className="card-title">Projects ({visibleProjects.length})</h2>
            </div>
            <div className="stack" style={{ gap: 8 }}>
              {visibleProjects.map((proj) => (
                <div
                  key={proj.projectName}
                  style={{
                    padding: "8px 10px",
                    borderRadius: 6,
                    border: "1px solid var(--border)",
                    backgroundColor: "var(--bg-canvas)",
                  }}
                >
                  <div className="row-wrap" style={{ justifyContent: "space-between", marginBottom: 4 }}>
                    <strong style={{ fontSize: 12.5 }}>{proj.projectName}</strong>
                    <span className="mono" style={{ fontSize: 11, color: "var(--ink-muted)" }}>
                      {proj.teamCount ?? 0}t · {proj.teamSize}r
                    </span>
                  </div>
                  <div className="row-wrap" style={{ gap: 4 }}>
                    {proj.requirements.map((r) => (
                      <span key={r.role} className="metric-chip">
                        {shortRole(r.role)} <span className="mono">×{r.requiredCapacity}</span>
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
