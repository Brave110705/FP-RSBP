import { useEffect, useMemo, useRef, useState } from "react";
import { DataSet, Network } from "vis-network/standalone";
import type { Edge as VisEdge, Node as VisNode, Options as VisOptions } from "vis-network/standalone";
import type { GraphEdge, GraphNode } from "../types";

interface OntologyConceptViewProps {
  theme: "light" | "dark";
  onBackToData: () => void;
}

const CONCEPT_NODES: GraphNode[] = [
  {
    id: "concept-student",
    labels: ["Student"],
    type: "Student",
    displayLabel: "Student",
    properties: {
      description: "A student profile with identity, ranked preferences, skills, experience, and optional team and role assignments.",
      dataProperties: "studentID: string; studentName: string",
    },
  },
  {
    id: "concept-preference",
    labels: ["InterestPreference"],
    type: "InterestPreference",
    displayLabel: "Interest Preference",
    properties: {
      description: "A ranked role preference owned by a student. Rank 1 drives the primary interest rule and rank 2 provides an alternative.",
      dataProperties: "hasRank: integer",
    },
  },
  {
    id: "concept-role",
    labels: ["Role"],
    type: "Role",
    displayLabel: "Role",
    properties: {
      description: "A project role such as Frontend, Backend, UI/UX, Database, Project Management, or Quality Assurance.",
      dataProperties: "name: string; label: string",
    },
  },
  {
    id: "concept-team",
    labels: ["Team"],
    type: "Team",
    displayLabel: "Team",
    properties: {
      description: "A group of students assessed against the role requirements of its project.",
      dataProperties: "teamName: string",
    },
  },
  {
    id: "concept-project",
    labels: ["Project"],
    type: "Project",
    displayLabel: "Project",
    properties: {
      description: "A project that defines the roles and capacities required by its teams.",
      dataProperties: "projectName: string",
    },
  },
  {
    id: "concept-project-requirement",
    labels: ["ProjectRequirement"],
    type: "ProjectRequirement",
    displayLabel: "Project Requirement",
    properties: {
      description: "A requirement group attached to a project. It contains one or more required role entries.",
      dataProperties: "No scalar data properties in the current model",
    },
  },
  {
    id: "concept-required-role",
    labels: ["RequiredRole"],
    type: "RequiredRole",
    displayLabel: "Required Role",
    properties: {
      description: "A project requirement entry that points to a role and states its required capacity.",
      dataProperties: "requiredCapacity: integer",
    },
  },
  {
    id: "concept-skill",
    labels: ["Skill"],
    type: "Skill",
    displayLabel: "Skill",
    properties: {
      description: "A skill recorded for a student. A skill can support a role and can help break ties in recommendations.",
      dataProperties: "name: string; label: string; proficiencyLevel: integer",
    },
  },
  {
    id: "concept-experience",
    labels: ["Experience"],
    type: "Experience",
    displayLabel: "Experience",
    properties: {
      description: "A prior experience associated with a student and available as supporting profile information.",
      dataProperties: "name: string; label: string",
    },
  },
];

const CONCEPT_EDGES: GraphEdge[] = [
  { id: "has-preference", source: "concept-student", target: "concept-preference", type: "hasPreference", properties: { description: "Connects a student to each ranked preference they have recorded." } },
  { id: "prefers-field", source: "concept-preference", target: "concept-role", type: "prefersField", properties: { description: "Identifies the role named by an interest preference." } },
  { id: "has-primary-interest", source: "concept-student", target: "concept-role", type: "hasPrimaryInterest", properties: { description: "Derived from a Rank 1 preference by SWRL in the ontology and by Cypher in the web application." } },
  { id: "is-recommended-for", source: "concept-student", target: "concept-role", type: "isRecommendedFor", properties: { description: "SWRL Rule 1 also recommends the Rank 1 role for the student. In the ontology, hasPrimaryInterest is a subproperty of this property." } },
  { id: "has-alternative-role", source: "concept-student", target: "concept-role", type: "hasAlternativeRole", properties: { description: "Derived from a Rank 2 preference by SWRL in the ontology and by Cypher in the web application." } },
  { id: "has-assigned-role", source: "concept-student", target: "concept-role", type: "hasAssignedRole", properties: { description: "Records the role assigned to a student. A rank of 3 or greater can trigger the incompatible assignment rule." } },
  { id: "team-has-member", source: "concept-team", target: "concept-student", type: "hasMember", properties: { description: "Connects a team to its members. The ontology also declares assignedTo as the inverse property." } },
  { id: "belongs-to-project", source: "concept-team", target: "concept-project", type: "belongsToProject", properties: { description: "Places a team under the project whose requirements are used for assessment." } },
  { id: "has-requirement", source: "concept-project", target: "concept-project-requirement", type: "hasRequirement", properties: { description: "Connects a project to its requirement group." } },
  { id: "has-required-role", source: "concept-project-requirement", target: "concept-required-role", type: "hasRequiredRole", properties: { description: "Lists the role requirement entries in a project requirement group." } },
  { id: "for-role", source: "concept-required-role", target: "concept-role", type: "forRole", properties: { description: "Identifies which role a required role entry refers to." } },
  { id: "has-skill", source: "concept-student", target: "concept-skill", type: "hasSkill", properties: { description: "Connects a student profile to a skill and its recorded proficiency." } },
  { id: "supports-role", source: "concept-skill", target: "concept-role", type: "supportsRole", properties: { description: "States which role a skill supports. This link can inform skill-based tie-breakers." } },
  { id: "has-experience", source: "concept-student", target: "concept-experience", type: "hasExperience", properties: { description: "Connects a student profile to a prior experience." } },
  { id: "needs-role", source: "concept-team", target: "concept-role", type: "needsRole", properties: { description: "Marks a role that is missing or under capacity for a team. The ontology example asserts selected needsRole facts, while Neo4j derives them from project requirements and primary-interest counts." } },
  { id: "suggested-for-team", source: "concept-student", target: "concept-team", type: "suggestedForTeam", properties: { description: "SWRL Rule 4 suggests an unassigned student for a team when the student's primary interest matches a role the team needs." } },
];

const NODE_COLORS: Record<string, { background: string; border: string }> = {
  Student: { background: "#475569", border: "#1e293b" },
  InterestPreference: { background: "#8b5cf6", border: "#5b21b6" },
  Role: { background: "#f59e0b", border: "#92400e" },
  Team: { background: "#10b981", border: "#047857" },
  Project: { background: "#334155", border: "#0f172a" },
  ProjectRequirement: { background: "#6366f1", border: "#4338ca" },
  RequiredRole: { background: "#a78bfa", border: "#6d28d9" },
  Skill: { background: "#0ea5e9", border: "#0369a1" },
  Experience: { background: "#14b8a6", border: "#0f766e" },
};

const CONCEPT_POSITIONS: Record<string, { x: number; y: number }> = {
  "concept-student": { x: -330, y: 0 },
  "concept-preference": { x: -90, y: -190 },
  "concept-role": { x: 180, y: -25 },
  "concept-team": { x: -90, y: 180 },
  "concept-project": { x: -350, y: 260 },
  "concept-project-requirement": { x: -90, y: 365 },
  "concept-required-role": { x: 180, y: 320 },
  "concept-skill": { x: -90, y: -390 },
  "concept-experience": { x: -350, y: -285 },
};

export function OntologyConceptView({ theme, onBackToData }: OntologyConceptViewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const networkRef = useRef<Network | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string>("concept-student");
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);

  const nodeLookup = useMemo(() => new Map(CONCEPT_NODES.map((node) => [node.id, node])), []);
  const selectedNode = selectedNodeId ? nodeLookup.get(selectedNodeId) : undefined;
  const selectedEdge = selectedEdgeId
    ? CONCEPT_EDGES.find((edge) => edge.id === selectedEdgeId)
    : undefined;

  useEffect(() => {
    if (!containerRef.current) return;
    networkRef.current?.destroy();

    const isDark = theme === "dark";
    const nodes = new DataSet<VisNode>(
      CONCEPT_NODES.map((node) => {
        const color = NODE_COLORS[node.type] || { background: "#64748b", border: "#334155" };
        return {
          id: node.id,
          label: node.displayLabel,
          title: `${node.type}\n${String(node.properties.description)}`,
          x: CONCEPT_POSITIONS[node.id].x,
          y: CONCEPT_POSITIONS[node.id].y,
          fixed: { x: true, y: true },
          shape: node.type === "Role" ? "diamond" : node.type === "ProjectRequirement" || node.type === "RequiredRole" ? "box" : "ellipse",
          color: {
            background: color.background,
            border: color.border,
            highlight: { background: color.background, border: isDark ? "#f8fafc" : "#0f172a" },
          },
          font: { color: "#ffffff", size: 13, face: "Inter, sans-serif", strokeWidth: 2, strokeColor: isDark ? "#0f172a" : "#334155" },
          borderWidth: 2,
          margin: { top: 12, right: 12, bottom: 12, left: 12 },
        };
      })
    );
    const edges = new DataSet<VisEdge>(
      CONCEPT_EDGES.map((edge) => ({
        id: edge.id,
        from: edge.source,
        to: edge.target,
        label: edge.type,
        title: String(edge.properties.description),
        arrows: { to: { enabled: true, scaleFactor: 0.75 } },
        color: { color: isDark ? "#94a3b8" : "#64748b", highlight: "#4f46e5" },
        width: 1.5,
        font: { color: isDark ? "#cbd5e1" : "#334155", size: 10, align: "middle", strokeWidth: 3, strokeColor: isDark ? "#0b1120" : "#ffffff", background: isDark ? "#0f172a" : "#ffffff" },
        smooth: { enabled: true, type: "continuous", roundness: 0.2 },
      }))
    );

    const network = new Network(
      containerRef.current,
      { nodes, edges },
      {
        autoResize: true,
        interaction: { hover: true, tooltipDelay: 100, dragNodes: true, dragView: true, zoomView: true },
        physics: { enabled: false },
        nodes: { shadow: { enabled: true, size: 8, x: 1, y: 2 } },
        edges: { selectionWidth: 2.5 },
      } as VisOptions
    );

    network.on("click", (params) => {
      if (params.nodes.length > 0) {
        setSelectedNodeId(String(params.nodes[0]));
        setSelectedEdgeId(null);
      } else if (params.edges.length > 0) {
        setSelectedNodeId("");
        setSelectedEdgeId(String(params.edges[0]));
      } else {
        setSelectedNodeId("");
        setSelectedEdgeId(null);
      }
    });
    networkRef.current = network;
    return () => {
      network.destroy();
      networkRef.current = null;
    };
  }, [theme]);

  return (
    <div className="graph-shell">
      <div className="graph-toolbar">
        <div>
          <div className="card-title">Ontology Concept Map</div>
          <p className="card-subtitle" style={{ margin: "3px 0 0" }}>
            Explore how domain concepts connect. Click a concept or relationship for its meaning.
          </p>
        </div>
        <div className="row-wrap" style={{ gap: 6 }}>
          <button type="button" className="btn btn-outline-ink btn-sm" onClick={onBackToData}>
            Data Graph
          </button>
          <button type="button" className="btn btn-primary btn-sm" aria-pressed="true">
            Ontology Concepts
          </button>
        </div>
      </div>

      <div className="graph-workspace">
        <aside className="graph-rail">
          <div className="rail-section-title">Concepts</div>
          <p style={{ fontSize: 12, lineHeight: 1.5, color: "var(--ink-muted)", marginTop: 2 }}>
            These nodes describe the ontology’s classes. They represent kinds of things, not individual students, teams, or projects.
          </p>
          <div className="stack" style={{ gap: 5 }}>
            {CONCEPT_NODES.map((node) => {
              const color = NODE_COLORS[node.type];
              return (
                <button
                  key={node.id}
                  type="button"
                  className={`btn btn-sm ${selectedNodeId === node.id ? "btn-secondary" : "btn-outline-ink"}`}
                  style={{ justifyContent: "flex-start", gap: 7 }}
                  onClick={() => {
                    setSelectedNodeId(node.id);
                    setSelectedEdgeId(null);
                    networkRef.current?.selectNodes([node.id]);
                    networkRef.current?.focus(node.id, { scale: 1.05, animation: { duration: 250, easingFunction: "easeInOutQuad" } });
                  }}
                >
                  <span className="layer-dot" style={{ backgroundColor: color.background }} />
                  {node.displayLabel}
                </button>
              );
            })}
          </div>
          <div style={{ borderTop: "1px solid var(--border)", paddingTop: 9, marginTop: 5 }}>
            <div className="rail-section-title">Key example</div>
            <p style={{ fontSize: 12, lineHeight: 1.5, color: "var(--ink-muted)", marginBottom: 0 }}>
              Skill connects to Student through <span className="mono">hasSkill</span> and to Role through <span className="mono">supportsRole</span>. This lets the system use a student’s skill evidence when considering a role.
            </p>
          </div>
        </aside>

        <div style={{ position: "relative", minHeight: 0, minWidth: 0, overflow: "hidden" }}>
          <div ref={containerRef} className="cyto-box" />
        </div>

        <aside className="graph-inspector">
          {selectedEdge ? (
            <div className="stack" style={{ gap: 10 }}>
              <div className="rail-section-title">Relationship</div>
              <h3 className="mono" style={{ fontSize: 14, margin: 0 }}>{selectedEdge.type}</h3>
              <p style={{ fontSize: 12.5, lineHeight: 1.55, margin: 0 }}>{String(selectedEdge.properties.description)}</p>
              <div style={{ padding: 9, border: "1px solid var(--border)", borderRadius: 6, background: "var(--bg-canvas)", fontSize: 12 }}>
                <div><strong>From</strong> {nodeLookup.get(selectedEdge.source)?.displayLabel}</div>
                <div style={{ marginTop: 4 }}><strong>To</strong> {nodeLookup.get(selectedEdge.target)?.displayLabel}</div>
              </div>
            </div>
          ) : selectedNode ? (
            <div className="stack" style={{ gap: 9 }}>
              <div className="rail-section-title">Ontology Class</div>
              <span className="badge badge-neutral" style={{ width: "fit-content" }}>{selectedNode.type}</span>
              <h3 style={{ fontSize: 16, margin: 0 }}>{selectedNode.displayLabel}</h3>
              <p style={{ fontSize: 12.5, lineHeight: 1.55, margin: 0 }}>{String(selectedNode.properties.description)}</p>
              <div>
                <div className="rail-section-title">Data properties</div>
                <div className="mono" style={{ fontSize: 11.5, lineHeight: 1.6 }}>{String(selectedNode.properties.dataProperties)}</div>
              </div>
              <div>
                <div className="rail-section-title">Relationships</div>
                <div className="stack" style={{ gap: 5 }}>
                  {CONCEPT_EDGES.filter((edge) => edge.source === selectedNode.id || edge.target === selectedNode.id).map((edge) => (
                    <button key={edge.id} type="button" className="btn btn-outline-ink btn-sm" style={{ justifyContent: "flex-start", whiteSpace: "normal", textAlign: "left" }} onClick={() => {
                      setSelectedNodeId("");
                      setSelectedEdgeId(edge.id);
                      networkRef.current?.selectEdges([edge.id]);
                    }}>
                      {edge.source === selectedNode.id ? "→" : "←"} {edge.type} {edge.source === selectedNode.id ? ` ${nodeLookup.get(edge.target)?.displayLabel}` : ` ${nodeLookup.get(edge.source)?.displayLabel}`}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div style={{ padding: "30px 8px", textAlign: "center", color: "var(--ink-muted)" }}>
              Click a concept or relationship to inspect it.
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
