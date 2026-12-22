import type {
  AutoGenPreview,
  DashboardData,
  GraphData,
  HealthStatus,
  ParityResult,
  ProjectCreatePayload,
  ProjectDeleteResponse,
  ProjectInfo,
  RoleDef,
  StudentRec,
  SuggestionsData,
  TeamAssessment,
  TechnicalRulesMap,
  WhatIfChange,
  WhatIfResult,
} from "./types";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const rawText = await res.text();
    let errBody: unknown = rawText;
    try {
      errBody = JSON.parse(rawText);
    } catch {
      // Keep rawText when response body is not JSON
    }
    const err = new Error(
      typeof errBody === "object" && errBody !== null && "detail" in errBody
        ? typeof (errBody as { detail: unknown }).detail === "string"
          ? (errBody as { detail: string }).detail
          : JSON.stringify((errBody as { detail: unknown }).detail)
        : rawText.trim() || `HTTP ${res.status}`
    ) as Error & { detail?: unknown };
    if (typeof errBody === "object" && errBody !== null && "detail" in errBody) {
      err.detail = (errBody as { detail: unknown }).detail;
    }
    throw err;
  }
  return res.json() as Promise<T>;
}

function withProject(base: string, projectName?: string | null): string {
  if (!projectName) return base;
  const sep = base.includes("?") ? "&" : "?";
  return `${base}${sep}projectName=${encodeURIComponent(projectName)}`;
}

export const api = {
  getHealth: () => request<HealthStatus>("/api/health"),
  reconnectNeo4j: () =>
    request<HealthStatus>("/api/health/reconnect", { method: "POST" }),
  getTechnicalRules: () => request<TechnicalRulesMap>("/api/technical-rules"),
  getDashboard: (projectName?: string | null) =>
    request<DashboardData>(withProject("/api/dashboard", projectName)),
  loadFullKb: () => request<DashboardData>("/api/datasets/full", { method: "POST" }),
  loadSection6: () => request<DashboardData>("/api/datasets/section6", { method: "POST" }),
  loadExtended: () => request<DashboardData>("/api/datasets/extended", { method: "POST" }),
  clearDb: () => request<DashboardData>("/api/datasets/clear", { method: "POST" }),
  getRoles: () => request<RoleDef[]>("/api/roles"),
  getProjects: () => request<ProjectInfo[]>("/api/projects"),
  createProject: (payload: ProjectCreatePayload) =>
    request<ProjectInfo>("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteProject: (projectName: string, force = false) =>
    request<ProjectDeleteResponse>(
      `/api/projects/${encodeURIComponent(projectName)}${force ? "?force=true" : ""}`,
      { method: "DELETE" }
    ),
  updateProjectRequirements: (payload: {
    projectName: string;
    requirements: { role: string; requiredCapacity: number }[];
  }) =>
    request<ProjectInfo>("/api/project/requirements", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getTeams: (projectName?: string | null) =>
    request<TeamAssessment[]>(withProject("/api/teams/assessment", projectName)),
  createTeam: (teamName: string, projectName?: string | null) =>
    request<TeamAssessment>("/api/teams", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ teamName, projectName: projectName || null }),
    }),
  deleteTeam: (teamName: string) =>
    request<{ deleted: string }>(`/api/teams/${encodeURIComponent(teamName)}`, {
      method: "DELETE",
    }),
  assignStudent: (studentID: string, teamName: string | null, assignedRole?: string | null) =>
    request("/api/teams/assign", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ studentID, teamName, assignedRole: assignedRole || null }),
    }),
  getStudents: (projectName?: string | null) =>
    request<StudentRec[]>(withProject("/api/students", projectName)),
  createStudent: (payload: {
    studentID: string;
    studentName: string;
    ranks: { rank: number; role: string }[];
    skills: { name: string; proficiencyLevel: number | string; supportsRole?: string | null }[];
    experiences: string[];
    teamName?: string | null;
    assignedRole?: string | null;
  }) =>
    request<StudentRec>("/api/students", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  updateStudent: (
    studentID: string,
    payload: {
      studentName: string;
      ranks: { rank: number; role: string }[];
      skills: { name: string; proficiencyLevel: number | string; supportsRole?: string | null }[];
      experiences: string[];
      teamName?: string | null;
      assignedRole?: string | null;
    }
  ) =>
    request<StudentRec>(`/api/students/${encodeURIComponent(studentID)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteStudent: (studentID: string) =>
    request<{ deleted: string }>(`/api/students/${encodeURIComponent(studentID)}`, {
      method: "DELETE",
    }),
  uploadCsv: async (
    kind: "students" | "teams" | "requirements",
    file: File,
    projectName?: string | null
  ) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ imported: number; kind: string }>(
      withProject(`/api/csv/upload/${kind}`, projectName),
      { method: "POST", body: fd }
    );
  },
  simulateWhatIf: (changes: WhatIfChange[], projectName?: string | null) =>
    request<WhatIfResult>("/api/whatif/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ projectName: projectName || null, changes }),
    }),
  previewAutoGenerate: (projectName?: string | null) =>
    request<AutoGenPreview>(withProject("/api/auto-generate/preview", projectName), {
      method: "POST",
    }),
  applyAutoGenerate: (
    projectName: string,
    teams: { teamName: string; members: { studentID: string; assignedRole: string }[] }[]
  ) =>
    request<DashboardData>("/api/auto-generate/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ projectName, teams }),
    }),
  getSuggestions: (projectName?: string | null) =>
    request<SuggestionsData>(withProject("/api/suggestions", projectName)),
  getGraph: (filters?: { projectName?: string; teamName?: string; studentID?: string }) => {
    const params = new URLSearchParams();
    if (filters?.projectName) params.set("projectName", filters.projectName);
    if (filters?.teamName) params.set("teamName", filters.teamName);
    if (filters?.studentID) params.set("studentID", filters.studentID);
    const qs = params.toString();
    return request<GraphData>(`/api/graph${qs ? `?${qs}` : ""}`);
  },
  getParity: () => request<ParityResult>("/api/parity"),
};
