import { useEffect, useMemo, useState } from "react";
import { ArrowLeftRight, CheckCircle2, Play, ShieldAlert } from "lucide-react";
import type {
  SkillTieBreaker,
  SuggestionsData,
  TeamAssessment,
  TechnicalRulesMap,
  WhatIfChange,
} from "../types";
import { shortRole, shortTieBreaker, StatusBadge } from "../components/Badge";
import { ExplainExpander } from "../components/ExplainExpander";
import { Pagination } from "../components/Pagination";

interface SuggestionsPageProps {
  suggestions: SuggestionsData | null;
  teams: TeamAssessment[];
  technicalRules?: TechnicalRulesMap;
  onSimulate: (changes: WhatIfChange[]) => void;
}

type SubTab = "unassigned" | "tiebreakers" | "incompatible" | "swaps";
const PAGE_SIZE = 7;

export function SuggestionsPage({
  suggestions,
  teams,
  technicalRules,
  onSimulate,
}: SuggestionsPageProps) {
  const [subTab, setSubTab] = useState<SubTab>("unassigned");
  const [page, setPage] = useState(1);

  useEffect(() => {
    setPage(1);
  }, [subTab, teams.length]);

  const allTieBreakers = useMemo<SkillTieBreaker[]>(() => {
    const out: SkillTieBreaker[] = [];
    for (const t of teams) {
      if (t.tieBreakers) out.push(...t.tieBreakers);
    }
    return out;
  }, [teams]);

  const allIncompatible = useMemo(() => {
    const out: {
      team: string;
      project: string;
      studentID: string;
      studentName: string;
      assignedRole: string | null;
      assignedRank: number | null;
    }[] = [];
    for (const t of teams) {
      for (const m of t.members) {
        if (m.highlyIncompatible) {
          out.push({
            team: t.teamName,
            project: t.projectName,
            studentID: m.studentID,
            studentName: m.studentName,
            assignedRole: m.assignedRole,
            assignedRank: m.assignedRank,
          });
        }
      }
    }
    return out;
  }, [teams]);

  if (!suggestions) return null;

  const activeRuleKey =
    subTab === "unassigned"
      ? "unassigned_matching"
      : subTab === "tiebreakers"
      ? "skill_tiebreaker"
      : subTab === "incompatible"
      ? "incompatible_assignment"
      : "cross_team_swap";

  const pagedUnassigned = suggestions.mixedStateMatches.slice(
    (page - 1) * PAGE_SIZE,
    page * PAGE_SIZE
  );
  const pagedTieBreakers = allTieBreakers.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  const pagedSwaps = suggestions.crossTeamSwaps.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

  return (
    <div className="stack">
      <div className="row-wrap" style={{ justifyContent: "space-between" }}>
        <div className="subtab-bar">
          <button
            type="button"
            className={`subtab-btn ${subTab === "unassigned" ? "active" : ""}`}
            onClick={() => setSubTab("unassigned")}
          >
            Unassigned Pool ({suggestions.mixedStateMatches.length})
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "tiebreakers" ? "active" : ""}`}
            onClick={() => setSubTab("tiebreakers")}
          >
            Skill Tie-Breakers ({allTieBreakers.length})
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "incompatible" ? "active" : ""}`}
            onClick={() => setSubTab("incompatible")}
          >
            Incompatible ({allIncompatible.length})
          </button>
          <button
            type="button"
            className={`subtab-btn ${subTab === "swaps" ? "active" : ""}`}
            onClick={() => setSubTab("swaps")}
          >
            Swap Audit ({suggestions.crossTeamSwaps.length})
          </button>
        </div>

        <ExplainExpander
          label="Why?"
          items={[]}
          technicalRule={technicalRules?.[activeRuleKey]}
        />
      </div>

      {/* TAB 1: Unassigned Pool Matches */}
      {subTab === "unassigned" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Unassigned Student Matches</h2>
              <p className="card-subtitle">SWRL Rule 4 &amp; Query #6 — Rank 1 / Rank 2 matches for missing roles</p>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Target Team</th>
                  <th>Fills Role</th>
                  <th>Match</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {pagedUnassigned.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ textAlign: "center", padding: 20, color: "var(--ink-muted)" }}>
                      No unassigned matches for current deficits.
                    </td>
                  </tr>
                ) : (
                  pagedUnassigned.map((m, idx) => (
                    <tr key={`${m.targetTeam}-${m.studentID}-${m.neededRole}-${idx}`}>
                      <td>
                        <span className="mono" style={{ color: "var(--ink-muted)", marginRight: 6 }}>
                          {m.studentID}
                        </span>
                        <strong>{m.studentName}</strong>
                      </td>
                      <td>
                        <strong>{m.targetTeam}</strong>{" "}
                        <span style={{ color: "var(--ink-muted)", fontSize: 11.5 }}>({m.projectName})</span>
                      </td>
                      <td>
                        {shortRole(m.neededRole)}{" "}
                        <span className="mono" style={{ color: "var(--ink-muted)" }}>
                          ({m.currentCount}/{m.requiredCapacity})
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${m.preferenceRank === 1 ? "badge-ok" : "badge-missing"}`}>
                          {m.preferenceRank === 1 ? "Primary (R1)" : "Alt (R2)"}
                        </span>
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => onSimulate(m.whatIfChanges)}
                        >
                          <Play size={11} />
                          Simulate
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            totalItems={suggestions.mixedStateMatches.length}
            onPageChange={setPage}
          />
        </div>
      )}

      {/* TAB 2: Skill Tie-Breakers */}
      {subTab === "tiebreakers" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Skill-Based Clash Tie-Breakers</h2>
              <p className="card-subtitle">Query #11 — Compares 1–5 skill averages in clashing vs. missing roles</p>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Team</th>
                  <th>Clash</th>
                  <th>Student</th>
                  <th>Clash Avg</th>
                  <th>Missing Avg</th>
                  <th>Verdict</th>
                </tr>
              </thead>
              <tbody>
                {pagedTieBreakers.length === 0 ? (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center", padding: 20, color: "var(--ink-muted)" }}>
                      No active clashes requiring skill tie-breaking.
                    </td>
                  </tr>
                ) : (
                  pagedTieBreakers.map((tb, idx) => {
                    const short = shortTieBreaker(
                      tb.tieBreakerRecommendation,
                      tb.candidateMissingRole
                    );
                    return (
                      <tr key={`${tb.team}-${tb.studentID}-${tb.candidateMissingRole}-${idx}`}>
                        <td><strong>{tb.team}</strong></td>
                        <td>{shortRole(tb.clashingRole)}</td>
                        <td>
                          <span className="mono" style={{ color: "var(--ink-muted)", marginRight: 5 }}>
                            {tb.studentID}
                          </span>
                          {tb.student}
                        </td>
                        <td className="mono">{tb.clashRoleSkillAvg}</td>
                        <td className="mono">
                          <strong>{tb.missingRoleSkillAvg}</strong>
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
                  })
                )}
              </tbody>
            </table>
          </div>

          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            totalItems={allTieBreakers.length}
            onPageChange={setPage}
          />
        </div>
      )}

      {/* TAB 3: Incompatible Assignments (Rank >= 3) */}
      {subTab === "incompatible" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Incompatible Role Assignments (Rank &ge; 3)</h2>
              <p className="card-subtitle">SWRL Rule 3 &amp; Query #10 — -15 penalty per student</p>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Student</th>
                  <th>Team</th>
                  <th>Assigned Role</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {allIncompatible.length === 0 ? (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center", padding: 20, color: "var(--ink-muted)" }}>
                      Zero incompatible role assignments detected.
                    </td>
                  </tr>
                ) : (
                  allIncompatible.map((inc) => (
                    <tr key={`${inc.team}-${inc.studentID}`}>
                      <td className="mono" style={{ color: "var(--ink-muted)" }}>{inc.studentID}</td>
                      <td><strong>{inc.studentName}</strong></td>
                      <td>{inc.team}</td>
                      <td>
                        {shortRole(inc.assignedRole)}{" "}
                        <span className="mono" style={{ color: "var(--crimson-text)" }}>
                          (Rank {inc.assignedRank})
                        </span>
                      </td>
                      <td>
                        <StatusBadge status="HighlyIncompatibleAssignment" compact />
                      </td>
                      <td style={{ textAlign: "right" }}>
                        <button
                          type="button"
                          className="btn btn-outline-ink btn-sm"
                          onClick={() =>
                            onSimulate([
                              { type: "move_student", studentID: inc.studentID, targetTeamName: null },
                            ])
                          }
                        >
                          <Play size={11} />
                          Sim Unassign
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 4: Cross-Team Swap Audit */}
      {subTab === "swaps" && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Cross-Team Swap Safety Audit</h2>
              <p className="card-subtitle">Query #7 — Safe mutually beneficial swaps listed first</p>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Safety</th>
                  <th>Swap Pair</th>
                  <th>Roles</th>
                  <th>Project</th>
                  <th style={{ textAlign: "right" }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {pagedSwaps.length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ textAlign: "center", padding: 20, color: "var(--ink-muted)" }}>
                      No cross-team swaps available.
                    </td>
                  </tr>
                ) : (
                  pagedSwaps.map((sw, idx) => {
                    const isSafe = sw.swapSafety.startsWith("Safe");
                    return (
                      <tr key={`${sw.clashingTeam}-${sw.moveOutStudentID}-${sw.moveInStudentID}-${idx}`}>
                        <td>
                          <span
                            className={`badge ${isSafe ? "badge-ok" : "badge-clash"}`}
                            title={sw.swapSafety}
                          >
                            {isSafe ? <CheckCircle2 size={12} /> : <ShieldAlert size={12} />}
                            {isSafe ? "Safe Swap" : "Unsafe"}
                          </span>
                        </td>
                        <td>
                          <strong>{sw.moveOutStudentName}</strong> ({sw.clashingTeam}){" "}
                          <ArrowLeftRight size={12} style={{ verticalAlign: "middle", margin: "0 4px" }} />
                          <strong>{sw.moveInStudentName}</strong> ({sw.partnerTeam})
                        </td>
                        <td style={{ color: "var(--ink-muted)" }}>
                          {shortRole(sw.moveOutPrimaryRole)} ⇄ {shortRole(sw.fillsRole)}
                        </td>
                        <td style={{ fontSize: 12, color: "var(--ink-muted)" }}>{sw.projectName}</td>
                        <td style={{ textAlign: "right" }}>
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() => onSimulate(sw.whatIfChanges)}
                          >
                            <Play size={11} />
                            Simulate
                          </button>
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
            totalItems={suggestions.crossTeamSwaps.length}
            onPageChange={setPage}
          />
        </div>
      )}
    </div>
  );
}
