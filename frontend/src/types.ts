export type NavTab =
  | "dashboard"
  | "students"
  | "teams"
  | "auto-generate"
  | "what-if"
  | "suggestions"
  | "graph"
  | "parity";

export interface RoleDef {
  name: string;
  label: string;
}

export interface ProjectRequirement {
  role: string;
  label: string;
  requiredCapacity: number;
}

export interface ProjectInfo {
  projectName: string | null;
  requirements: ProjectRequirement[];
  teamSize: number;
}

export interface RoleDistItem {
  role: string;
  label: string;
  count: number;
  capacity: number;
  students: string[];
  isMissing: boolean;
  isUnderstaffed: boolean;
  isClash: boolean;
  isMet: boolean;
}

export interface TeamMemberInfo {
  studentID: string;
  studentName: string;
  primaryRole: string | null;
  assignedRole: string | null;
  assignedRank: number | null;
  highlyIncompatible: boolean;
}

export interface TeamAssessment {
  teamName: string;
  projectName: string;
  memberCount: number;
  roleDistribution: RoleDistItem[];
  needsRole: string[];
  understaffedRoles: string[];
  classifications: string[];
  isUnderstaffed: boolean;
  hasIncompatibleAssignment: boolean;
  members: TeamMemberInfo[];
  explanations: string[];
}

export interface DashboardData {
  isEmpty: boolean;
  totalStudents: number;
  unassignedStudents: number;
  totalTeams: number;
  projectName: string | null;
  teamSize: number;
  requirements: ProjectRequirement[];
  classificationCounts: Record<string, number>;
  teams: TeamAssessment[];
}

export interface StudentRank {
  rank: number;
  role: string;
  label: string;
}

export interface StudentSkill {
  name: string;
  proficiencyLevel: string;
}

export interface ClashAlternative {
  rank: number;
  role: string;
  label: string;
  teamCurrentCount: number;
  requiredCapacity: number | null;
  resolvesDeficit: boolean;
  avoidsNewClash: boolean;
}

export interface StudentRec {
  studentID: string;
  studentName: string;
  teamName: string | null;
  isUnassigned: boolean;
  primaryRole: string | null;
  alternativeRoles: string[];
  assignedRole: string | null;
  assignedRank: number | null;
  highlyIncompatible: boolean;
  inClash: boolean;
  ranks: StudentRank[];
  skills: StudentSkill[];
  experiences: string[];
  clashAlternatives: ClashAlternative[];
  explanation: string;
}

export interface WhatIfChange {
  type: "move_student" | "change_ranks" | "add_role" | "remove_role" | "change_capacity";
  studentID?: string;
  targetTeamName?: string | null;
  assignedRole?: string | null;
  ranks?: { rank: number; role: string }[];
  role?: string;
  requiredCapacity?: number;
}

export interface WhatIfTeamDiff {
  teamName: string;
  beforeClassifications: string[];
  afterClassifications: string[];
  addedClassifications: string[];
  removedClassifications: string[];
  beforeNeedsRole: string[];
  afterNeedsRole: string[];
  beforeExplanations: string[];
  afterExplanations: string[];
  afterRoleDistribution: RoleDistItem[];
}

export interface WhatIfResult {
  beforeTeams: TeamAssessment[];
  afterTeams: TeamAssessment[];
  diff: WhatIfTeamDiff[];
  rolledBack: boolean;
  verifiedUnchanged: boolean;
}

export interface AutoGenMember {
  studentID: string;
  studentName: string;
  assignedRole: string;
  preferenceRank: number | null;
  explanation?: string;
}

export interface AutoGenTeam {
  teamName: string;
  members: AutoGenMember[];
}

export interface AutoGenMetrics {
  clashes: number;
  missingRoles: number;
  diverseTeams: number;
  balancedTeams: number;
  averageRank: number;
}

export interface AutoGenPreview {
  teamSize: number;
  unassignedCount: number;
  numTeamsGenerated: number;
  optimizedTeams: AutoGenTeam[];
  optimizedAssessments: TeamAssessment[];
  optimizedMetrics: AutoGenMetrics;
  randomBaseline: {
    teams: AutoGenTeam[];
    assessments: TeamAssessment[];
    metrics: AutoGenMetrics;
  } | null;
  leftoverStudents: { studentID: string; studentName: string }[];
  message?: string;
}

export interface MixedStateMatch {
  targetTeam: string;
  neededRole: string;
  neededRoleLabel: string;
  currentCount: number;
  requiredCapacity: number;
  needStatus: string;
  studentID: string;
  studentName: string;
  preferenceRank: number;
  matchType: string;
  explanation: string;
  whatIfChanges: WhatIfChange[];
}

export interface CrossTeamSwap {
  clashingTeam: string;
  moveOutStudentID: string;
  moveOutStudentName: string;
  moveOutPrimaryRole: string;
  partnerTeam: string;
  moveInStudentID: string;
  moveInStudentName: string;
  fillsRole: string;
  needStatus: string;
  explanation: string;
  whatIfChanges: WhatIfChange[];
}

export interface SuggestionsData {
  mixedStateMatches: MixedStateMatch[];
  crossTeamSwaps: CrossTeamSwap[];
}

export interface GraphNode {
  id: string;
  labels: string[];
  type: string;
  displayLabel: string;
  properties: Record<string, unknown>;
}

export interface GraphEdge {
  id: string;
  source: string;
  target: string;
  type: string;
  properties: Record<string, unknown>;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface ParityRow {
  entity: string;
  category: string;
  owlExpected: string;
  neo4jActual: string;
  match: boolean;
}

export interface ParityResult {
  note: string;
  knownDifferences: string[];
  isSection6Loaded: boolean;
  rows: ParityRow[];
  matchCount: number;
  totalCount: number;
}
