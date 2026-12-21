import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";

interface ExplainExpanderProps {
  label?: string;
  items: string[];
  defaultOpen?: boolean;
}

export function ExplainExpander({
  label = "Explain reasoning",
  items,
  defaultOpen = false,
}: ExplainExpanderProps) {
  const [open, setOpen] = useState(defaultOpen);
  if (!items || items.length === 0) return null;

  return (
    <div className="expander">
      <button
        type="button"
        className="expander-btn"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        <span>{label}</span>
        {open ? <ChevronDown size={15} /> : <ChevronRight size={15} />}
      </button>
      {open && (
        <div className="expander-body">
          <ul style={{ margin: 0, paddingLeft: 18 }}>
            {items.map((text, idx) => (
              <li key={idx} style={{ marginBottom: 4 }}>
                {text}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
