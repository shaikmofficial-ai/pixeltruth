import ConfidenceGauge from "./ConfidenceGauge.jsx";

function glowClass(verdict) {
  if (verdict.includes("AI")) return "shadow-glowRed border-forensic-red/30";
  if (verdict.includes("Authentic")) return "shadow-glowGreen border-forensic-green/30";
  return "shadow-glow border-forensic-amber/30";
}

export default function VerdictCard({ result, onDownloadReport, downloadingReport }) {
  return (
    <div
      className={`glass-panel animate-fadeIn flex flex-col items-center gap-5 rounded-2xl border p-6 text-center transition-shadow ${glowClass(
        result.verdict
      )}`}
    >
      <ConfidenceGauge percent={result.confidence_percent} verdict={result.verdict} />

      <div>
        <h2 className="text-xl font-bold text-forensic-text">{result.verdict}</h2>
        <p className="mt-1 text-xs text-forensic-muted">
          Analyzed {new Date(result.analyzed_at).toLocaleString()}
        </p>
      </div>

      <button
        onClick={onDownloadReport}
        disabled={downloadingReport}
        className="flex items-center gap-2 rounded-lg border border-forensic-cyan/40 bg-forensic-cyan/10 px-4 py-2 text-sm font-medium text-forensic-cyan transition-colors hover:bg-forensic-cyan/20 disabled:opacity-50"
      >
        {downloadingReport ? (
          <>
            <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
            </svg>
            Generating PDF...
          </>
        ) : (
          <>
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 3v12m0 0l-4-4m4 4l4-4M4 19h16" />
            </svg>
            Download Forensic Report (PDF)
          </>
        )}
      </button>
    </div>
  );
}
