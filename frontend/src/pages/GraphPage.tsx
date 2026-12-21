import { useEffect, useRef, useState } from "react";
import cytoscape from "cytoscape";
import { RefreshCw } from "lucide-react";
import { api } from "../api";
import type { GraphData, GraphNode, StudentRec, TeamAssessment } from "../types";

interface GraphPageProps {
  teams: TeamAssessment[];
  students: StudentRec[];
  selectedProject: string;
}

export function GraphPage({ teams, students, selectedProject }: GraphPageProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<cytoscape.Core | null>(null);

  const [teamFilter, setTeamFilter] = useState("");
  const [studentFilter, setStudentFilter] = useState("");
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadGraph = async (pFilter: string, tFilter: string, sFilter: string) => {
    setLoading(true);
    setError(null);
    setSelectedNode(null);
    try {
      const data = await api.getGraph({
        projectName: !tFilter && !sFilter ? pFilter || undefined : undefined,
        teamName: tFilter || undefined,
        studentID: sFilter || undefined,
      });
      setGraphData(data);
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to load Neo4j graph");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadGraph(selectedProject, teamFilter, studentFilter);
  }, [selectedProject, teamFilter, studentFilter]);

  useEffect(() => {
    if (!containerRef.current || !graphData) return;

    if (cyRef.current) {
      cyRef.current.destroy();
      cyRef.current = null;
    }

    const elements = [
      ...graphData.nodes.map((n) => ({
        data: {
          id: n.id,
          label: n.displayLabel,
          nodeType: n.type,
          raw: n,
        },
      })),
      ...graphData.edges.map((e) => ({
        data: {
          id: e.id,
          source: e.source,
          target: e.target,
          label: e.type,
        },
      })),
    ];

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            color: "#100C0D",
            "background-color": "#E3DCD2",
            "border-width": 2,
            "border-color": "#100C0D",
            "font-family": "DM Sans, sans-serif",
            "font-size": 11,
            "font-weight": 600,
            "text-valign": "center",
            "text-halign": "center",
            width: 44,
            height: 44,
            "text-wrap": "wrap",
            "text-max-width": "72px",
          },
        },
        {
          selector: 'node[nodeType = "Student"]',
          style: {
            "background-color": "#E3DCD2",
            "border-color": "#CC8B65",
            "border-width": 3,
            shape: "ellipse",
          },
        },
        {
          selector: 'node[nodeType = "Team"]',
          style: {
            "background-color": "#CC8B65",
            color: "#100C0D",
            shape: "round-rectangle",
            width: 68,
            height: 36,
          },
        },
        {
          selector: 'node[nodeType = "Role"]',
          style: {
            "background-color": "#100C0D",
            color: "#E3DCD2",
            "border-color": "#CC8B65",
            shape: "diamond",
            width: 52,
            height: 52,
          },
        },
        {
          selector: 'node[nodeType = "Project"]',
          style: {
            "background-color": "#CC8B65",
            "border-color": "#E3DCD2",
            "border-width": 3,
            shape: "hexagon",
            width: 58,
            height: 58,
          },
        },
        {
          selector: 'node[nodeType = "InterestPreference"]',
          style: {
            "background-color": "rgba(227, 220, 210, 0.72)",
            shape: "tag",
            width: 34,
            height: 26,
            "font-size": 9,
          },
        },
        {
          selector: 'node[nodeType = "Skill"], node[nodeType = "Experience"]',
          style: {
            "background-color": "rgba(204, 139, 101, 0.68)",
            shape: "round-tag",
            width: 40,
            height: 26,
            "font-size": 9,
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": "rgba(227, 220, 210, 0.45)",
            "target-arrow-color": "rgba(227, 220, 210, 0.65)",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(label)",
            "font-size": 8,
            color: "#E3DCD2",
            "text-background-color": "#013328",
            "text-background-opacity": 0.85,
            "text-background-padding": "2px",
          },
        },
        {
          selector: ":selected",
          style: {
            "border-width": 4,
            "border-color": "#E3DCD2",
          },
        },
      ],
      layout: {
        name: "cose",
        animate: false,
        nodeRepulsion: () => 8500,
        idealEdgeLength: () => 110,
        padding: 24,
      },
    });

    cy.on("tap", "node", (evt) => {
      const raw = evt.target.data("raw") as GraphNode;
      setSelectedNode(raw);
    });

    cyRef.current = cy;
    return () => {
      cy.destroy();
      cyRef.current = null;
    };
  }, [graphData]);

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Live Neo4j Knowledge Graph Explorer</h2>
            <p className="card-subtitle">
              Click any node to inspect its live Neo4j properties. Filter by Project, Team, or Student.
            </p>
          </div>
          <div className="row-wrap">
            <select
              value={teamFilter}
              onChange={(e) => {
                setTeamFilter(e.target.value);
                setStudentFilter("");
              }}
            >
              <option value="">
                {selectedProject ? `Project: ${selectedProject}` : "All Teams"}
              </option>
              {teams.map((t) => (
                <option key={t.teamName} value={t.teamName}>
                  Team: {t.teamName}
                </option>
              ))}
            </select>
            <select
              value={studentFilter}
              onChange={(e) => {
                setStudentFilter(e.target.value);
                setTeamFilter("");
              }}
            >
              <option value="">All Students</option>
              {students.map((s) => (
                <option key={s.studentID} value={s.studentID}>
                  {s.studentID} — {s.studentName}
                </option>
              ))}
            </select>
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              onClick={() => void loadGraph(selectedProject, teamFilter, studentFilter)}
              disabled={loading}
            >
              <RefreshCw size={13} />
              Refresh
            </button>
          </div>
        </div>

        <div className="row-wrap" style={{ marginBottom: 12, fontSize: 12.5 }}>
          <span className="badge badge-ok">Student (Circle)</span>
          <span className="badge badge-clash">Team (Rectangle)</span>
          <span className="badge badge-incompatible">Role (Diamond)</span>
          <span className="badge badge-missing">Project (Hexagon)</span>
          <span className="badge badge-neutral">Preference / Skill / Experience</span>
        </div>

        {error && <div className="banner banner-error">{error}</div>}
        {loading && <p className="card-subtitle">Loading graph from Neo4j...</p>}

        <div ref={containerRef} className="cyto-box" />
      </div>

      {selectedNode && (
        <div className="card">
          <h3 className="card-title">
            Selected Node: {selectedNode.displayLabel}{" "}
            <span className="mono badge badge-neutral">{selectedNode.labels.join(", ")}</span>
          </h3>
          <pre
            className="mono"
            style={{
              marginTop: 10,
              padding: 12,
              borderRadius: 8,
              backgroundColor: "rgba(1, 51, 40, 0.06)",
              overflowX: "auto",
              fontSize: 12.5,
            }}
          >
            {JSON.stringify(selectedNode.properties, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
