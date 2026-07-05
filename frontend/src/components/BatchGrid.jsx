function badgeClass(verdict) {
  if (verdict.includes("AI")) return "bg-forensic-red/15 text-forensic-red border-forensic-red/30";
  if (verdict.includes("Authentic")) return "bg-forensic-green/15 text-forensic-green border-forensic-green/30";
  return "bg-forensic-amber/15 text-forensic-amber border-forensic-amber/30";
}

export default function BatchGrid({ results, errors, onSelect }) {
  return (
    <div className="animate-fadeIn">
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        {results.map((result) => (
          <button
            key={result.filename + result.analyzed_at}
            onClick={() => onSelect(result)}
            className="glass-panel group flex flex-col overflow-hidden rounded-xl border border-forensic-border/70 text-left transition-all hover:border-forensic-cyan/40 hover:shadow-glow"
          >
            <div className="relative aspect-square overflow-hidden bg-black/40">
              <img
                src={`data:image/jpeg;base64,${result.thumbnail_base64}`}
                alt={result.filename}
                className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
              />
              <span
                className={`absolute right-2 top-2 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${badgeClass(
                  result.verdict
                )}`}
              >
                {result.confidence_percent}%
              </span>
            </div>
            <div className="p-2.5">
              <p className="truncate text-xs font-medium text-forensic-text">{result.filename}</p>
              <p className="mt-0.5 truncate text-[11px] text-forensic-muted">{result.verdict}</p>
            </div>
          </button>
        ))}
      </div>

      {errors && errors.length > 0 && (
        <div className="mt-4 space-y-1 rounded-xl border border-forensic-red/30 bg-forensic-red/5 p-3">
          <p className="text-xs font-semibold text-forensic-red">
            {errors.length} file(s) failed to analyze
          </p>
          {errors.map((err) => (
            <p key={err.filename} className="text-[11px] text-forensic-muted">
              {err.filename}: {err.error}
            </p>
          ))}
        </div>
      )}
    </div>
  );
}
