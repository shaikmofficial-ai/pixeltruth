import { useEffect, useState } from "react";

// Maps 0-100 (AI probability) to a red -> amber -> green color ramp, but
// inverted logically: high AI% = red, low AI% (i.e. real) = green.
function colorForPercent(percent) {
  if (percent >= 65) return { ring: "#f43f5e", glow: "shadow-glowRed", label: "text-forensic-red" };
  if (percent <= 35) return { ring: "#34d399", glow: "shadow-glowGreen", label: "text-forensic-green" };
  return { ring: "#fbbf24", glow: "shadow-glow", label: "text-forensic-amber" };
}

export default function ConfidenceGauge({ percent, verdict, size = 220 }) {
  const [animatedPercent, setAnimatedPercent] = useState(0);

  useEffect(() => {
    setAnimatedPercent(0);
    const timeout = setTimeout(() => setAnimatedPercent(percent), 80);
    return () => clearTimeout(timeout);
  }, [percent]);

  const { ring, glow, label } = colorForPercent(percent);
  const radius = size / 2 - 14;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - animatedPercent / 100);

  return (
    <div className={`relative flex flex-col items-center justify-center rounded-full ${glow}`} style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#1e293b"
          strokeWidth={14}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={ring}
          strokeWidth={14}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 1.1s cubic-bezier(0.22, 1, 0.36, 1), stroke 0.6s ease" }}
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="text-4xl font-extrabold tabular-nums text-forensic-text">
          {Math.round(animatedPercent)}
          <span className="text-xl">%</span>
        </span>
        <span className="mt-1 text-[11px] font-medium uppercase tracking-wider text-forensic-muted">
          AI Probability
        </span>
        <span className={`mt-2 text-xs font-semibold ${label}`}>{verdict}</span>
      </div>
    </div>
  );
}
