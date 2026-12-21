import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  Database,
  FlaskConical,
  GitBranch,
  LayoutDashboard,
  Layers,
  Lightbulb,
  Scale,
  Sparkles,
  Users,
  UserCheck,
} from "lucide-react";
import { api } from "./api";
import type {
  DashboardData,
  NavTab,
  ProjectInfo,
  RoleDef,
  StudentRec,
  SuggestionsData,
  TeamAssessment,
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
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "students", label: "Students", icon: UserCheck },
  { id: "teams", label: "Teams", icon: Users },
  { id: "auto-generate", label: "Auto-Generate", icon: Sparkles },
  { id: "what-if", label: "What-If", icon: FlaskConical },
  { id: "suggestions", label: "Suggestions", icon: Lightbulb },
  { id: "graph", label: "Graph", icon: GitBranch },
  { id: "parity", label: "Parity", icon: Scale },
];

export function App() {
  const [tab, setTab] = useState<NavTab>("dashboard");
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [students, setStudents] = useState<StudentRec[]>([]);
  const [teams, setTeams] = useState<TeamAssessment[]>([]);
  const [roles, setRoles] = useState<RoleDef[]>([]);
  const [project, setProject] = useState<ProjectInfo | null>(null);
  const [suggestions, setSuggestions] = useState<SuggestionsData | null>(null);

  const [loading, setLoading] = useState(true);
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

  const refreshAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, st, tm, rl, pj, sg] = await Promise.all([
        api.getDashboard(),
        api.getStudents(),
        api.getTeams(),
        api.getRoles(),
        api.getProject(),
        api.getSuggestions(),
      ]);
      setDashboard(dash);
      setStudents(st);
      setTeams(tm);
      setRoles(rl);
      setProject(pj);
      setSuggestions(sg);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to connect to Neo4j backend");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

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
      await refreshAll();
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Operation failed");
    } finally {
      setBusyMsg(null);
    }
  };

  const handleLoadSection6 = () => {
    const exec = async () => {
      await runWithBusy("Loading Section 6 demo dataset...", async () => {
        await api.loadSection6();
      });
    };
    if (dashboard && !dashboard.isEmpty) {
      askConfirm(
        "Reset DB & Load Section 6 Dataset?",
        "This will erase all current nodes in Neo4j and reset to the Section 6 scenario (Andi–Gita, Team Red, Team Blue, KBSE Final Project).",
        "Reset & Load Section 6",
        exec
      );
    } else {
      void exec();
    }
  };

  const handleLoadExtended = () => {
    const exec = async () => {
      await runWithBusy("Loading extended 14-student dataset...", async () => {
        await api.loadExtended();
      });
    };
    if (dashboard && !dashboard.isEmpty) {
      askConfirm(
        "Reset DB & Load Extended Dataset?",
        "This will erase all current nodes in Neo4j and load the 14-student, 4-role extended dataset.",
        "Reset & Load Extended",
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
      <aside className="sidebar">
        <div className="brand">
          <h2 className="brand-title">TeamFit KBSE</h2>
          <p className="brand-sub">Ontology &amp; Neo4j Reasoning</p>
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
              >
                <Icon size={17} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div>
            <strong>Engine:</strong> Live Neo4j Cypher
          </div>
          <div className="mono" style={{ marginTop: 4 }}>
            {dashboard ? `${dashboard.totalStudents} students · ${dashboard.totalTeams} teams` : "Connecting..."}
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <h1>{activeNav.label}</h1>
            <p className="topbar-sub">
              Student Team Compatibility Assessment &amp; Role Recommendation System
            </p>
          </div>
          <div className="topbar-actions">
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={handleLoadSection6}
              disabled={Boolean(busyMsg)}
            >
              <Database size={14} />
              Load Section 6 demo dataset
            </button>
            <button
              type="button"
              className="btn btn-outline-sand btn-sm"
              onClick={handleLoadExtended}
              disabled={Boolean(busyMsg)}
            >
              <Layers size={14} />
              Load extended dataset
            </button>
          </div>
        </header>

        {busyMsg && <div className="banner banner-info">{busyMsg}</div>}
        {error && (
          <div className="banner banner-error">
            <AlertTriangle size={18} />
            <div>
              <strong>Neo4j / API Error:</strong> {error}
            </div>
          </div>
        )}

        {loading && !dashboard ? (
          <div className="card">
            <p>Loading live data from Neo4j...</p>
          </div>
        ) : (
          <>
            {tab === "dashboard" && (
              <DashboardPage
                data={dashboard}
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
                    `Are you sure you want to delete student ${id} and all of their preferences?`,
                    "Delete Student",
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
                project={project}
                onCreateTeam={async (name) => {
                  await api.createTeam(name);
                  await refreshAll();
                }}
                onDeleteTeam={(name) => {
                  askConfirm(
                    `Delete Team "${name}"?`,
                    `Members of "${name}" will become unassigned.`,
                    "Delete Team",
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
                onUploadCsv={async (kind, file) => {
                  const res = await api.uploadCsv(kind, file);
                  await refreshAll();
                  return res;
                }}
              />
            )}

            {tab === "auto-generate" && (
              <AutoGeneratePage
                unassignedCount={dashboard?.unassignedStudents ?? 0}
                teamSize={dashboard?.teamSize ?? 0}
                onApplied={refreshAll}
              />
            )}

            {tab === "what-if" && (
              <WhatIfPage
                students={students}
                teams={teams}
                roles={roles}
                changes={whatIfChanges}
                setChanges={setWhatIfChanges}
                autoRunSignal={autoRunSignal}
              />
            )}

            {tab === "suggestions" && (
              <SuggestionsPage
                suggestions={suggestions}
                onSimulate={handleSimulateFromSuggestion}
              />
            )}

            {tab === "graph" && <GraphPage teams={teams} students={students} />}

            {tab === "parity" && (
              <ParityPage
                onLoadSection6={async () => {
                  await runWithBusy("Loading Section 6 dataset...", async () => {
                    await api.loadSection6();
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
