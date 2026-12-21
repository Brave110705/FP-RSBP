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
  if (status === "Understaffed") {
    return (
      <span className="badge badge-understaffed">
        <Users size={14} aria-hidden="true" />
        Understaffed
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
