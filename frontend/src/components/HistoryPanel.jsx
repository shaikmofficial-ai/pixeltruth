function badgeClass(verdict) {
  if (verdict.includes("AI")) return "bg-forensic-red/15 text-forensic-red border-forensic-red/30";
  if (verdict.includes("Authentic")) return "bg-forensic-green/15 text-forensic-green border-forensic-green/30";
  return "bg-forensic-amber/15 text-forensic-amber border-forensic-amber/30";
}

export default function HistoryPanel({ history, onSelect, onClear, activeId }) {
  return (
    <div className="glass-panel flex h-full flex-col rounded-2xl p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
          History
        </h3>
        {history.length > 0 && (
          <button
            onClick={onClear}
            className="text-xs text-forensic-muted transition-colors hover:text-forensic-red"
          >
            Clear
          </button>
        )}
      </div>

      {history.length === 0 ? (
        <p className="text-xs text-forensic-muted">
          Analyzed images from this session will appear here.
        </p>
      ) : (
        <div className="flex flex-col gap-2 overflow-y-auto pr-1" style={{ maxHeight: "70vh" }}>
          {history.map((entry) => (
            <button
              key={entry.id}
              onClick={() => onSelect(entry)}
              className={`flex items-center gap-3 rounded-xl border p-2 text-left transition-colors ${
                activeId === entry.id
                  ? "border-forensic-cyan/50 bg-forensic-cyan/5"
                  : "border-forensic-border/70 hover:border-forensic-cyan/30 hover:bg-white/[0.03]"
              }`}
            >
              <img
                src={`data:image/jpeg;base64,${entry.thumbnailBase64}`}
                alt={entry.filename}
                className="h-11 w-11 shrink-0 rounded-lg object-cover"
              />
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-forensic-text">{entry.filename}</p>
                <span
                  className={`mt-1 inline-block rounded-full border px-2 py-0.5 text-[10px] font-medium ${badgeClass(
                    entry.verdict
                  )}`}
                >
                  {entry.confidencePercent}% AI
                </span>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
