import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  ShieldAlert,
  Users,
} from "lucide-react";
import type { TeamAssessment } from "../types";

export function shortRole(role?: string | null): string {
  if (!role) return "—";
  const map: Record<string, string> = {
    FrontendField: "Frontend",
    BackendField: "Backend",
    UIUXField: "UI/UX",
    DatabaseField: "Database",
    ProjectManagementField: "PM",
    QualityAssuranceField: "QA",
  };
  return map[role] || role;
}

export function shortTieBreaker(rec: string, missingRole: string): { label: string; isPivot: boolean } {
  const target = shortRole(missingRole);
  if (rec.startsWith("Recommended") || rec.startsWith("Viable")) {
    return { label: `Pivot → ${target}`, isPivot: true };
  }
  if (rec.startsWith("Skill-Capable")) {
    return { label: `Fallback → ${target}`, isPivot: true };
  }
  return { label: "Keep Role", isPivot: false };
}

export function StatusBadge({
  status,
  compact = false,
}: {
  status: string;
  compact?: boolean;
}) {
  if (status === "DiverseTeam" || status === "BalancedTeam") {
    const label = compact ? (status === "BalancedTeam" ? "Balanced" : "Diverse") : status;
    return (
      <span className="badge badge-ok" title={status}>
        <CheckCircle2 size={12} aria-hidden="true" />
        {label}
      </span>
    );
  }
  if (status === "TeamWithInterestClash") {
    return (
      <span className="badge badge-clash" title={status}>
        <AlertTriangle size={12} aria-hidden="true" />
        {compact ? "Clash" : status}
      </span>
    );
  }
  if (status === "TeamWithMissingRole") {
    return (
      <span className="badge badge-missing" title={status}>
        <CircleDashed size={12} aria-hidden="true" />
        {compact ? "Missing" : status}
      </span>
    );
  }
  if (status === "TeamWithUnderfilledRole") {
    return (
      <span className="badge badge-understaffed" title={status}>
        <Users size={12} aria-hidden="true" />
        {compact ? "Underfilled" : status}
      </span>
    );
  }
  if (status === "HighlyIncompatibleAssignment") {
    return (
      <span className="badge badge-incompatible" title="HighlyIncompatibleAssignment (Rank >= 3)">
        <ShieldAlert size={12} aria-hidden="true" />
        {compact ? "Rank 3 Risk" : "Incompatible"}
      </span>
    );
  }
  return (
    <span className="badge badge-neutral" title={status}>
      {status}
    </span>
  );
}

export function ScoreBar({ score }: { score: number }) {
  const color =
    score >= 85 ? "var(--emerald)" : score >= 40 ? "var(--amber)" : "var(--crimson)";
  const textColor =
    score >= 85
      ? "var(--emerald-text)"
      : score >= 40
      ? "var(--amber-text)"
      : "var(--crimson-text)";
  return (
    <span className="score-cell">
      <span className="score-track">
        <span
          className="score-fill"
          style={{
            display: "block",
            width: `${Math.max(0, Math.min(100, score))}%`,
            backgroundColor: color,
          }}
        />
      </span>
      <span className="mono" style={{ fontWeight: 700, color: textColor }}>
        {score}/100
      </span>
    </span>
  );
}

export function PenaltyChips({ team }: { team: TeamAssessment }) {
  const clashes = team.roleDistribution.filter((r) => r.isClash);
  const missing = team.roleDistribution.filter((r) => r.isMissing);
  const under = team.roleDistribution.filter((r) => r.isUnderfilled);
  const incomp = team.members.filter((m) => m.highlyIncompatible);

  if (clashes.length === 0 && missing.length === 0 && under.length === 0 && incomp.length === 0) {
    return <span className="badge badge-ok">0 penalties</span>;
  }

  return (
    <div className="row-wrap" style={{ gap: 4 }}>
      {clashes.map((c) => (
        <span key={`c-${c.role}`} className="badge badge-clash" title={`Interest clash on ${c.role}`}>
          Clash: {shortRole(c.role)} <span className="mono">(-20)</span>
        </span>
      ))}
      {missing.map((m) => (
        <span key={`m-${m.role}`} className="badge badge-missing" title={`Missing required role ${m.role}`}>
          Missing: {shortRole(m.role)} <span className="mono">(-25)</span>
        </span>
      ))}
      {under.map((u) => (
        <span key={`u-${u.role}`} className="badge badge-understaffed">
          Under: {shortRole(u.role)} <span className="mono">(-15)</span>
        </span>
      ))}
      {incomp.map((i) => (
        <span
          key={`i-${i.studentID}`}
          className="badge badge-incompatible"
          title={`HighlyIncompatibleAssignment: ${i.studentName} assigned ${i.assignedRole} (Rank ${i.assignedRank})`}
        >
          Rank {i.assignedRank}: {i.studentName} <span className="mono">(-15)</span>
        </span>
      ))}
    </div>
  );
}

export function proficiencyLabel(level: number): string {
  switch (level) {
    case 1:
      return "1";
    case 2:
      return "2";
    case 3:
      return "3";
    case 4:
      return "4";
    case 5:
      return "5";
    default:
      return `${level}`;
  }
}
