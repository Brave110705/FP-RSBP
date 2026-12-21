import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  ShieldAlert,
  Users,
} from "lucide-react";

export function StatusBadge({ status }: { status: string }) {
  if (status === "DiverseTeam" || status === "BalancedTeam") {
    return (
      <span className="badge badge-ok">
        <CheckCircle2 size={14} aria-hidden="true" />
        {status}
      </span>
    );
  }
  if (status === "TeamWithInterestClash") {
    return (
      <span className="badge badge-clash">
        <AlertTriangle size={14} aria-hidden="true" />
        {status}
      </span>
    );
  }
  if (status === "TeamWithMissingRole") {
    return (
      <span className="badge badge-missing">
        <CircleDashed size={14} aria-hidden="true" />
        {status}
      </span>
    );
  }
  if (status === "TeamWithUnderfilledRole") {
    return (
      <span className="badge badge-understaffed">
        <Users size={14} aria-hidden="true" />
        TeamWithUnderfilledRole
      </span>
    );
  }
  if (status === "HighlyIncompatibleAssignment") {
    return (
      <span className="badge badge-incompatible">
        <ShieldAlert size={14} aria-hidden="true" />
        HighlyIncompatibleAssignment
      </span>
    );
  }
  return <span className="badge badge-neutral">{status}</span>;
}

export function proficiencyLabel(level: number): string {
  switch (level) {
    case 1:
      return "1 - Beginner";
    case 2:
      return "2 - Basic";
    case 3:
      return "3 - Intermediate";
    case 4:
      return "4 - Proficient";
    case 5:
      return "5 - Advanced";
    default:
      return `${level}`;
  }
}
