function Badge({ ok, label }) {
  return (
    <div
      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium ${
        ok
          ? "border-forensic-green/40 bg-forensic-green/10 text-forensic-green"
          : "border-forensic-red/40 bg-forensic-red/10 text-forensic-red"
      }`}
    >
      <span>{ok ? "✓" : "✕"}</span>
      {label}
    </div>
  );
}

export default function MetadataPanel({ metadata }) {
  return (
    <div className="glass-panel rounded-2xl p-5">
      <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
        Metadata / EXIF
      </h3>
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
        <Badge ok={metadata.has_camera_model} label="Camera Model" />
        <Badge ok={metadata.has_gps} label="GPS Data" />
        <Badge ok={metadata.has_timestamp} label="Timestamp" />
      </div>
      {(metadata.camera_make || metadata.camera_model) && (
        <p className="mt-3 text-xs text-forensic-muted">
          Detected device:{" "}
          <span className="text-forensic-text">
            {metadata.camera_make} {metadata.camera_model}
          </span>
        </p>
      )}
    </div>
  );
}
