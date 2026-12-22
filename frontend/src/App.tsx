import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Database,
  FlaskConical,
  GitBranch,
  LayoutDashboard,
  Layers,
  Lightbulb,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Scale,
  Sparkles,
  Sun,
  Users,
  UserCheck,
} from "lucide-react";
import { api } from "./api";
import type {
  DashboardData,
  HealthStatus,
  NavTab,
  ProjectInfo,
  RoleDef,
  StudentRec,
  SuggestionsData,
  TeamAssessment,
  TechnicalRulesMap,
  WhatIfChange,
} from "./types";
import { ConfirmModal } from "./components/ConfirmModal";
import { DashboardPage } from "./pages/DashboardPage";
import { StudentsPage } from "./pages/StudentsPage";
import { TeamsPage } from "./pages/TeamsPage";
import { AutoGeneratePage } from "./pages/AutoGeneratePage";
import { WhatIfPage } from "./pages/WhatIfPage";
import { SuggestionsPage } from "./pages/SuggestionsPage";
import { GraphPage } from "./pages/GraphPage";
import { ParityPage } from "./pages/ParityPage";

const NAV_ITEMS: { id: NavTab; label: string; icon: typeof LayoutDashboard }[] = [
  { id: "dashboard", label: "Overview", icon: LayoutDashboard },
  { id: "teams", label: "Teams", icon: Users },
  { id: "students", label: "Students", icon: UserCheck },
  { id: "suggestions", label: "Insights", icon: Lightbulb },
  { id: "graph", label: "Graph Explorer", icon: GitBranch },
  { id: "what-if", label: "What-If Studio", icon: FlaskConical },
  { id: "auto-generate", label: "Auto-Generate", icon: Sparkles },
  { id: "parity", label: "OWL Parity", icon: Scale },
];

export function App() {
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    try {
      const saved = localStorage.getItem("teamfit-theme");
      return saved === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });

  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem("teamfit-sidebar-collapsed") === "true";
    } catch {
      return false;
    }
  });

  const [tab, setTab] = useState<NavTab>("dashboard");
  const [selectedProject, setSelectedProject] = useState<string>("");
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [technicalRules, setTechnicalRules] = useState<TechnicalRulesMap>({});
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [students, setStudents] = useState<StudentRec[]>([]);
  const [teams, setTeams] = useState<TeamAssessment[]>([]);
  const [roles, setRoles] = useState<RoleDef[]>([]);
  const [projects, setProjects] = useState<ProjectInfo[]>([]);
  const [suggestions, setSuggestions] = useState<SuggestionsData | null>(null);

  const [loading, setLoading] = useState(true);
  const [reconnecting, setReconnecting] = useState(false);
  const [busyMsg, setBusyMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [whatIfChanges, setWhatIfChanges] = useState<WhatIfChange[]>([]);
  const [autoRunSignal, setAutoRunSignal] = useState(0);

  const [confirmState, setConfirmState] = useState<{
    open: boolean;
    title: string;
    message: string;
    confirmLabel: string;
    action: (() => Promise<void>) | null;
  }>({
    open: false,
    title: "",
    message: "",
    confirmLabel: "Confirm",
    action: null,
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("teamfit-theme", theme);
    } catch {
      // Ignore storage failures
    }
  }, [theme]);

  useEffect(() => {
    try {
      localStorage.setItem("teamfit-sidebar-collapsed", String(sidebarCollapsed));
    } catch {
      // Ignore storage failures
    }
  }, [sidebarCollapsed]);

  const toggleTheme = () => setTheme((prev) => (prev === "light" ? "dark" : "light"));
  const toggleSidebar = () => setSidebarCollapsed((prev) => !prev);

  const refreshAll = useCallback(
    async (projectOverride?: string) => {
      const proj = projectOverride !== undefined ? projectOverride : selectedProject;
      setLoading(true);
      setError(null);
      try {
        const [healthRes, rulesRes, projList] = await Promise.all([
          api.getHealth(),
          api.getTechnicalRules().catch(() => ({} as TechnicalRulesMap)),
          api.getProjects(),
        ]);
        setHealth(healthRes);
        setTechnicalRules(rulesRes);
        setProjects(projList);

        const validProj =
          proj && projList.some((p) => p.projectName === proj) ? proj : "";
        if (proj && !validProj) {
          setSelectedProject("");
        }

        const [dash, st, tm, rl, sg] = await Promise.all([
          api.getDashboard(validProj || null),
          api.getStudents(validProj || null),
          api.getTeams(validProj || null),
          api.getRoles(),
          api.getSuggestions(validProj || null),
        ]);
        setDashboard(dash);
        setStudents(st);
        setTeams(tm);
        setRoles(rl);
        setSuggestions(sg);
      } catch (ex) {
        setError(ex instanceof Error ? ex.message : "Failed to connect to backend API");
      } finally {
        setLoading(false);
      }
    },
    [selectedProject]
  );

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const handleReconnect = async () => {
    setReconnecting(true);
    setError(null);
    try {
      const status = await api.reconnectNeo4j();
      setHealth(status);
      await refreshAll();
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Reconnect failed");
    } finally {
      setReconnecting(false);
    }
  };

  const askConfirm = (
    title: string,
    message: string,
    confirmLabel: string,
    action: () => Promise<void>
  ) => {
    setConfirmState({ open: true, title, message, confirmLabel, action });
  };

  const runWithBusy = async (label: string, fn: () => Promise<void>) => {
    setBusyMsg(label);
    setError(null);
    try {
      await fn();
      setSelectedProject("");
      await refreshAll("");
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Operation failed");
    } finally {
      setBusyMsg(null);
    }
  };

  const isLive = health?.dataSource === "Live Neo4j";

  const handleLoadFullKb = () => {
    const exec = async () => {
      await runWithBusy("Loading 50-student knowledge base...", async () => {
        await api.loadFullKb();
      });
    };
    if (dashboard && !dashboard.isEmpty) {
      askConfirm(
        "Reset DB & Load 50-Student KB?",
        "Loads neo4j/02_seed_data.cypher (50 students, 4 projects, 9 teams, 10 skills).",
        "Load Full KB",
        exec
      );
    } else {
      void exec();
    }
  };

  const handleLoadSection6 = () => {
    const exec = async () => {
      await runWithBusy("Loading Section 6 dataset...", async () => {
        await api.loadSection6();
      });
    };
    if (dashboard && !dashboard.isEmpty) {
      askConfirm(
        "Reset DB & Load Section 6 (7 Students)?",
        "Loads the 7-student Section 6 baseline (Andi–Gita, Team Red & Blue).",
        "Load Section 6",
        exec
      );
    } else {
      void exec();
    }
  };

  const handleLoadExtended = () => {
    const exec = async () => {
      await runWithBusy("Loading Extended (14) dataset...", async () => {
        await api.loadExtended();
      });
    };
    if (dashboard && !dashboard.isEmpty) {
      askConfirm(
        "Reset DB & Load Extended (14 Students)?",
        "Loads the 14-student, 4-role (capacity=2) dataset.",
        "Load Extended",
        exec
      );
    } else {
      void exec();
    }
  };

  const handleSimulateFromSuggestion = (changes: WhatIfChange[]) => {
    setWhatIfChanges(changes);
    setAutoRunSignal((n) => n + 1);
    setTab("what-if");
  };

  const activeNav = NAV_ITEMS.find((n) => n.id === tab)!;

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarCollapsed ? "collapsed" : ""}`}>
        <div className="brand">
          <div className="brand-text">
            <h2 className="brand-title">TeamFit KBSE</h2>
            <p className="brand-sub">OWL 2 DL · SWRL · Neo4j</p>
          </div>
          <button
            type="button"
            className="btn btn-outline-ink btn-icon"
            onClick={toggleSidebar}
            title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {sidebarCollapsed ? <PanelLeftOpen size={14} /> : <PanelLeftClose size={14} />}
          </button>
        </div>

        <nav className="nav-list" aria-label="Main navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${tab === item.id ? "active" : ""}`}
                onClick={() => setTab(item.id)}
                title={sidebarCollapsed ? item.label : undefined}
                aria-label={item.label}
              >
                <Icon size={16} />
                <span className="nav-label">{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="footer-expanded">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span>{health?.dataSource ?? "Checking..."}</span>
              <button
                type="button"
                className="btn btn-outline-ink btn-icon"
                onClick={toggleTheme}
                title={`Switch to ${theme === "light" ? "Dark" : "Light"} Mode`}
                aria-label="Toggle theme"
              >
                {theme === "light" ? <Moon size={13} /> : <Sun size={13} />}
              </button>
            </div>
            <div className="mono" style={{ marginTop: 4 }}>
              {dashboard ? `${dashboard.totalStudents} students · ${dashboard.totalTeams} teams` : "..."}
            </div>
          </div>
          <div className="footer-collapsed">
            <span
              className="source-dot"
              style={{ backgroundColor: isLive ? "var(--emerald)" : "var(--amber)" }}
              title={
                dashboard
                  ? `${health?.dataSource ?? "Snapshot"} — ${dashboard.totalStudents} students · ${dashboard.totalTeams} teams`
                  : health?.dataSource ?? "Checking..."
              }
            />
            <button
              type="button"
              className="btn btn-outline-ink btn-icon"
              onClick={toggleTheme}
              title={`Switch to ${theme === "light" ? "Dark" : "Light"} Mode`}
              aria-label="Toggle theme"
            >
              {theme === "light" ? <Moon size={13} /> : <Sun size={13} />}
            </button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="row-wrap" style={{ gap: 8 }}>
            <button
              type="button"
              className="btn btn-outline-ink btn-icon"
              onClick={toggleSidebar}
              title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
              aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            >
              {sidebarCollapsed ? <PanelLeftOpen size={14} /> : <PanelLeftClose size={14} />}
            </button>
            <h1>{activeNav.label}</h1>
          </div>
          <div className="topbar-actions">
            {projects.length > 0 && (
              <select
                aria-label="Select project scope"
                value={selectedProject}
                onChange={(e) => setSelectedProject(e.target.value)}
                style={{ fontWeight: 600 }}
              >
                <option value="">All Projects ({projects.length})</option>
                {projects.map((p) => (
                  <option key={p.projectName} value={p.projectName}>
                    {p.projectName}
                  </option>
                ))}
              </select>
            )}

            <span
              className={`source-pill ${isLive ? "source-live" : "source-fallback"}`}
              title={health?.message || "Data source status"}
            >
              <span className="source-dot" />
              {health?.dataSource ?? "..."}
            </span>

            <button
              type="button"
              className="btn btn-outline-ink btn-icon"
              onClick={() => void handleReconnect()}
              disabled={reconnecting}
              title="Retry Neo4j connection"
            >
              <RefreshCw size={13} />
            </button>

            <button
              type="button"
              className="btn btn-outline-ink btn-icon"
              onClick={toggleTheme}
              title={`Switch to ${theme === "light" ? "Dark" : "Light"} Mode`}
              aria-label="Toggle light or dark theme"
            >
              {theme === "light" ? <Moon size={13} /> : <Sun size={13} />}
            </button>

            {isLive && (
              <>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={handleLoadFullKb}
                  disabled={Boolean(busyMsg)}
                >
                  <BookOpen size={12} />
                  KB (50)
                </button>
                <button
                  type="button"
                  className="btn btn-outline-ink btn-sm"
                  onClick={handleLoadSection6}
                  disabled={Boolean(busyMsg)}
                >
                  <Database size={12} />
                  Sec 6 (7)
                </button>
                <button
                  type="button"
                  className="btn btn-outline-ink btn-sm"
                  onClick={handleLoadExtended}
                  disabled={Boolean(busyMsg)}
                >
                  <Layers size={12} />
                  Ext (14)
                </button>
              </>
            )}
          </div>
        </header>

        {busyMsg && <div className="banner banner-info">{busyMsg}</div>}
        {error && (
          <div className="banner banner-error">
            <AlertTriangle size={15} />
            <div>{error}</div>
          </div>
        )}

        {loading && !dashboard ? (
          <div className="card">
            <p className="card-subtitle">Loading knowledge base...</p>
          </div>
        ) : (
          <>
            {tab === "dashboard" && (
              <DashboardPage
                data={dashboard}
                technicalRules={technicalRules}
                onLoadFullKb={handleLoadFullKb}
                onLoadSection6={handleLoadSection6}
                onLoadExtended={handleLoadExtended}
                onNavigate={setTab}
              />
            )}

            {tab === "students" && (
              <StudentsPage
                students={students}
                roles={roles}
                teams={teams}
                onCreateStudent={async (payload) => {
                  await api.createStudent(payload);
                  await refreshAll();
                }}
                onUpdateStudent={async (id, payload) => {
                  await api.updateStudent(id, payload);
                  await refreshAll();
                }}
                onDeleteStudent={(id) => {
                  askConfirm(
                    `Delete Student ${id}?`,
                    `Remove student ${id} and their preferences?`,
                    "Delete",
                    async () => {
                      await runWithBusy(`Deleting ${id}...`, async () => {
                        await api.deleteStudent(id);
                      });
                    }
                  );
                }}
                onUploadCsv={async (file) => {
                  const res = await api.uploadCsv("students", file);
                  await refreshAll();
                  return res;
                }}
              />
            )}

            {tab === "teams" && (
              <TeamsPage
                teams={teams}
                students={students}
                roles={roles}
                projects={projects}
                selectedProject={selectedProject}
                isLive={isLive}
                technicalRules={technicalRules}
                onCreateProject={async (payload) => {
                  const created = await api.createProject(payload);
                  await refreshAll();
                  return created;
                }}
                onDeleteProject={(projectName, teamCount) => {
                  const warn =
                    teamCount > 0
                      ? `This project is currently referenced by ${teamCount} team(s). Delete or reassign those teams first.`
                      : `Permanently delete project "${projectName}" and its role requirements?`;
                  askConfirm(
                    `Delete Project "${projectName}"?`,
                    warn,
                    "Delete Project",
                    async () => {
                      await runWithBusy(`Deleting project ${projectName}...`, async () => {
                        await api.deleteProject(projectName);
                      });
                    }
                  );
                }}
                onCreateTeam={async (name, projName) => {
                  await api.createTeam(name, projName);
                  await refreshAll();
                }}
                onDeleteTeam={(name) => {
                  askConfirm(
                    `Delete Team "${name}"?`,
                    `Members of "${name}" will become unassigned.`,
                    "Delete",
                    async () => {
                      await runWithBusy(`Deleting ${name}...`, async () => {
                        await api.deleteTeam(name);
                      });
                    }
                  );
                }}
                onAssignStudent={async (sid, tname, arole) => {
                  await api.assignStudent(sid, tname, arole);
                  await refreshAll();
                }}
                onUpdateRequirements={async (payload) => {
                  await api.updateProjectRequirements(payload);
                  await refreshAll();
                }}
                onUploadCsv={async (kind, file, projName) => {
                  const res = await api.uploadCsv(kind, file, projName);
                  await refreshAll();
                  return res;
                }}
              />
            )}

            {tab === "auto-generate" && (
              <AutoGeneratePage
                unassignedCount={dashboard?.unassignedStudents ?? 0}
                projects={projects}
                selectedProject={selectedProject}
                onApplied={() => refreshAll()}
              />
            )}

            {tab === "what-if" && (
              <WhatIfPage
                students={students}
                teams={teams}
                roles={roles}
                projects={projects}
                selectedProject={selectedProject}
                changes={whatIfChanges}
                setChanges={setWhatIfChanges}
                autoRunSignal={autoRunSignal}
                technicalRules={technicalRules}
              />
            )}

            {tab === "suggestions" && (
              <SuggestionsPage
                suggestions={suggestions}
                teams={teams}
                technicalRules={technicalRules}
                onSimulate={handleSimulateFromSuggestion}
              />
            )}

            {tab === "graph" && (
              <GraphPage
                teams={teams}
                students={students}
                roles={roles}
                selectedProject={selectedProject}
                theme={theme}
              />
            )}

            {tab === "parity" && (
              <ParityPage
                onLoadFullKb={async () => {
                  await runWithBusy("Loading 50-student KB...", async () => {
                    await api.loadFullKb();
                  });
                }}
              />
            )}
          </>
        )}
      </main>

      <ConfirmModal
        open={confirmState.open}
        title={confirmState.title}
        message={confirmState.message}
        confirmLabel={confirmState.confirmLabel}
        onCancel={() => setConfirmState((s) => ({ ...s, open: false, action: null }))}
        onConfirm={() => {
          const act = confirmState.action;
          setConfirmState((s) => ({ ...s, open: false, action: null }));
          if (act) void act();
        }}
      />
    </div>
  );
}
export default App;
