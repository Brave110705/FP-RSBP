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
  projectName: string;
  requirements: ProjectRequirement[];
  teamSize: number;
  teamCount?: number;
}

export interface ProjectCreatePayload {
  projectName: string;
  requirements: { role: string; requiredCapacity: number }[];
}

export interface ProjectDeleteResponse {
  deleted: string;
  deletedTeams: string[];
}

export interface RoleDistItem {
  role: string;
  label: string;
  count: number;
  capacity: number;
  students: string[];
  isMissing: boolean;
  isUnderfilled: boolean;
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

export interface SkillTieBreaker {
  team: string;
  project: string;
  clashingRole: string;
  studentID: string;
  student: string;
  clashRoleSkillAvg: number;
  clashRoleSkills: string[];
  candidateMissingRole: string;
  prefRankForMissingRole: number | null;
  missingRoleSkillAvg: number;
  missingRoleSkills: string[];
  experiences: string[];
  tieBreakerRecommendation: string;
}

export interface TeamAssessment {
  teamName: string;
  projectName: string;
  memberCount: number;
  compatibilityScore: number;
  reasoningTrace: string;
  roleDistribution: RoleDistItem[];
  needsRole: string[];
  underfilledRoles: string[];
  classifications: string[];
  isUnderfilled: boolean;
  hasIncompatibleAssignment: boolean;
  members: TeamMemberInfo[];
  explanations: string[];
  tieBreakers?: SkillTieBreaker[];
}

export interface HealthStatus {
  status: string;
  neo4j: "connected" | "offline";
  dataSource: "Live Neo4j" | "Fallback Snapshot";
  uri?: string;
  message?: string;
}

export interface TechnicalRule {
  title: string;
  swrl: string;
  cypher: string;
}

export type TechnicalRulesMap = Record<string, TechnicalRule>;

export interface DashboardData {
  isEmpty: boolean;
  dataSource?: "Live Neo4j" | "Fallback Snapshot";
  totalStudents: number;
  unassignedStudents: number;
  totalTeams: number;
  selectedProject: string | null;
  projects: ProjectInfo[];
  projectName: string | null;
  teamSize: number;
  requirements: ProjectRequirement[];
  averageScore: number;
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
  label?: string;
  proficiencyLevel: number;
  supportsRole?: string | null;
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
  projectName?: string | null;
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
  projectName?: string | null;
  role?: string;
  requiredCapacity?: number;
}

export interface WhatIfTeamDiff {
  teamName: string;
  projectName: string;
  beforeScore: number;
  afterScore: number;
  beforeClassifications: string[];
  afterClassifications: string[];
  addedClassifications: string[];
  removedClassifications: string[];
  beforeNeedsRole: string[];
  afterNeedsRole: string[];
  beforeExplanations: string[];
  afterExplanations: string[];
  beforeReasoningTrace: string;
  afterReasoningTrace: string;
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
  projectName: string;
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
  projectName: string;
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
  projectName: string;
  moveOutStudentID: string;
  moveOutStudentName: string;
  moveOutPrimaryRole: string;
  partnerTeam: string;
  moveInStudentID: string;
  moveInStudentName: string;
  fillsRole: string;
  t2MissingRoleCount: number;
  t2ClashRoleCount: number;
  swapSafety: string;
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
  isFullKbLoaded: boolean;
  isSection6Loaded: boolean;
  rows: ParityRow[];
  matchCount: number;
  totalCount: number;
}
