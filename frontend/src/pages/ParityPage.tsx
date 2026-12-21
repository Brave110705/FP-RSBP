import { useEffect, useState } from "react";
import { CheckCircle2, Database, Download, RefreshCw, XCircle } from "lucide-react";
import { api } from "../api";
import type { ParityResult } from "../types";

interface ParityPageProps {
  onLoadSection6: () => Promise<void>;
}

export function ParityPage({ onLoadSection6 }: ParityPageProps) {
  const [data, setData] = useState<ParityResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await api.getParity());
    } catch (ex) {
      setError(ex instanceof Error ? ex.message : "Failed to run parity check");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="stack">
      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">OWL Ontology vs Live Neo4j Parity Check</h2>
            <p className="card-subtitle">
              Compares <span className="mono">parity/owl_expected.json</span> against live Neo4j
              reasoning results on the Section 6 dataset.
            </p>
          </div>
          <div className="row-wrap">
            <a className="btn btn-secondary btn-sm" href="/api/export/turtle" download>
              <Download size={14} />
              Export Graph as Turtle (.ttl)
            </a>
            <button
              type="button"
              className="btn btn-outline-ink btn-sm"
              onClick={() => void load()}
              disabled={loading}
            >
              <RefreshCw size={14} />
              Re-check
            </button>
          </div>
        </div>

        {data && (
          <div className="stack" style={{ gap: 12 }}>
            <div className="banner banner-info" style={{ flexDirection: "column" }}>
              <strong>{data.note}</strong>
              <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
                {data.knownDifferences.map((diff, i) => (
                  <li key={i}>{diff}</li>
                ))}
              </ul>
            </div>

            {!data.isSection6Loaded && (
              <div className="banner banner-error" style={{ justifyContent: "space-between" }}>
                <span>
                  The current database does not hold the Section 6 dataset, so Neo4j values below
                  may differ.
                </span>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={async () => {
                    await onLoadSection6();
                    await load();
                  }}
                >
                  <Database size={14} />
                  Load Section 6 &amp; Re-check
                </button>
              </div>
            )}

            <div className="row-wrap">
              <span className="badge badge-ok mono">
                Matches: {data.matchCount} / {data.totalCount}
              </span>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Entity</th>
                    <th>Rule / Category</th>
                    <th>OWL Expected</th>
                    <th>Neo4j Actual</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r, idx) => (
                    <tr key={idx}>
                      <td>
                        <strong>{r.entity}</strong>
                      </td>
                      <td className="mono">{r.category}</td>
                      <td className="mono">{r.owlExpected}</td>
                      <td className="mono">{r.neo4jActual}</td>
                      <td>
                        {r.match ? (
                          <span className="badge badge-ok">
                            <CheckCircle2 size={14} />
                            Match
                          </span>
                        ) : (
                          <span className="badge badge-clash">
                            <XCircle size={14} />
                            Mismatch
                          </span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {error && <div className="banner banner-error">{error}</div>}
      </div>
    </div>
  );
}
