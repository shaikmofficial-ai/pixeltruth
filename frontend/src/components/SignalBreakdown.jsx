import { useState } from "react";

function verdictColor(verdict) {
  if (verdict.includes("AI")) return "text-forensic-red border-forensic-red/40 bg-forensic-red/10";
  if (verdict.includes("Authentic")) return "text-forensic-green border-forensic-green/40 bg-forensic-green/10";
  return "text-forensic-amber border-forensic-amber/40 bg-forensic-amber/10";
}

export default function SignalBreakdown({ breakdown }) {
  const [expanded, setExpanded] = useState(true);

  return (
    <div className="glass-panel rounded-2xl p-5">
      <button
        onClick={() => setExpanded((e) => !e)}
        className="flex w-full items-center justify-between text-left"
      >
        <h3 className="text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
          Why we think this
        </h3>
        <svg
          className={`h-4 w-4 text-forensic-muted transition-transform ${expanded ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          strokeWidth={2}
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {expanded && (
        <div className="mt-4 space-y-4 animate-fadeIn">
          {breakdown.map((signal) => (
            <div
              key={signal.name}
              className="rounded-xl border border-forensic-border/70 bg-forensic-panel2/60 p-4"
            >
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                <p className="text-sm font-semibold text-forensic-text">{signal.label}</p>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${verdictColor(
                    signal.verdict
                  )}`}
                >
                  {signal.verdict}
                </span>
              </div>

              <div className="mb-2 h-1.5 w-full overflow-hidden rounded-full bg-forensic-border/60">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-forensic-green via-forensic-amber to-forensic-red transition-all duration-700"
                  style={{ width: `${Math.round(signal.ai_probability * 100)}%` }}
                />
              </div>

              <div className="flex items-center justify-between text-xs text-forensic-muted">
                <span>{Math.round(signal.ai_probability * 100)}% AI-leaning</span>
                <span>Weight: {Math.round(signal.weight * 100)}%</span>
              </div>

              <p className="mt-2 text-xs leading-relaxed text-forensic-muted">
                {signal.details}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
