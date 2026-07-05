import { useEffect, useState } from "react";

const STEPS = [
  "Running deep model...",
  "Checking frequency patterns...",
  "Reading metadata...",
  "Generating report...",
];

// Purely cosmetic staged progress indicator shown while the /analyze
// request is in flight. The backend does the real work in one request;
// this component just cycles through steps to communicate what's
// happening under the hood.
export default function AnalyzingProgress() {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setStepIndex((prev) => Math.min(prev + 1, STEPS.length - 1));
    }, 900);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="glass-panel animate-fadeIn rounded-2xl p-6">
      <div className="mb-5 flex items-center gap-3">
        <span className="relative flex h-3 w-3">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-forensic-cyan opacity-60" />
          <span className="relative inline-flex h-3 w-3 rounded-full bg-forensic-cyan" />
        </span>
        <p className="text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
          Analyzing image
        </p>
      </div>

      <ul className="space-y-3">
        {STEPS.map((step, i) => {
          const state = i < stepIndex ? "done" : i === stepIndex ? "active" : "pending";
          return (
            <li key={step} className="flex items-center gap-3 text-sm">
              <span
                className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-[10px] transition-colors ${
                  state === "done"
                    ? "border-forensic-green bg-forensic-green/10 text-forensic-green"
                    : state === "active"
                    ? "border-forensic-cyan bg-forensic-cyan/10 text-forensic-cyan"
                    : "border-forensic-border text-forensic-muted"
                }`}
              >
                {state === "done" ? "✓" : i + 1}
              </span>
              <span
                className={
                  state === "pending" ? "text-forensic-muted" : "text-forensic-text"
                }
              >
                {step}
              </span>
              {state === "active" && (
                <span className="ml-auto flex gap-1">
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-forensic-cyan [animation-delay:-0.3s]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-forensic-cyan [animation-delay:-0.15s]" />
                  <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-forensic-cyan" />
                </span>
              )}
            </li>
          );
        })}
      </ul>

      <div className="mt-6 space-y-2">
        <div className="skeleton h-3 w-full rounded" />
        <div className="skeleton h-3 w-5/6 rounded" />
        <div className="skeleton h-3 w-3/4 rounded" />
      </div>
    </div>
  );
}
