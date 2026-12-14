import { useState } from "react";

export default function HeatmapViewer({ originalSrc, overlaySrc }) {
  const [mode, setMode] = useState("slider"); // "original" | "heatmap" | "slider"
  const [sliderValue, setSliderValue] = useState(50);

  if (!overlaySrc || overlaySrc.endsWith("base64,")) {
    return <div className="glass-panel rounded-2xl p-5"><h3 className="font-semibold">Model gradient saliency</h3><p className="mt-3 text-sm text-forensic-muted">Saliency unavailable. No substitute heatmap was generated.</p></div>;
  }

  return (
    <div className="glass-panel rounded-2xl p-5">
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
          Model gradient saliency
        </h3>
        <div className="flex gap-1 rounded-lg border border-forensic-border bg-forensic-panel2 p-1">
          {[
            { key: "original", label: "Original" },
            { key: "slider", label: "Slider" },
            { key: "heatmap", label: "Heatmap" },
          ].map((opt) => (
            <button
              key={opt.key}
              onClick={() => setMode(opt.key)}
              className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                mode === opt.key
                  ? "bg-forensic-cyan/15 text-forensic-cyan"
                  : "text-forensic-muted hover:text-forensic-text"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div className="relative aspect-square w-full overflow-hidden rounded-xl border border-forensic-border bg-black/40">
        {mode === "original" && (
          <img src={originalSrc} alt="Original upload" className="h-full w-full object-contain" />
        )}
        {mode === "heatmap" && (
          <img src={overlaySrc} alt="Heatmap overlay" className="h-full w-full object-contain" />
        )}
        {mode === "slider" && (
          <div className="relative h-full w-full">
            <img src={originalSrc} alt="Original upload" className="absolute inset-0 h-full w-full object-contain" />
            <div
              className="absolute inset-0 overflow-hidden"
              style={{ clipPath: `inset(0 ${100 - sliderValue}% 0 0)` }}
            >
              <img src={overlaySrc} alt="Heatmap overlay" className="h-full w-full object-contain" />
            </div>
            <div
              className="pointer-events-none absolute inset-y-0 w-px bg-forensic-cyan shadow-glow"
              style={{ left: `${sliderValue}%` }}
            />
          </div>
        )}
      </div>

      {mode === "slider" && (
        <input
          type="range"
          min={0}
          max={100}
          value={sliderValue}
          onChange={(e) => setSliderValue(Number(e.target.value))}
          className="mt-4 w-full accent-forensic-cyan"
        />
      )}

      <p className="mt-3 text-xs leading-relaxed text-forensic-muted">
        Warmer regions show greater input-gradient sensitivity of the pretrained
        detector's AI score. This is not Grad-CAM and does not establish where
        manipulation occurred.
      </p>
    </div>
  );
}
