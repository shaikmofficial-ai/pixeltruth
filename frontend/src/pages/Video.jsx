import { useEffect, useRef, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import ConfidenceGauge from "../components/ConfidenceGauge.jsx";
import { analyzeVideo, downloadVideoReport } from "../lib/api.js";

const stages = ["Extracting frames", "Detecting faces", "Running pretrained detector", "Generating model saliency"];
const imageSrc = (data) => `data:image/jpeg;base64,${data}`;

export default function Video() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(null);
  const [heatmap, setHeatmap] = useState(false);
  const [busy, setBusy] = useState(false);
  const [reportBusy, setReportBusy] = useState(false);
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const [previewError, setPreviewError] = useState(false);
  const input = useRef(null);
  const controller = useRef(null);
  const video = useRef(null);

  useEffect(() => {
    if (!file) { setPreview(""); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  useEffect(() => () => controller.current?.abort(), []);

  function choose(next) {
    if (!next || busy) return;
    setError(""); setResult(null); setSelected(null);
    setFile(null);
    setPreviewError(false);
    if (!/\.(mp4|mov|webm)$/i.test(next.name)) { setError("Choose an MP4, MOV or WebM video."); return; }
    if (!next.size || next.size > 50 * 1024 * 1024) { setError("Video must be nonempty and at most 50MB."); return; }
    setFile(next);
  }

  async function run() {
    if (!file || busy) return;
    const abort = new AbortController(); controller.current = abort;
    setBusy(true); setError(""); setResult(null); setSelected(null); setStage("Uploading video");
    try {
      const data = await analyzeVideo(file, { signal: abort.signal, onProgress: setStage });
      setResult(data); setSelected(data.frames[0] || null);
    } catch (err) {
      if (err.name !== "AbortError") setError(err.message);
    } finally {
      if (!abort.signal.aborted) setBusy(false);
    }
  }

  function select(frame) {
    setSelected(frame);
    if (video.current && Number.isFinite(video.current.duration)) video.current.currentTime = frame.timestamp;
  }

  async function report() {
    setReportBusy(true); setError("");
    try {
      const blob = await downloadVideoReport(result);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a"); link.href = url; link.download = "pixeltruth-video-report.pdf";
      document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
    } catch (err) { setError(err.message); }
    finally { setReportBusy(false); }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <div><p className="text-xs uppercase tracking-widest text-forensic-cyan">Video analysis</p><h1 className="mt-2 text-3xl font-bold">Inspect faces across a video</h1><p className="mt-2 text-sm text-forensic-muted">Pretrained face-image detector · up to 30 frames · 60 seconds · 50MB. The largest face in each frame is analyzed.</p></div>
      <div className="grid gap-6 md:grid-cols-2">
        <div className={`glass-panel rounded-2xl border p-6 ${dragging ? "border-forensic-cyan" : "border-forensic-border"}`}
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); choose(e.dataTransfer.files[0]); }}>
          <input ref={input} type="file" accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm" className="hidden" disabled={busy} onChange={(e) => { choose(e.target.files[0]); e.target.value = ""; }} />
          <p className="text-forensic-muted">Drop a video here, or select a file.</p>
          <button type="button" disabled={busy} className="mt-4 rounded-lg border border-forensic-cyan/40 px-4 py-2 text-forensic-cyan disabled:opacity-50" onClick={() => input.current.click()}>Choose video</button>
          {file && <p className="mt-4 break-all text-sm">{file.name} · {(file.size / 1024 / 1024).toFixed(1)} MB</p>}
          <button type="button" disabled={!file || busy} className="ml-3 rounded-lg bg-forensic-cyan px-4 py-2 font-semibold text-forensic-bg disabled:opacity-40" onClick={run}>{busy ? "Analyzing…" : "Analyze video"}</button>
        </div>
        {preview && <div><video ref={video} src={preview} controls preload="metadata" className="max-h-80 w-full rounded-2xl bg-black" onError={() => setPreviewError(true)} onLoadedMetadata={(e) => { if (e.currentTarget.duration > 60) setError("Video exceeds 60 seconds. Choose a shorter clip."); }} />{previewError && <p className="mt-2 text-xs text-forensic-amber">This browser cannot preview the video codec. You can still try backend analysis.</p>}</div>}
      </div>
      {error && <div role="alert" className="rounded-xl border border-forensic-red/40 p-4 text-forensic-red">{error}</div>}
      {busy && <div role="status" aria-live="polite" className="glass-panel rounded-2xl p-6"><p className="font-semibold text-forensic-cyan">{stage}</p><ol className="mt-3 flex flex-wrap gap-4 text-sm">{stages.map((name, index) => <li key={name} className={index <= stages.indexOf(stage) ? "text-forensic-cyan" : "text-forensic-muted"}>{index + 1}. {name}</li>)}</ol></div>}
      {result && <>
        <div className="glass-panel flex flex-wrap items-center gap-8 rounded-2xl p-6">
          {result.confidence_percent != null && <ConfidenceGauge percent={result.confidence_percent} verdict="AI score" />}
          <div className="min-w-0 flex-1"><h2 className="text-xl font-bold">{result.verdict}</h2><p className="mt-2 text-forensic-amber">{result.agreement === true ? "Models agree at 0.5" : result.agreement === false ? "Models disagree ? needs review" : "Agreement unavailable (one detector)"}</p><p className="mt-2 text-sm">{result.calibration_note}</p><p className="mt-2 text-sm text-forensic-muted">{result.faces_found} face-bearing frames / {result.sampled_frames} sampled frames</p>
            <p className="mt-2 break-all text-sm">{result.hf_detector.model_id} · {result.hf_detector.license} · not trained by us</p>
            {result.aggregate && <dl className="mt-4 grid grid-cols-2 gap-3 text-sm"><div>Mean AI score<dd>{(result.aggregate.mean * 100).toFixed(1)}%</dd></div><div>Maximum AI score<dd>{(result.aggregate.max * 100).toFixed(1)}%</dd></div><div>Frames at or above 0.5<dd>{(result.aggregate.fraction_above_threshold * 100).toFixed(1)}%</dd></div><div>Variance<dd>{result.aggregate.variance.toFixed(4)}</dd></div></dl>}
            <button disabled={reportBusy} className="mt-4 rounded-lg border border-forensic-cyan/40 px-4 py-2 text-forensic-cyan" onClick={report}>{reportBusy ? "Creating PDF…" : "Download video report"}</button>
          </div>
        </div>
        {result.temporal_signals && <section className="glass-panel rounded-2xl p-5"><h2>Temporal signals ? descriptive, uncalibrated</h2><p className="mt-2 text-sm">Score variance: {result.temporal_signals.score_variance.toFixed(4)} ? Face flicker: {result.temporal_signals.face_flicker?.toFixed(4) ?? "unavailable"} ? Flow inconsistency: {result.temporal_signals.flow_inconsistency_pixels?.toFixed(3) ?? "unavailable"} pixels</p><p className="mt-2 text-xs text-forensic-muted">{result.temporal_signals.interpretation} These do not change the ensemble probability.</p></section>}
        {result.warnings.map((warning) => <p key={warning} className="text-sm text-forensic-amber">{warning}</p>)}
        {result.status === "insufficient_data" && <p className="text-forensic-muted">At least five sampled frames with a detected face are required. Try a longer, clearer, face-centered clip.</p>}
        {result.status === "complete" && <>
          <section className="glass-panel rounded-2xl p-5"><h2 className="font-semibold">AI score timeline</h2><p className="mt-1 text-xs text-forensic-muted">Click a point to inspect its face crop. Threshold: 0.5.</p>
            <div className="mt-4 h-72"><ResponsiveContainer width="100%" height="100%"><LineChart data={result.frames} onClick={(state) => { if (state?.activePayload?.[0]) select(state.activePayload[0].payload); }} margin={{ top: 10, right: 20, left: 0, bottom: 15 }}>
              <CartesianGrid stroke="#334155" strokeDasharray="3 3" /><XAxis dataKey="timestamp" type="number" domain={[0, result.duration_seconds]} tickFormatter={(v) => `${v.toFixed(1)}s`} /><YAxis domain={[0, 1]} tickFormatter={(v) => `${v * 100}%`} />
              <Tooltip contentStyle={{ background: "#0b1220", border: "1px solid #334155" }} labelFormatter={(v) => `${Number(v).toFixed(2)} seconds`} formatter={(v) => `${(v * 100).toFixed(1)}%`} /><Legend /><ReferenceLine y={0.5} stroke="#fbbf24" strokeDasharray="5 5" /><Line dataKey="ai_probability" name="Ensemble" stroke="#22d3ee" strokeWidth={2} dot={{ r: 4 }} activeDot={{ r: 7 }} isAnimationActive={false} />{result.models_used.map((model, i) => <Line key={model.model_id} dataKey={(frame) => frame.model_scores?.[model.model_id]} name={model.model_id} stroke={["#a78bfa", "#34d399", "#fb923c", "#f472b6"][i % 4]} dot={false} isAnimationActive={false} />)}
            </LineChart></ResponsiveContainer></div>
            <label className="text-sm">Inspect frame <select className="ml-2 rounded bg-forensic-bg p-2" value={selected?.frame_index ?? ""} onChange={(e) => select(result.frames.find((f) => f.frame_index === Number(e.target.value)))}>{result.frames.map((f) => <option key={f.frame_index} value={f.frame_index}>{f.timestamp.toFixed(2)}s</option>)}</select></label>
            {selected && <figure className="mt-4 flex items-center gap-4"><img className="h-36 w-36 rounded-lg object-contain" src={imageSrc(selected.face_crop_base64)} alt={`Detected face at ${selected.timestamp.toFixed(2)} seconds`} /><figcaption className="text-sm">{selected.timestamp.toFixed(2)}s · AI score {(selected.ai_probability * 100).toFixed(1)}%<br />{selected.face_count > 1 ? "Multiple faces; largest selected" : "One face detected"}</figcaption></figure>}
          </section>
          <section className="glass-panel rounded-2xl p-5"><div className="flex flex-wrap justify-between gap-3"><h2 className="font-semibold">Top 5 suspicious frames</h2><label className="text-sm"><input type="checkbox" checked={heatmap} onChange={(e) => setHeatmap(e.target.checked)} /> Show model gradient saliency</label></div><p className="mt-2 text-xs text-forensic-muted">Actual input-gradient sensitivity from the first active detector (not the ensemble). This is not Grad-CAM and does not locate proven manipulation.</p>
            <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-5">{result.top_frames.map((frame) => <button className="rounded-lg border border-forensic-border p-2 text-left" key={frame.frame_index} onClick={() => select(frame)}><img className="aspect-square w-full rounded object-contain" alt={`Suspicious face at ${frame.timestamp.toFixed(2)} seconds`} src={heatmap && frame.heatmap_overlay_base64 ? `data:image/png;base64,${frame.heatmap_overlay_base64}` : imageSrc(frame.face_crop_base64)} /><p className="mt-2 text-sm">{frame.timestamp.toFixed(2)}s · {(frame.ai_probability * 100).toFixed(1)}%</p>{heatmap && !frame.heatmap_overlay_base64 && <p className="text-xs text-forensic-amber">Saliency unavailable; showing crop</p>}</button>)}</div>
          </section>
        </>}
      </>}
    </div>
  );
}
