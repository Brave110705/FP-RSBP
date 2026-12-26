import { Component, useEffect, useMemo, useRef, useState } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { DataSet, Network } from "vis-network/standalone";
import type { Edge as VisEdge, Node as VisNode, Options as VisOptions } from "vis-network/standalone";
import {
  AlertTriangle,
  Layers,
  Maximize2,
  Pause,
  Play,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Wrench,
} from "lucide-react";
import { api } from "../api";
import type {
  GraphData,
  GraphEdge,
  GraphNode,
  RoleDef,
  StudentRec,
  TeamAssessment,
} from "../types";
import { PenaltyChips, ScoreBar, shortRole, StatusBadge } from "../components/Badge";
import { OntologyConceptView } from "../components/OntologyConceptView";

export interface GraphPageProps {
  teams: TeamAssessment[];
  students: StudentRec[];
  roles: RoleDef[];
  selectedProject: string;
  theme?: "light" | "dark";
}

type LayoutKind = "force" | "hierarchical" | "circular";
type PresetId = "overview" | "conflicts" | "skills" | "full" | "custom";

interface NodeLayers {
  projects: boolean;
  teams: boolean;
  students: boolean;
  unassigned: boolean;
  roles: boolean;
  skills: boolean;
  experiences: boolean;
  preferences: boolean;
}

interface EdgeLayers {
  roleAssignments: boolean;
  primaryInterest: boolean;
  alternativeInterest: boolean;
  incompatible: boolean;
  teamMembership: boolean;
  missingRole: boolean;
  suggestedForTeam: boolean;
  skillExpLinks: boolean;
}

interface LayerPresetConfig {
  id: Exclude<PresetId, "custom">;
  label: string;
  description: string;
  nodeLayers: NodeLayers;
  edgeLayers: EdgeLayers;
  conflictsOnly: boolean;
}

const LAYER_PRESETS: LayerPresetConfig[] = [
  {
    id: "overview",
    label: "Overview",
    description: "Projects, Teams, Roles & Students",
    nodeLayers: {
      projects: true,
      teams: true,
      students: true,
      unassigned: true,
      roles: true,
      skills: false,
      experiences: false,
      preferences: false,
    },
    edgeLayers: {
      roleAssignments: false,
      primaryInterest: true,
      alternativeInterest: false,
      incompatible: true,
      teamMembership: true,
      missingRole: true,
      suggestedForTeam: true,
      skillExpLinks: false,
    },
    conflictsOnly: false,
  },
  {
    id: "conflicts",
    label: "Conflicts & Risks",
    description: "Only Clashes, Missing Roles & Rank 3 Risks",
    nodeLayers: {
      projects: false,
      teams: true,
      students: true,
      unassigned: true,
      roles: true,
      skills: false,
      experiences: false,
      preferences: false,
    },
    edgeLayers: {
      roleAssignments: false,
      primaryInterest: true,
      alternativeInterest: false,
      incompatible: true,
      teamMembership: true,
      missingRole: true,
      suggestedForTeam: true,
      skillExpLinks: false,
    },
    conflictsOnly: true,
  },
  {
    id: "skills",
    label: "Skills & Tie-Breaker",
    description: "Students, Roles, Skills & Rank 1/2/3 Preferences",
    nodeLayers: {
      projects: false,
      teams: false,
      students: true,
      unassigned: true,
      roles: true,
      skills: true,
      experiences: false,
      preferences: true,
    },
    edgeLayers: {
      roleAssignments: false,
      primaryInterest: true,
      alternativeInterest: true,
      incompatible: false,
      teamMembership: false,
      missingRole: false,
      suggestedForTeam: false,
      skillExpLinks: true,
    },
    conflictsOnly: false,
  },
  {
    id: "full",
    label: "Full KB",
    description: "All node & relationship layers active",
    nodeLayers: {
      projects: true,
      teams: true,
      students: true,
      unassigned: true,
      roles: true,
      skills: true,
      experiences: true,
      preferences: true,
    },
    edgeLayers: {
      roleAssignments: true,
      primaryInterest: true,
      alternativeInterest: true,
      incompatible: true,
      teamMembership: true,
      missingRole: true,
      suggestedForTeam: true,
      skillExpLinks: true,
    },
    conflictsOnly: false,
  },
];

interface SelectedEdgeInfo {
  id: string;
  type: string;
  sourceLabel: string;
  targetLabel: string;
  properties: Record<string, unknown>;
}

interface NormalizedGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

function safeRecord(val: unknown): Record<string, unknown> {
  return val && typeof val === "object" && !Array.isArray(val)
    ? (val as Record<string, unknown>)
    : {};
}

function normalizeGraphData(raw: GraphData | null): NormalizedGraph {
  if (!raw) return { nodes: [], edges: [] };

  const nodeMap = new Map<string, GraphNode>();
  for (const n of Array.isArray(raw.nodes) ? raw.nodes : []) {
    if (!n || n.id === null || n.id === undefined) continue;
    const id = String(n.id).trim();
    if (!id || nodeMap.has(id)) continue;
    const props = safeRecord(n.properties);
    const labels = Array.isArray(n.labels) ? n.labels.filter(Boolean).map(String) : [];
    const nType =
      typeof n.type === "string" && n.type.trim()
        ? n.type.trim()
        : labels[0] || "Node";
    const fallbackLabel =
      n.displayLabel ??
      props.studentName ??
      props.teamName ??
      props.label ??
      props.name ??
      props.projectName ??
      id;
    nodeMap.set(id, {
      id,
      labels: labels.length ? labels : [nType],
      type: nType,
      displayLabel: String(fallbackLabel ?? id),
      properties: props,
    });
  }

  const edgeMap = new Map<string, GraphEdge>();
  for (const e of Array.isArray(raw.edges) ? raw.edges : []) {
    if (!e || e.id === null || e.id === undefined) continue;
    const id = String(e.id).trim();
    const source = e.source !== null && e.source !== undefined ? String(e.source).trim() : "";
    const target = e.target !== null && e.target !== undefined ? String(e.target).trim() : "";
    if (!id || !source || !target) continue;
    if (!nodeMap.has(source) || !nodeMap.has(target)) continue;
    if (edgeMap.has(id)) continue;
    const eType = typeof e.type === "string" && e.type.trim() ? e.type.trim() : "RELATED_TO";
    edgeMap.set(id, {
      id,
      source,
      target,
      type: eType,
      properties: safeRecord(e.properties),
    });
  }

  return {
    nodes: Array.from(nodeMap.values()),
    edges: Array.from(edgeMap.values()),
  };
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

class GraphErrorBoundary extends Component<
  { children: ReactNode; onReset?: () => void },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      message: error?.message || "Unexpected rendering error in Graph Explorer.",
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("GraphPage ErrorBoundary caught:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="card" style={{ padding: 24 }}>
          <div className="banner banner-error" style={{ marginBottom: 12 }}>
            <AlertTriangle size={16} />
            <div>
              <strong>Graph Explorer encountered a rendering issue.</strong>
              <div className="mono" style={{ fontSize: 11.5, marginTop: 4 }}>
                {this.state.message}
              </div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => {
              this.setState({ hasError: false, message: "" });
              this.props.onReset?.();
            }}
          >
            <RotateCcw size={13} />
            Recover Graph Explorer
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

function GraphPageInner({
  teams,
  students,
  roles,
  selectedProject,
  theme = "light",
}: GraphPageProps) {
  const [graphMode, setGraphMode] = useState<"data" | "ontology">("data");
  const containerRef = useRef<HTMLDivElement | null>(null);
  const networkRef = useRef<Network | null>(null);

  const [layoutMode, setLayoutMode] = useState<LayoutKind>("force");
  const [physicsEnabled, setPhysicsEnabled] = useState(true);
  const [teamFilter, setTeamFilter] = useState("");
  const [studentFilter, setStudentFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [showLabels, setShowLabels] = useState(true);

  const [activePreset, setActivePreset] = useState<PresetId>("overview");
  const [nodeLayers, setNodeLayers] = useState<NodeLayers>(LAYER_PRESETS[0].nodeLayers);
  const [edgeLayers, setEdgeLayers] = useState<EdgeLayers>(LAYER_PRESETS[0].edgeLayers);
  const [conflictsOnly, setConflictsOnly] = useState<boolean>(LAYER_PRESETS[0].conflictsOnly);

  const [rawGraphData, setRawGraphData] = useState<GraphData | null>(null);
  const [selectedNode, setSelectedNode] = useState<{
    node: GraphNode;
    degree: number;
  } | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<SelectedEdgeInfo | null>(null);
  const [visibleStats, setVisibleStats] = useState({ nodes: 0, edges: 0, dense: false });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [renderError, setRenderError] = useState<string | null>(null);

  const graphData = useMemo(() => normalizeGraphData(rawGraphData), [rawGraphData]);

  const teamLookup = useMemo(() => {
    const m = new Map<string, TeamAssessment>();
    (teams || []).forEach((t) => m.set(t.teamName, t));
    return m;
  }, [teams]);

  const studentLookup = useMemo(() => {
    const m = new Map<string, StudentRec>();
    (students || []).forEach((s) => m.set(s.studentID, s));
    return m;
  }, [students]);

  const applyPreset = (presetId: Exclude<PresetId, "custom">) => {
    const preset = LAYER_PRESETS.find((p) => p.id === presetId);
    if (!preset) return;
    setRenderError(null);
    setActivePreset(preset.id);
    setNodeLayers({ ...preset.nodeLayers });
    setEdgeLayers({ ...preset.edgeLayers });
    setConflictsOnly(preset.conflictsOnly);
  };

  const toggleNodeLayer = (key: keyof NodeLayers) => {
    setRenderError(null);
    setActivePreset("custom");
    setNodeLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const toggleEdgeLayer = (key: keyof EdgeLayers) => {
    setRenderError(null);
    setActivePreset("custom");
    setEdgeLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleTogglePhysics = () => {
    setPhysicsEnabled((prev) => {
      const next = !prev;
      try {
        if (networkRef.current && layoutMode !== "circular") {
          networkRef.current.setOptions({ physics: { enabled: next } });
        }
      } catch {
        // Ignore if network is mid-teardown
      }
      return next;
    });
  };

  const loadGraph = async (pFilter: string, tFilter: string, sFilter: string) => {
    setLoading(true);
    setError(null);
    setRenderError(null);
    setSelectedNode(null);
    setSelectedEdge(null);
    try {
      const data = await api.getGraph({
        projectName: !tFilter && !sFilter ? pFilter || undefined : undefined,
        teamName: tFilter || undefined,
        studentID: sFilter || undefined,
      });
      setRawGraphData(data);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to load knowledge graph");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadGraph(selectedProject, teamFilter, studentFilter);
  }, [selectedProject, teamFilter, studentFilter]);

  // Keep vis-network canvas crisp when left sidebar collapses/expands
  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof ResizeObserver === "undefined") return;
    let rafId = 0;
    const obs = new ResizeObserver(() => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        try {
          networkRef.current?.redraw();
        } catch {
          // Ignore transient resize errors
        }
      });
    });
    obs.observe(el);
    return () => {
      cancelAnimationFrame(rafId);
      obs.disconnect();
    };
  }, []);

  // Raw node counts by layer category for subtle count badges
  const layerCounts = useMemo(() => {
    const c = {
      projects: 0,
      teams: 0,
      students: 0,
      unassigned: 0,
      roles: 0,
      skills: 0,
      experiences: 0,
      preferences: 0,
    };
    const memberStudentIds = new Set<string>();
    graphData.edges.forEach((e) => {
      if (e.type === "HAS_MEMBER") memberStudentIds.add(e.target);
    });
    for (const n of graphData.nodes) {
      if (n.type === "Project") c.projects += 1;
      else if (n.type === "Team") c.teams += 1;
      else if (n.type === "Role") c.roles += 1;
      else if (n.type === "Skill") c.skills += 1;
      else if (n.type === "Experience") c.experiences += 1;
      else if (n.type === "InterestPreference") c.preferences += 1;
      else if (n.type === "Student") {
        const sid = String(n.properties.studentID || "");
        const st = studentLookup.get(sid);
        const isUnassigned = st ? st.isUnassigned : !memberStudentIds.has(n.id);
        if (isUnassigned) c.unassigned += 1;
        else c.students += 1;
      }
    }
    return c;
  }, [graphData, studentLookup]);

  useEffect(() => {
    if (!containerRef.current || !rawGraphData) return;

    const destroyNetwork = () => {
      if (networkRef.current) {
        try {
          networkRef.current.destroy();
        } catch {
          // Ignore teardown errors
        }
        networkRef.current = null;
      }
    };

    destroyNetwork();
    setRenderError(null);

    try {
      const isDark = theme === "dark";
      const textStroke = isDark ? "#0b1120" : "#ffffff";
      const studentFontColor = isDark ? "#e2e8f0" : "#0f172a";

      const memberNodeIds = new Set<string>();
      graphData.edges.forEach((e) => {
        if (e.type === "HAS_MEMBER") memberNodeIds.add(e.target);
      });

      const isStudentUnassigned = (n: GraphNode): boolean => {
        const sid = String(n.properties.studentID || "");
        const st = studentLookup.get(sid);
        return st ? st.isUnassigned : !memberNodeIds.has(n.id);
      };

      const classifyNode = (n: GraphNode): { visualType: string; isIssue: boolean } => {
        if (n.type === "Team") {
          const tname = String(n.properties.teamName || n.displayLabel);
          const ta = teamLookup.get(tname);
          if (ta) {
            if (ta.classifications.includes("BalancedTeam")) {
              return { visualType: "TeamBalanced", isIssue: false };
            }
            if (ta.classifications.includes("TeamWithInterestClash")) {
              return { visualType: "TeamConflicted", isIssue: true };
            }
            return { visualType: "TeamMissing", isIssue: true };
          }
          return { visualType: "TeamConflicted", isIssue: true };
        }
        if (n.type === "Student") {
          const sid = String(n.properties.studentID || "");
          const st = studentLookup.get(sid);
          if (isStudentUnassigned(n)) return { visualType: "Unassigned", isIssue: true };
          if (st?.highlyIncompatible) return { visualType: "StudentIncompatible", isIssue: true };
          if (st?.inClash) return { visualType: "StudentClash", isIssue: true };
          return { visualType: "Student", isIssue: false };
        }
        if (n.type === "Role") return { visualType: "Role", isIssue: true };
        if (n.type === "InterestPreference") {
          const rk = Number(n.properties.hasRank || 0);
          if (rk === 1) return { visualType: "PrefRank1", isIssue: false };
          if (rk === 2) return { visualType: "PrefRank2", isIssue: false };
          return { visualType: "PrefRank3", isIssue: false };
        }
        return { visualType: n.type || "Student", isIssue: false };
      };

      // 1. Node Layer Filtering
      let filteredNodes = graphData.nodes.filter((n) => {
        if (n.type === "Project" && !nodeLayers.projects) return false;
        if (n.type === "Team" && !nodeLayers.teams) return false;
        if (n.type === "Role" && !nodeLayers.roles) return false;
        if (n.type === "Skill" && !nodeLayers.skills) return false;
        if (n.type === "Experience" && !nodeLayers.experiences) return false;
        if (n.type === "InterestPreference" && !nodeLayers.preferences) return false;
        if (n.type === "Student") {
          const unassigned = isStudentUnassigned(n);
          if (unassigned && !nodeLayers.unassigned) return false;
          if (!unassigned && !nodeLayers.students) return false;
        }
        if (conflictsOnly && !classifyNode(n).isIssue) return false;
        return true;
      });

      let nodeIdSet = new Set(filteredNodes.map((n) => n.id));
      const rawNodeById = new Map<string, GraphNode>();
      graphData.nodes.forEach((n) => rawNodeById.set(n.id, n));

      // 2. Edge Layer Filtering
      let filteredEdges = graphData.edges.filter((e) => {
        if (!nodeIdSet.has(e.source) || !nodeIdSet.has(e.target)) return false;
        if (e.type === "ASSIGNED_TO" || e.type === "IS_RECOMMENDED_FOR") return false;

        const src = rawNodeById.get(e.source);
        const srcStudent =
          src?.type === "Student" ? studentLookup.get(String(src.properties.studentID || "")) : undefined;

        if (e.type === "HAS_MEMBER") return edgeLayers.teamMembership;
        if (e.type === "HAS_PRIMARY_INTEREST") return edgeLayers.primaryInterest;
        if (e.type === "HAS_ALTERNATIVE_ROLE") return edgeLayers.alternativeInterest;
        if (e.type === "NEEDS_ROLE") return edgeLayers.missingRole;
        if (e.type === "SUGGESTED_FOR_TEAM") return edgeLayers.suggestedForTeam;
        if (e.type === "HAS_SKILL" || e.type === "SUPPORTS_ROLE" || e.type === "HAS_EXPERIENCE") {
          return edgeLayers.skillExpLinks;
        }
        if (e.type === "HAS_ASSIGNED_ROLE") {
          if (srcStudent?.highlyIncompatible) return edgeLayers.incompatible;
          return edgeLayers.roleAssignments;
        }
        if (e.type === "HAS_PREFERENCE" || e.type === "PREFERS_FIELD") {
          return nodeLayers.preferences;
        }
        if (e.type === "REQUIRES_ROLE" || e.type === "BELONGS_TO_PROJECT") {
          return nodeLayers.projects;
        }
        return true;
      });

      // 3. Role Focus Dropdown Filtering
      if (roleFilter) {
        const targetRoleNode = filteredNodes.find(
          (n) =>
            n.type === "Role" &&
            (String(n.properties.name || "") === roleFilter || n.displayLabel === roleFilter)
        );
        if (targetRoleNode) {
          const keepIds = new Set<string>([targetRoleNode.id]);
          filteredEdges.forEach((e) => {
            if (e.target === targetRoleNode.id) keepIds.add(e.source);
            if (e.source === targetRoleNode.id) keepIds.add(e.target);
          });
          filteredEdges.forEach((e) => {
            if (e.type === "HAS_MEMBER" && keepIds.has(e.target)) keepIds.add(e.source);
            if (e.type === "SUGGESTED_FOR_TEAM" && keepIds.has(e.source)) keepIds.add(e.target);
            if (e.type === "HAS_PREFERENCE" && keepIds.has(e.target)) keepIds.add(e.source);
            if (e.type === "BELONGS_TO_PROJECT" && keepIds.has(e.source)) keepIds.add(e.target);
          });
          filteredNodes = filteredNodes.filter((n) => keepIds.has(n.id));
          nodeIdSet = new Set(filteredNodes.map((n) => n.id));
          filteredEdges = filteredEdges.filter(
            (e) => nodeIdSet.has(e.source) && nodeIdSet.has(e.target)
          );
        } else {
          filteredNodes = [];
          filteredEdges = [];
        }
      }

      // 4. Prune isolated vertices in Conflicts & Risks mode
      if (conflictsOnly) {
        const connected = new Set<string>();
        filteredEdges.forEach((e) => {
          connected.add(e.source);
          connected.add(e.target);
        });
        filteredNodes = filteredNodes.filter((n) => connected.has(n.id));
        nodeIdSet = new Set(filteredNodes.map((n) => n.id));
        filteredEdges = filteredEdges.filter(
          (e) => nodeIdSet.has(e.source) && nodeIdSet.has(e.target)
        );
      }

      // 5. Final strict deduplication & endpoint guard right before vis-network DataSet creation
      const finalNodeMap = new Map<string, GraphNode>();
      for (const n of filteredNodes) {
        if (n.id && !finalNodeMap.has(n.id)) finalNodeMap.set(n.id, n);
      }
      const finalNodes = Array.from(finalNodeMap.values());

      const finalEdgeMap = new Map<string, GraphEdge>();
      for (const e of filteredEdges) {
        if (
          e.id &&
          !finalEdgeMap.has(e.id) &&
          finalNodeMap.has(e.source) &&
          finalNodeMap.has(e.target)
        ) {
          finalEdgeMap.set(e.id, e);
        }
      }
      const finalEdges = Array.from(finalEdgeMap.values());

      const isDenseGraph = finalNodes.length > 140 || finalEdges.length > 300;
      setVisibleStats({
        nodes: finalNodes.length,
        edges: finalEdges.length,
        dense: isDenseGraph,
      });

      // Compute concentric ring coordinates when layout === 'circular'
      const circularPos = new Map<string, { x: number; y: number }>();
      if (layoutMode === "circular") {
        const rings: { filter: (n: GraphNode) => boolean; radius: number }[] = [
          { filter: (n) => n.type === "Role" || n.type === "Project", radius: 185 },
          { filter: (n) => n.type === "Team", radius: 360 },
          { filter: (n) => n.type === "Student", radius: 580 },
          {
            filter: (n) =>
              n.type === "Skill" || n.type === "Experience" || n.type === "InterestPreference",
            radius: 780,
          },
        ];
        rings.forEach(({ filter, radius }) => {
          const ringNodes = finalNodes.filter(filter);
          ringNodes.forEach((n, idx) => {
            const angle = (2 * Math.PI * idx) / Math.max(1, ringNodes.length) - Math.PI / 2;
            circularPos.set(n.id, {
              x: Math.round(radius * Math.cos(angle)),
              y: Math.round(radius * Math.sin(angle)),
            });
          });
        });
      }

      const defaultNodeStyle: Partial<VisNode> = {
        shape: "dot",
        size: 11,
        borderWidth: 1.5,
        color: {
          background: isDark ? "#64748b" : "#475569",
          border: isDark ? "#94a3b8" : "#334155",
          highlight: { background: "#6366f1", border: "#4338ca" },
        },
        font: {
          color: studentFontColor,
          size: 10.5,
          face: "Inter, sans-serif",
          strokeWidth: 2,
          strokeColor: textStroke,
        },
        level: 2,
      };

      const groupStyles: Record<string, Partial<VisNode>> = {
        Project: {
          shape: "box",
          shapeProperties: { borderRadius: 4 },
          color: {
            background: isDark ? "#334155" : "#0f172a",
            border: isDark ? "#64748b" : "#0f172a",
            highlight: { background: "#4338ca", border: "#818cf8" },
          },
          font: { color: "#ffffff", size: 11, face: "Inter, sans-serif" },
          margin: { top: 7, right: 10, bottom: 7, left: 10 },
          level: 0,
        },
        TeamBalanced: {
          shape: "box",
          shapeProperties: { borderRadius: 7 },
          color: {
            background: "#059669",
            border: "#047857",
            highlight: { background: "#10b981", border: "#065f46" },
          },
          font: { color: "#ffffff", size: 11, face: "Inter, sans-serif" },
          margin: { top: 6, right: 9, bottom: 6, left: 9 },
          level: 1,
        },
        TeamConflicted: {
          shape: "box",
          shapeProperties: { borderRadius: 7 },
          color: {
            background: "#dc2626",
            border: "#991b1b",
            highlight: { background: "#ef4444", border: "#7f1d1d" },
          },
          font: { color: "#ffffff", size: 11, face: "Inter, sans-serif" },
          margin: { top: 6, right: 9, bottom: 6, left: 9 },
          level: 1,
        },
        TeamMissing: {
          shape: "box",
          shapeProperties: { borderRadius: 7 },
          color: {
            background: "#d97706",
            border: "#b45309",
            highlight: { background: "#f59e0b", border: "#92400e" },
          },
          font: { color: "#ffffff", size: 11, face: "Inter, sans-serif" },
          margin: { top: 6, right: 9, bottom: 6, left: 9 },
          level: 1,
        },
        Student: defaultNodeStyle,
        StudentClash: {
          shape: "dot",
          size: 12,
          borderWidth: 2,
          color: {
            background: "#f43f5e",
            border: "#9f1239",
            highlight: { background: "#fb7185", border: "#881337" },
          },
          font: {
            color: isDark ? "#fda4af" : "#9f1239",
            size: 10.5,
            face: "Inter, sans-serif",
            strokeWidth: 2,
            strokeColor: textStroke,
          },
          level: 2,
        },
        StudentIncompatible: {
          shape: "dot",
          size: 14,
          borderWidth: 3,
          color: {
            background: "#dc2626",
            border: "#7f1d1d",
            highlight: { background: "#ef4444", border: "#450a0a" },
          },
          font: {
            color: isDark ? "#fca5a5" : "#991b1b",
            size: 10.5,
            face: "Inter, sans-serif",
            strokeWidth: 2,
            strokeColor: textStroke,
          },
          level: 2,
        },
        Unassigned: {
          shape: "diamond",
          size: 14,
          borderWidth: 2,
          color: {
            background: isDark ? "#6366f1" : "#4338ca",
            border: isDark ? "#a5b4fc" : "#312e81",
            highlight: { background: "#818cf8", border: "#3730a3" },
          },
          font: {
            color: isDark ? "#c7d2fe" : "#312e81",
            size: 10.5,
            face: "Inter, sans-serif",
            strokeWidth: 2,
            strokeColor: textStroke,
          },
          level: 2,
        },
        Role: {
          shape: "box",
          shapeProperties: { borderRadius: 10 },
          color: {
            background: isDark ? "#d97706" : "#f59e0b",
            border: "#92400e",
            highlight: { background: "#fbbf24", border: "#78350f" },
          },
          font: { color: "#ffffff", size: 11, face: "Inter, sans-serif" },
          margin: { top: 5, right: 9, bottom: 5, left: 9 },
          level: 3,
        },
        Skill: {
          shape: "dot",
          size: 8,
          borderWidth: 1.5,
          color: {
            background: "#0284c7",
            border: "#0369a1",
            highlight: { background: "#38bdf8", border: "#075985" },
          },
          font: {
            color: isDark ? "#7dd3fc" : "#0369a1",
            size: 9.5,
            face: "Inter, sans-serif",
            strokeWidth: 2,
            strokeColor: textStroke,
          },
          level: 4,
        },
        Experience: {
          shape: "hexagon",
          size: 10,
          borderWidth: 1.5,
          color: {
            background: "#0d9488",
            border: "#115e59",
            highlight: { background: "#2dd4bf", border: "#134e4a" },
          },
          font: {
            color: isDark ? "#5eead4" : "#115e59",
            size: 9.5,
            face: "Inter, sans-serif",
            strokeWidth: 2,
            strokeColor: textStroke,
          },
          level: 4,
        },
        PrefRank1: {
          shape: "box",
          shapeProperties: { borderRadius: 4 },
          color: { background: "#7c3aed", border: "#5b21b6" },
          font: { color: "#ffffff", size: 8, face: "JetBrains Mono, monospace" },
          margin: { top: 2, right: 4, bottom: 2, left: 4 },
          level: 3,
        },
        PrefRank2: {
          shape: "box",
          shapeProperties: { borderRadius: 4 },
          color: { background: "#0ea5e9", border: "#0369a1" },
          font: { color: "#ffffff", size: 8, face: "JetBrains Mono, monospace" },
          margin: { top: 2, right: 4, bottom: 2, left: 4 },
          level: 3,
        },
        PrefRank3: {
          shape: "box",
          shapeProperties: { borderRadius: 4 },
          color: { background: isDark ? "#475569" : "#94a3b8", border: "#64748b" },
          font: { color: "#ffffff", size: 8, face: "JetBrains Mono, monospace" },
          margin: { top: 2, right: 4, bottom: 2, left: 4 },
          level: 3,
        },
      };

      const visNodes: VisNode[] = finalNodes.map((n) => {
        const { visualType } = classifyNode(n);
        let lbl = n.displayLabel || n.id;
        if (n.type === "Team") {
          const ta = teamLookup.get(String(n.properties.teamName || n.displayLabel));
          if (ta) lbl = `${ta.teamName}\n${ta.compatibilityScore}/100`;
        } else if (n.type === "InterestPreference") {
          const rk = n.properties.hasRank;
          lbl = rk !== undefined && rk !== null ? `R${rk}` : n.displayLabel;
        }
        const pos = circularPos.get(n.id);
        const base = groupStyles[visualType] || defaultNodeStyle;
        return {
          id: n.id,
          label: showLabels ? lbl : "",
          title: `${n.type}: ${n.displayLabel}`,
          ...base,
          ...(pos ? { x: pos.x, y: pos.y, fixed: false } : {}),
        };
      });

      const classifyEdge = (e: GraphEdge): { kind: string; shortLabel: string } => {
        if (e.type === "NEEDS_ROLE") return { kind: "MISSING", shortLabel: "MISSING" };
        if (e.type === "SUGGESTED_FOR_TEAM") return { kind: "SUGGESTED", shortLabel: "MATCH" };
        if (e.type === "HAS_ALTERNATIVE_ROLE") return { kind: "ALTERNATIVE", shortLabel: "R2 ALT" };
        if (e.type === "HAS_SKILL" || e.type === "SUPPORTS_ROLE" || e.type === "HAS_EXPERIENCE") {
          return { kind: "SKILL_LINK", shortLabel: "" };
        }
        if (e.type === "HAS_PREFERENCE" || e.type === "PREFERS_FIELD") {
          return { kind: "PREF_LINK", shortLabel: "" };
        }
        if (e.type === "HAS_MEMBER") {
          const srcTeam = finalNodeMap.get(e.source);
          const ta = srcTeam
            ? teamLookup.get(String(srcTeam.properties.teamName || srcTeam.displayLabel))
            : undefined;
          if (ta?.classifications.includes("BalancedTeam")) {
            return { kind: "MEMBER_BALANCED", shortLabel: "" };
          }
          return { kind: "MEMBER", shortLabel: "" };
        }
        if (e.type === "REQUIRES_ROLE" || e.type === "BELONGS_TO_PROJECT") {
          return { kind: "STRUCTURAL", shortLabel: "" };
        }
        const src = finalNodeMap.get(e.source);
        if (src?.type === "Student") {
          const st = studentLookup.get(String(src.properties.studentID || ""));
          if (e.type === "HAS_PRIMARY_INTEREST") {
            if (st?.inClash) return { kind: "CLASH", shortLabel: "CLASH" };
            if (st?.isUnassigned) return { kind: "PRIMARY_UNASSIGNED", shortLabel: "R1" };
            return { kind: "BALANCED", shortLabel: "" };
          }
          if (e.type === "HAS_ASSIGNED_ROLE") {
            if (st?.highlyIncompatible) return { kind: "INCOMPATIBLE", shortLabel: "RANK 3" };
            return { kind: "ASSIGNED", shortLabel: "" };
          }
        }
        return { kind: "DEFAULT", shortLabel: "" };
      };

      const edgeStyleMap: Record<string, Partial<VisEdge>> = {
        CLASH: {
          color: { color: "#dc2626", highlight: "#ef4444" },
          width: 2.5,
          arrows: "to",
          font: { color: isDark ? "#fca5a5" : "#b91c1c", size: 9, strokeWidth: 2, strokeColor: textStroke },
        },
        MISSING: {
          color: { color: "#d97706", highlight: "#f59e0b" },
          width: 2.2,
          dashes: [6, 4],
          arrows: "to",
          font: { color: isDark ? "#fcd34d" : "#b45309", size: 9, strokeWidth: 2, strokeColor: textStroke },
        },
        INCOMPATIBLE: {
          color: { color: isDark ? "#f87171" : "#991b1b", highlight: "#ef4444" },
          width: 2.2,
          dashes: [3, 3],
          arrows: "to",
          font: { color: isDark ? "#fca5a5" : "#991b1b", size: 9, strokeWidth: 2, strokeColor: textStroke },
        },
        BALANCED: {
          color: { color: "#10b981", highlight: "#34d399" },
          width: 1.6,
          arrows: "to",
        },
        PRIMARY_UNASSIGNED: {
          color: { color: "#6366f1", highlight: "#818cf8" },
          width: 1.6,
          arrows: "to",
          font: { color: isDark ? "#c7d2fe" : "#4338ca", size: 8.5, strokeWidth: 2, strokeColor: textStroke },
        },
        ALTERNATIVE: {
          color: { color: "#0ea5e9", highlight: "#38bdf8" },
          width: 1.5,
          dashes: [4, 4],
          arrows: "to",
          font: { color: isDark ? "#7dd3fc" : "#0369a1", size: 8.5, strokeWidth: 2, strokeColor: textStroke },
        },
        SUGGESTED: {
          color: { color: isDark ? "#818cf8" : "#4338ca", highlight: "#6366f1" },
          width: 2.2,
          dashes: [5, 4],
          arrows: "to",
          font: { color: isDark ? "#c7d2fe" : "#3730a3", size: 9, strokeWidth: 2, strokeColor: textStroke },
        },
        MEMBER_BALANCED: {
          color: { color: isDark ? "#065f46" : "#6ee7b7" },
          width: 1.2,
          arrows: "to",
        },
        MEMBER: {
          color: { color: isDark ? "#334155" : "#cbd5e1" },
          width: 1.1,
          arrows: "to",
        },
        ASSIGNED: {
          color: { color: isDark ? "#475569" : "#94a3b8" },
          width: 1.2,
          arrows: "to",
        },
        STRUCTURAL: {
          color: { color: isDark ? "#334155" : "#94a3b8" },
          width: 1,
          dashes: [2, 3],
          arrows: "to",
        },
        SKILL_LINK: {
          color: { color: isDark ? "#0369a1" : "#7dd3fc" },
          width: 1,
          arrows: "to",
        },
        PREF_LINK: {
          color: { color: isDark ? "#5b21b6" : "#c4b5fd" },
          width: 0.9,
          dashes: [2, 2],
          arrows: "to",
        },
        DEFAULT: {
          color: { color: isDark ? "#334155" : "#cbd5e1" },
          width: 1,
          arrows: "to",
        },
      };

      const visEdges: VisEdge[] = finalEdges.map((e) => {
        const { kind, shortLabel } = classifyEdge(e);
        const st = edgeStyleMap[kind] || edgeStyleMap.DEFAULT;
        const showEdgeLabel = showLabels && Boolean(shortLabel) && !isDenseGraph;
        return {
          id: e.id,
          from: e.source,
          to: e.target,
          label: showEdgeLabel ? shortLabel : "",
          smooth: isDenseGraph
            ? { enabled: false, type: "continuous", roundness: 0 }
            : {
                enabled: true,
                type: layoutMode === "hierarchical" ? "cubicBezier" : "continuous",
                roundness: 0.35,
              },
          ...st,
        };
      });

      const options: VisOptions = {
        interaction: {
          hover: true,
          tooltipDelay: 120,
          dragNodes: true,
          dragView: true,
          zoomView: true,
          hideEdgesOnDrag: isDenseGraph,
        },
        layout:
          layoutMode === "hierarchical"
            ? {
                hierarchical: {
                  enabled: true,
                  direction: "UD",
                  sortMethod: "directed",
                  levelSeparation: 120,
                  nodeSpacing: 95,
                },
              }
            : { hierarchical: { enabled: false } },
        physics:
          layoutMode === "circular"
            ? { enabled: false }
            : {
                enabled: physicsEnabled,
                timestep: isDenseGraph ? 0.45 : 0.5,
                barnesHut: {
                  gravitationalConstant: isDenseGraph ? -4800 : -6200,
                  centralGravity: isDenseGraph ? 0.3 : 0.25,
                  springLength: isDenseGraph ? 115 : 135,
                  springConstant: 0.035,
                  damping: isDenseGraph ? 0.22 : 0.16,
                  avoidOverlap: isDenseGraph ? 0.05 : 0.12,
                },
                stabilization: {
                  enabled: true,
                  iterations: isDenseGraph ? 75 : 150,
                  updateInterval: 25,
                  fit: true,
                },
              },
      };

      const nodesDataSet = new DataSet<VisNode>();
      const edgesDataSet = new DataSet<VisEdge>();
      nodesDataSet.update(visNodes);
      edgesDataSet.update(visEdges);

      const network = new Network(
        containerRef.current,
        { nodes: nodesDataSet, edges: edgesDataSet },
        options
      );

      network.on("click", (params) => {
        if (params.nodes && params.nodes.length > 0) {
          const nid = String(params.nodes[0]);
          const raw = finalNodeMap.get(nid);
          if (raw) {
            const deg = finalEdges.filter((e) => e.source === nid || e.target === nid).length;
            setSelectedEdge(null);
            setSelectedNode({ node: raw, degree: deg });
          }
        } else if (params.edges && params.edges.length > 0) {
          const eid = String(params.edges[0]);
          const rawEdge = finalEdgeMap.get(eid);
          if (rawEdge) {
            const srcNode = finalNodeMap.get(rawEdge.source);
            const tgtNode = finalNodeMap.get(rawEdge.target);
            setSelectedNode(null);
            setSelectedEdge({
              id: rawEdge.id,
              type: rawEdge.type,
              sourceLabel: srcNode?.displayLabel || rawEdge.source,
              targetLabel: tgtNode?.displayLabel || rawEdge.target,
              properties: rawEdge.properties || {},
            });
          }
        }
      });

      networkRef.current = network;
    } catch (ex) {
      console.error("GraphPage vis-network render error:", ex);
      setRenderError(
        ex instanceof Error ? ex.message : "Failed to render network view for this layer selection."
      );
      destroyNetwork();
    }

    return () => {
      destroyNetwork();
    };
    // Note: physicsEnabled intentionally excluded so toggling Pause/Resume calls setOptions live without rebuilding the graph
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [
    rawGraphData,
    graphData,
    layoutMode,
    roleFilter,
    showLabels,
    nodeLayers,
    edgeLayers,
    conflictsOnly,
    theme,
    teamLookup,
    studentLookup,
  ]);

  const handleResetFilters = () => {
    setRenderError(null);
    setLayoutMode("force");
    setPhysicsEnabled(true);
    setTeamFilter("");
    setStudentFilter("");
    setRoleFilter("");
    setShowLabels(true);
    applyPreset("overview");
  };

  const renderInspector = () => {
    if (selectedEdge) {
      return (
        <div className="stack" style={{ gap: 10 }}>
          <div>
            <div className="rail-section-title">Edge</div>
            <div className="mono" style={{ fontWeight: 700, fontSize: 12.5 }}>
              {selectedEdge.type}
            </div>
          </div>
          <div
            style={{
              padding: 9,
              borderRadius: 6,
              backgroundColor: "var(--bg-canvas)",
              border: "1px solid var(--border)",
              fontSize: 12,
            }}
          >
            <div><strong>From:</strong> {selectedEdge.sourceLabel}</div>
            <div style={{ marginTop: 3 }}><strong>To:</strong> {selectedEdge.targetLabel}</div>
          </div>
          {Object.keys(selectedEdge.properties).length > 0 && (
            <table>
              <tbody>
                {Object.entries(selectedEdge.properties).map(([k, v]) => (
                  <tr key={k}>
                    <td className="mono" style={{ color: "var(--ink-muted)" }}>{k}</td>
                    <td className="mono">{String(v)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      );
    }

    if (!selectedNode) {
      return (
        <div style={{ padding: "36px 8px", textAlign: "center", color: "var(--ink-muted)" }}>
          <div style={{ fontWeight: 600, color: "var(--ink)", marginBottom: 4 }}>
            Node &amp; Edge Inspector
          </div>
          <div style={{ fontSize: 12 }}>
            Drag nodes to explore physics or click any vertex/edge to inspect attributes, degree, skills, preferences, and penalties.
          </div>
        </div>
      );
    }

    const { node, degree } = selectedNode;
    const teamDetail =
      node.type === "Team"
        ? teamLookup.get(String(node.properties.teamName || node.displayLabel))
        : undefined;
    const studentDetail =
      node.type === "Student"
        ? studentLookup.get(String(node.properties.studentID || ""))
        : undefined;

    return (
      <div className="stack" style={{ gap: 10 }}>
        <div>
          <div className="row-wrap" style={{ justifyContent: "space-between" }}>
            <span className="badge badge-neutral">{node.type}</span>
            <span className="mono" style={{ fontSize: 11, color: "var(--ink-muted)" }}>
              Deg: {degree}
            </span>
          </div>
          <h3 style={{ margin: "6px 0 2px", fontSize: 15 }}>{node.displayLabel}</h3>
          {studentDetail && (
            <div className="mono" style={{ fontSize: 11.5, color: "var(--ink-muted)" }}>
              {studentDetail.studentID} · {studentDetail.teamName || "Unassigned"}
            </div>
          )}
          {teamDetail && (
            <div style={{ marginTop: 4 }}>
              <ScoreBar score={teamDetail.compatibilityScore} />
            </div>
          )}
        </div>

        {teamDetail && (
          <>
            <PenaltyChips team={teamDetail} />
            <div>
              <div className="rail-section-title">Roles</div>
              <table>
                <tbody>
                  {teamDetail.roleDistribution.map((r) => (
                    <tr key={r.role}>
                      <td>{shortRole(r.role)}</td>
                      <td
                        className="mono"
                        style={{
                          textAlign: "right",
                          fontWeight: 700,
                          color: r.isClash
                            ? "var(--crimson-text)"
                            : r.isMissing
                            ? "var(--amber-text)"
                            : "var(--emerald-text)",
                        }}
                      >
                        {r.count}/{r.capacity}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {studentDetail && (
          <>
            <div className="row-wrap" style={{ gap: 4 }}>
              {studentDetail.highlyIncompatible && (
                <StatusBadge status="HighlyIncompatibleAssignment" compact />
              )}
              {studentDetail.inClash && <StatusBadge status="TeamWithInterestClash" compact />}
              {studentDetail.isUnassigned && (
                <span className="badge badge-neutral">Unassigned</span>
              )}
            </div>
            <div>
              <div className="rail-section-title">Preferences</div>
              <table>
                <tbody>
                  {studentDetail.ranks.map((rk) => (
                    <tr key={rk.rank}>
                      <td className="mono">R{rk.rank}</td>
                      <td>{shortRole(rk.role)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {studentDetail.skills.length > 0 && (
              <div>
                <div className="rail-section-title">Skills (1–5)</div>
                <div className="stack" style={{ gap: 5 }}>
                  {studentDetail.skills.map((sk) => (
                    <div key={sk.name}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11.5 }}>
                        <span>{sk.label || sk.name}</span>
                        <span className="mono">{sk.proficiencyLevel}/5</span>
                      </div>
                      <div
                        style={{
                          height: 4,
                          borderRadius: 99,
                          backgroundColor: "var(--surface-subtle)",
                          overflow: "hidden",
                        }}
                      >
                        <div
                          style={{
                            width: `${(sk.proficiencyLevel / 5) * 100}%`,
                            height: "100%",
                            backgroundColor: "var(--accent)",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </>
        )}

        {!teamDetail && !studentDetail && (
          <table>
            <tbody>
              {Object.entries(node.properties).map(([k, v]) => (
                <tr key={k}>
                  <td className="mono" style={{ color: "var(--ink-muted)" }}>{k}</td>
                  <td className="mono">{String(v)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    );
  };

  const presetIcon = (id: Exclude<PresetId, "custom">) => {
    if (id === "conflicts") return <AlertTriangle size={12} />;
    if (id === "skills") return <Wrench size={12} />;
    if (id === "full") return <Sparkles size={12} />;
    return <Layers size={12} />;
  };

  const nodeLayerItems: {
    key: keyof NodeLayers;
    label: string;
    color: string;
    count: number;
  }[] = [
    { key: "projects", label: "Projects", color: theme === "dark" ? "#334155" : "#0f172a", count: layerCounts.projects },
    { key: "teams", label: "Teams", color: "#059669", count: layerCounts.teams },
    { key: "students", label: "Students", color: "#475569", count: layerCounts.students },
    { key: "unassigned", label: "Unassigned", color: "#4338ca", count: layerCounts.unassigned },
    { key: "roles", label: "Roles", color: "#f59e0b", count: layerCounts.roles },
    { key: "skills", label: "Skills", color: "#0284c7", count: layerCounts.skills },
    { key: "experiences", label: "Experiences", color: "#0d9488", count: layerCounts.experiences },
    { key: "preferences", label: "Preferences (R1–R3)", color: "#7c3aed", count: layerCounts.preferences },
  ];

  const edgeLayerItems: {
    key: keyof EdgeLayers;
    label: string;
    color: string;
    style: "solid" | "dashed" | "dotted";
  }[] = [
    { key: "primaryInterest", label: "Primary Interest (R1)", color: "#10b981", style: "solid" },
    { key: "alternativeInterest", label: "Alternative (R2)", color: "#0ea5e9", style: "dashed" },
    { key: "roleAssignments", label: "Role Assignments", color: "#64748b", style: "solid" },
    { key: "incompatible", label: "Incompatible (R≥3)", color: "#dc2626", style: "dotted" },
    { key: "teamMembership", label: "Team Membership", color: "#94a3b8", style: "solid" },
    { key: "missingRole", label: "Missing Role", color: "#d97706", style: "dashed" },
    { key: "suggestedForTeam", label: "Suggested Match", color: "#4338ca", style: "dashed" },
    { key: "skillExpLinks", label: "Skill / Exp Links", color: "#0284c7", style: "solid" },
  ];

  if (graphMode === "ontology") {
    return <OntologyConceptView theme={theme} onBackToData={() => setGraphMode("data")} />;
  }

  return (
    <div className="graph-shell">
      {error && <div className="banner banner-error">{error}</div>}
      {renderError && (
        <div className="banner banner-error" style={{ justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <strong>Graph render warning:</strong> {renderError}
          </div>
          <button type="button" className="btn btn-outline-ink btn-sm" onClick={handleResetFilters}>
            <RotateCcw size={12} />
            Reset to Overview
          </button>
        </div>
      )}

      {/* Top Quick Layer Presets & Stats Bar */}
      <div className="graph-toolbar" style={{ marginBottom: 8 }}>
        <div>
          <div className="card-title">Graph View</div>
          <p className="card-subtitle" style={{ margin: "3px 0 0" }}>Switch between project data and ontology concepts.</p>
        </div>
        <div className="row-wrap" style={{ gap: 6 }}>
          <button type="button" className="btn btn-primary btn-sm" aria-pressed="true">Data Graph</button>
          <button type="button" className="btn btn-outline-ink btn-sm" onClick={() => setGraphMode("ontology")}>Ontology Concepts</button>
        </div>
      </div>
      <div className="graph-toolbar">
        <div className="row-wrap" style={{ gap: 8 }}>
          <span className="rail-section-title" style={{ marginBottom: 0 }}>
            Presets
          </span>
          <div className="subtab-bar">
            {LAYER_PRESETS.map((p) => (
              <button
                key={p.id}
                type="button"
                className={`subtab-btn ${activePreset === p.id ? "active" : ""}`}
                onClick={() => applyPreset(p.id)}
                title={p.description}
              >
                {presetIcon(p.id)}
                {p.label}
              </button>
            ))}
          </div>
          {activePreset === "custom" && (
            <span className="badge badge-neutral">Custom</span>
          )}
          {visibleStats.dense && (
            <span
              className="badge badge-neutral"
              title="Straight edges & reduced stabilization iterations enabled for smooth 60fps performance"
            >
              Dense Graph Mode
            </span>
          )}
        </div>

        <div className="row-wrap" style={{ gap: 6 }}>
          <span className="mono" style={{ fontSize: 11.5, color: "var(--ink-muted)", marginRight: 4 }}>
            {visibleStats.nodes} vertices · {visibleStats.edges} edges
          </span>
          <button
            type="button"
            className="btn btn-outline-ink btn-sm"
            onClick={() => void loadGraph(selectedProject, teamFilter, studentFilter)}
            disabled={loading}
          >
            <RefreshCw size={12} />
            {loading ? "..." : "Refresh"}
          </button>
        </div>
      </div>

      {/* Main 3-Pane NodeXL Workspace */}
      <div className="graph-workspace">
        <aside className="graph-rail">
          {/* Layout & Physics Controls */}
          <div className="stack" style={{ gap: 6 }}>
            <div className="rail-section-title">Layout &amp; Physics</div>
            <select
              aria-label="Graph layout"
              value={layoutMode}
              onChange={(e) => setLayoutMode(e.target.value as LayoutKind)}
              style={{ width: "100%" }}
            >
              <option value="force">Force-Directed (Physics)</option>
              <option value="hierarchical">Hierarchical (Top-Down)</option>
              <option value="circular">Circular Ring</option>
            </select>

            <button
              type="button"
              className={`btn btn-sm ${physicsEnabled && layoutMode !== "circular" ? "btn-primary" : "btn-outline-ink"}`}
              style={{ width: "100%", justifyContent: "center" }}
              onClick={handleTogglePhysics}
              disabled={layoutMode === "circular"}
              title={
                layoutMode === "circular"
                  ? "Physics disabled in Circular Ring layout"
                  : physicsEnabled
                  ? "Freeze node positions"
                  : "Resume live bouncy physics"
              }
            >
              {physicsEnabled && layoutMode !== "circular" ? (
                <>
                  <Pause size={12} />
                  Pause Physics
                </>
              ) : (
                <>
                  <Play size={12} />
                  Resume Physics
                </>
              )}
            </button>

            <div className="row-wrap" style={{ gap: 5 }}>
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                style={{ flex: 1, justifyContent: "center" }}
                onClick={() =>
                  networkRef.current?.fit({
                    animation: { duration: 300, easingFunction: "easeInOutQuad" },
                  })
                }
              >
                <Maximize2 size={12} />
                Fit Graph
              </button>
              <button
                type="button"
                className="btn btn-outline-ink btn-sm"
                style={{ flex: 1, justifyContent: "center" }}
                onClick={handleResetFilters}
              >
                <RotateCcw size={12} />
                Reset
              </button>
            </div>
          </div>

          {/* Scope & Role Focus Filters */}
          <div className="stack" style={{ gap: 5, borderTop: "1px solid var(--border)", paddingTop: 8 }}>
            <div className="rail-section-title">Scope &amp; Role Focus</div>
            <select
              aria-label="Role focus"
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              style={{ width: "100%" }}
            >
              <option value="">All {roles.length || 6} Roles</option>
              {roles.map((r) => (
                <option key={r.name} value={r.name}>
                  {shortRole(r.name)} ({r.label})
                </option>
              ))}
            </select>
            <select
              aria-label="Filter by team"
              value={teamFilter}
              onChange={(e) => {
                setTeamFilter(e.target.value);
                setStudentFilter("");
              }}
              style={{ width: "100%" }}
            >
              <option value="">{selectedProject ? selectedProject : "All Teams"}</option>
              {teams.map((t) => (
                <option key={t.teamName} value={t.teamName}>
                  {t.teamName}
                </option>
              ))}
            </select>
            <select
              aria-label="Filter by student"
              value={studentFilter}
              onChange={(e) => {
                setStudentFilter(e.target.value);
                setTeamFilter("");
              }}
              style={{ width: "100%" }}
            >
              <option value="">All Students</option>
              {students.map((s) => (
                <option key={s.studentID} value={s.studentID}>
                  {s.studentID} — {s.studentName}
                </option>
              ))}
            </select>
            <div className="row-wrap" style={{ justifyContent: "space-between", paddingTop: 2 }}>
              <label className="check-row">
                <input
                  type="checkbox"
                  checked={showLabels}
                  onChange={(e) => setShowLabels(e.target.checked)}
                />
                <span>Labels</span>
              </label>
              <label
                className="check-row"
                style={{ color: "var(--crimson-text)", fontWeight: 600 }}
                title="Hide balanced teams and non-conflicting assigned students"
              >
                <input
                  type="checkbox"
                  checked={conflictsOnly}
                  onChange={(e) => {
                    setActivePreset("custom");
                    setConflictsOnly(e.target.checked);
                  }}
                />
                <span>Issues Only</span>
              </label>
            </div>
          </div>

          {/* Granular Node Layers */}
          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 8 }}>
            <div className="rail-section-title">
              <span>Node Layers</span>
              <span className="mono" style={{ fontWeight: 500 }}>
                {Object.values(nodeLayers).filter(Boolean).length}/8
              </span>
            </div>
            <div className="stack" style={{ gap: 2.5 }}>
              {nodeLayerItems.map((item) => (
                <label
                  key={item.key}
                  className="check-row"
                  style={{ justifyContent: "space-between" }}
                >
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <input
                      type="checkbox"
                      checked={nodeLayers[item.key]}
                      onChange={() => toggleNodeLayer(item.key)}
                    />
                    <span className="layer-dot" style={{ backgroundColor: item.color }} />
                    <span>{item.label}</span>
                  </span>
                  <span className="mono" style={{ fontSize: 10, color: "var(--ink-muted)" }}>
                    {item.count}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Granular Edge Layers */}
          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 8 }}>
            <div className="rail-section-title">
              <span>Edge Layers</span>
              <span className="mono" style={{ fontWeight: 500 }}>
                {Object.values(edgeLayers).filter(Boolean).length}/8
              </span>
            </div>
            <div className="stack" style={{ gap: 2.5 }}>
              {edgeLayerItems.map((item) => (
                <label key={item.key} className="check-row">
                  <input
                    type="checkbox"
                    checked={edgeLayers[item.key]}
                    onChange={() => toggleEdgeLayer(item.key)}
                  />
                  <span
                    className="layer-line"
                    style={{
                      borderTopStyle: item.style,
                      borderTopColor: item.color,
                    }}
                  />
                  <span>{item.label}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Clean Visual Legend */}
          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 8 }}>
            <div className="rail-section-title">Legend — Vertices</div>
            <div className="legend-grid">
              <span className="legend-item">
                <span
                  className="legend-swatch legend-rect"
                  style={{ backgroundColor: theme === "dark" ? "#334155" : "#0f172a" }}
                />
                Project
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-pill" style={{ backgroundColor: "#059669" }} />
                Balanced
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-pill" style={{ backgroundColor: "#dc2626" }} />
                Conflicted
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-pill" style={{ backgroundColor: "#d97706" }} />
                Missing
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-dot-ring" style={{ backgroundColor: "#dc2626" }} />
                Rank ≥ 3
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-pill" style={{ backgroundColor: "#f59e0b" }} />
                Role
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-dot" style={{ backgroundColor: "#475569" }} />
                Student
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-diamond" style={{ backgroundColor: "#4338ca" }} />
                Unassigned
              </span>
              <span className="legend-item">
                <span className="legend-swatch legend-dot" style={{ backgroundColor: "#0284c7" }} />
                Skill
              </span>
            </div>

            <div className="rail-section-title" style={{ marginTop: 8 }}>
              Legend — Edges
            </div>
            <div className="stack" style={{ gap: 3 }}>
              <span className="legend-item">
                <span className="layer-line" style={{ borderTopStyle: "solid", borderTopColor: "#dc2626" }} />
                Interest Clash
              </span>
              <span className="legend-item">
                <span className="layer-line" style={{ borderTopStyle: "dashed", borderTopColor: "#d97706" }} />
                Missing Role (needsRole)
              </span>
              <span className="legend-item">
                <span className="layer-line" style={{ borderTopStyle: "solid", borderTopColor: "#10b981" }} />
                Balanced Primary
              </span>
              <span className="legend-item">
                <span className="layer-line" style={{ borderTopStyle: "dashed", borderTopColor: "#4338ca" }} />
                Suggested Match
              </span>
            </div>
          </div>
        </aside>

        <div style={{ position: "relative", minHeight: 0 }}>
          <div ref={containerRef} className="cyto-box" />
        </div>

        <aside className="graph-inspector">{renderInspector()}</aside>
      </div>
    </div>
  );
}

export function GraphPage(props: GraphPageProps) {
  const [resetKey, setResetKey] = useState(0);
  return (
    <GraphErrorBoundary onReset={() => setResetKey((k) => k + 1)}>
      <GraphPageInner key={resetKey} {...props} />
    </GraphErrorBoundary>
  );
}
