import type {
  AutoGenPreview,
  DashboardData,
  GraphData,
  ParityResult,
  ProjectInfo,
  RoleDef,
  StudentRec,
  SuggestionsData,
  TeamAssessment,
  WhatIfChange,
  WhatIfResult,
} from "./types";

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    let errBody: unknown = null;
    try {
      errBody = await res.json();
    } catch {
      errBody = await res.text();
    }
    const err = new Error(
      typeof errBody === "object" && errBody !== null && "detail" in errBody
        ? typeof (errBody as { detail: unknown }).detail === "string"
          ? (errBody as { detail: string }).detail
          : JSON.stringify((errBody as { detail: unknown }).detail)
        : `HTTP ${res.status}`
    ) as Error & { detail?: unknown };
    if (typeof errBody === "object" && errBody !== null && "detail" in errBody) {
      err.detail = (errBody as { detail: unknown }).detail;
    }
    throw err;
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDashboard: () => request<DashboardData>("/api/dashboard"),
  loadSection6: () => request<DashboardData>("/api/datasets/section6", { method: "POST" }),
  loadExtended: () => request<DashboardData>("/api/datasets/extended", { method: "POST" }),
  clearDb: () => request<DashboardData>("/api/datasets/clear", { method: "POST" }),
  getRoles: () => request<RoleDef[]>("/api/roles"),
  getProject: () => request<ProjectInfo>("/api/project"),
  updateProjectRequirements: (payload: {
    projectName?: string;
    requirements: { role: string; requiredCapacity: number }[];
  }) =>
    request<ProjectInfo>("/api/project/requirements", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getTeams: () => request<TeamAssessment[]>("/api/teams/assessment"),
  createTeam: (teamName: string) =>
    request<TeamAssessment>("/api/teams", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ teamName }),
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
  getStudents: () => request<StudentRec[]>("/api/students"),
  createStudent: (payload: {
    studentID: string;
    studentName: string;
    ranks: { rank: number; role: string }[];
    skills: { name: string; proficiencyLevel: string }[];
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
      skills: { name: string; proficiencyLevel: string }[];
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
  uploadCsv: async (kind: "students" | "teams" | "requirements", file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ imported: number; kind: string }>(`/api/csv/upload/${kind}`, {
      method: "POST",
      body: fd,
    });
  },
  simulateWhatIf: (changes: WhatIfChange[]) =>
    request<WhatIfResult>("/api/whatif/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ changes }),
    }),
  previewAutoGenerate: () =>
    request<AutoGenPreview>("/api/auto-generate/preview", { method: "POST" }),
  applyAutoGenerate: (teams: { teamName: string; members: { studentID: string; assignedRole: string }[] }[]) =>
    request<DashboardData>("/api/auto-generate/apply", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ teams }),
    }),
  getSuggestions: () => request<SuggestionsData>("/api/suggestions"),
  getGraph: (filters?: { teamName?: string; studentID?: string }) => {
    const params = new URLSearchParams();
    if (filters?.teamName) params.set("teamName", filters.teamName);
    if (filters?.studentID) params.set("studentID", filters.studentID);
    const qs = params.toString();
    return request<GraphData>(`/api/graph${qs ? `?${qs}` : ""}`);
  },
  getParity: () => request<ParityResult>("/api/parity"),
};
