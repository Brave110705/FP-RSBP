import { useState } from "react";
import { Code2, HelpCircle } from "lucide-react";
import type { TechnicalRule } from "../types";

interface ExplainExpanderProps {
  label?: string;
  items: string[];
  defaultOpen?: boolean;
  technicalRule?: TechnicalRule;
}

export function ExplainExpander({
  label = "Why?",
  items,
  defaultOpen = false,
  technicalRule,
}: ExplainExpanderProps) {
  const [open, setOpen] = useState(defaultOpen);
  const [showRule, setShowRule] = useState(false);

  const hasItems = items && items.length > 0;
  if (!hasItems && !technicalRule) return null;

  return (
    <div>
      <div className="expander-inline">
        {hasItems && (
          <button
            type="button"
            className={`btn btn-sm ${open ? "btn-secondary" : "btn-outline-ink"}`}
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
          >
            <HelpCircle size={12} />
            {label}
          </button>
        )}
        {technicalRule && (
          <button
            type="button"
            className={`btn btn-sm ${showRule ? "btn-primary" : "btn-outline-ink"}`}
            onClick={() => setShowRule((v) => !v)}
          >
            <Code2 size={12} />
            {showRule ? "Hide Rules" : "Rules"}
          </button>
        )}
      </div>

      {open && hasItems && (
        <div className="expander-panel">
          <ul style={{ margin: 0, paddingLeft: 16 }}>
            {items.map((text, idx) => (
              <li key={idx} style={{ marginBottom: 3 }}>
                {text}
              </li>
            ))}
          </ul>
        </div>
      )}

      {showRule && technicalRule && (
        <div className="tech-rule-box">
          <div style={{ fontSize: 11.5, fontWeight: 600, color: "#c7d2fe" }}>
            {technicalRule.title}
          </div>
          <div className="tech-rule-grid">
            <div className="tech-rule-pane">
              <div className="tech-rule-label" style={{ color: "#fbbf24" }}>
                OWL 2 / SWRL
              </div>
              <pre className="tech-rule-pre">{technicalRule.swrl}</pre>
            </div>
            <div className="tech-rule-pane">
              <div className="tech-rule-label" style={{ color: "#38bdf8" }}>
                Neo4j Cypher 5
              </div>
              <pre className="tech-rule-pre">{technicalRule.cypher}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
