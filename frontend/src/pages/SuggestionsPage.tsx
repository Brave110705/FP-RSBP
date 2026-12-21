import { ArrowLeftRight, Play, UserCheck } from "lucide-react";
import type { SuggestionsData, WhatIfChange } from "../types";
import { ExplainExpander } from "../components/ExplainExpander";

interface SuggestionsPageProps {
  suggestions: SuggestionsData | null;
  onSimulate: (changes: WhatIfChange[]) => void;
}

export function SuggestionsPage({ suggestions, onSimulate }: SuggestionsPageProps) {
  if (!suggestions) return null;

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Mixed-State Team Completion ({suggestions.mixedStateMatches.length})
            </h2>
            <p className="card-subtitle">
              Unassigned students matching a team&apos;s missing or understaffed roles (Rank 1 =
              Primary Match, Rank 2 = Alternative Match).
            </p>
          </div>
        </div>

        {suggestions.mixedStateMatches.length === 0 ? (
          <p className="card-subtitle">
            No unassigned candidate matches found for current team deficits.
          </p>
        ) : (
          <div className="stack">
            {suggestions.mixedStateMatches.map((m, idx) => (
              <div
                key={`${m.targetTeam}-${m.studentID}-${m.neededRole}-${idx}`}
                style={{
                  padding: 14,
                  borderRadius: 8,
                  border: "1px solid var(--ink-border)",
                  backgroundColor: "rgba(1, 51, 40, 0.04)",
                }}
              >
                <div className="row-wrap" style={{ justifyContent: "space-between" }}>
                  <div className="row-wrap">
                    <span className="badge badge-ok">
                      <UserCheck size={14} />
                      {m.matchType} (Rank #{m.preferenceRank})
                    </span>
                    <strong>
                      {m.studentName} (<span className="mono">{m.studentID}</span>) →{" "}
                      {m.targetTeam}
                    </strong>
                    <span className="mono badge badge-neutral">
                      Fills {m.neededRole} ({m.needStatus}: {m.currentCount}/{m.requiredCapacity})
                    </span>
                  </div>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onSimulate(m.whatIfChanges)}
                  >
                    <Play size={13} />
                    Simulate this
                  </button>
                </div>
                <ExplainExpander label="Explain match" items={[m.explanation]} />
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">
              Cross-Team Swap Suggestions ({suggestions.crossTeamSwaps.length})
            </h2>
            <p className="card-subtitle">
              Detects clashing members in a team missing a required role who can swap with a
              partner team member holding that role.
            </p>
          </div>
        </div>

        {suggestions.crossTeamSwaps.length === 0 ? (
          <p className="card-subtitle">No cross-team swaps needed or available.</p>
        ) : (
          <div className="stack">
            {suggestions.crossTeamSwaps.map((sw, idx) => (
              <div
                key={`${sw.clashingTeam}-${sw.moveOutStudentID}-${sw.moveInStudentID}-${idx}`}
                style={{
                  padding: 14,
                  borderRadius: 8,
                  border: "1px solid var(--ink-border)",
                  backgroundColor: "rgba(1, 51, 40, 0.04)",
                }}
              >
                <div className="row-wrap" style={{ justifyContent: "space-between" }}>
                  <div className="row-wrap">
                    <span className="badge badge-clash">
                      <ArrowLeftRight size={14} />
                      Cross-Team Swap
                    </span>
                    <span>
                      <strong>{sw.moveOutStudentName}</strong> ({sw.clashingTeam},{" "}
                      <span className="mono">{sw.moveOutPrimaryRole}</span>) ⇄{" "}
                      <strong>{sw.moveInStudentName}</strong> ({sw.partnerTeam},{" "}
                      <span className="mono">{sw.fillsRole}</span>)
                    </span>
                  </div>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onSimulate(sw.whatIfChanges)}
                  >
                    <Play size={13} />
                    Simulate this
                  </button>
                </div>
                <ExplainExpander label="Explain swap" items={[sw.explanation]} />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
