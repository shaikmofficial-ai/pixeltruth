import { useCallback, useRef, useState } from "react";
import UploadZone from "../components/UploadZone.jsx";
import AnalyzingProgress from "../components/AnalyzingProgress.jsx";
import VerdictCard from "../components/VerdictCard.jsx";
import SignalBreakdown from "../components/SignalBreakdown.jsx";
import HeatmapViewer from "../components/HeatmapViewer.jsx";
import FrequencyPanel from "../components/FrequencyPanel.jsx";
import MetadataPanel from "../components/MetadataPanel.jsx";
import HistoryPanel from "../components/HistoryPanel.jsx";
import BatchGrid from "../components/BatchGrid.jsx";
import { analyzeBatch, analyzeImage, downloadReport } from "../lib/api.js";
import { useHistory } from "../hooks/useHistory.js";

export default function Home() {
  const [batchMode, setBatchMode] = useState(false);
  const [status, setStatus] = useState("idle"); // idle | analyzing | done | error
  const [error, setError] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [result, setResult] = useState(null);
  const [batchResults, setBatchResults] = useState(null);
  const [downloadingReport, setDownloadingReport] = useState(false);
  const [activeHistoryId, setActiveHistoryId] = useState(null);

  const abortRef = useRef(null);
  const { history, addEntry, clearHistory } = useHistory();

  const resetForNewUpload = useCallback(() => {
    setError(null);
    setResult(null);
    setBatchResults(null);
    setActiveHistoryId(null);
  }, []);

  const handleSingleFile = useCallback(
    async (file) => {
      resetForNewUpload();
      setPreviewUrl(URL.createObjectURL(file));
      setStatus("analyzing");

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const data = await analyzeImage(file, { signal: controller.signal });
        setResult(data);
        const entry = addEntry(data);
        setActiveHistoryId(entry.id);
        setStatus("done");
      } catch (err) {
        if (err.name === "AbortError") return;
        setError(err.message || "Analysis failed. Please try again.");
        setStatus("error");
      }
    },
    [addEntry, resetForNewUpload]
  );

  const handleBatchFiles = useCallback(
    async (files) => {
      resetForNewUpload();
      setPreviewUrl(null);
      setStatus("analyzing");

      try {
        const data = await analyzeBatch(files);
        setBatchResults(data);
        data.results.forEach((r) => addEntry(r));
        setStatus("done");
      } catch (err) {
        setError(err.message || "Batch analysis failed. Please try again.");
        setStatus("error");
      }
    },
    [addEntry, resetForNewUpload]
  );

  const handleFilesSelected = useCallback(
    (files) => {
      if (batchMode) {
        handleBatchFiles(files);
      } else {
        handleSingleFile(files[0]);
      }
    },
    [batchMode, handleBatchFiles, handleSingleFile]
  );

  const handleSelectHistoryEntry = useCallback((entry) => {
    setBatchResults(null);
    setResult(entry.result);
    setPreviewUrl(`data:image/jpeg;base64,${entry.result.thumbnail_base64}`);
    setActiveHistoryId(entry.id);
    setStatus("done");
    setError(null);
  }, []);

  const handleSelectBatchResult = useCallback((batchResult) => {
    setResult(batchResult);
    setPreviewUrl(`data:image/jpeg;base64,${batchResult.thumbnail_base64}`);
    setStatus("done");
  }, []);

  const handleDownloadReport = useCallback(async () => {
    if (!result) return;
    setDownloadingReport(true);
    try {
      const blob = await downloadReport({
        filename: result.filename,
        verdict: result.verdict,
        confidence_percent: result.confidence_percent,
        breakdown: result.breakdown,
        thumbnail_base64: result.thumbnail_base64,
        heatmap_overlay_base64: result.heatmap_overlay_base64,
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `pixeltruth-report-${result.filename}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message || "Could not generate report.");
    } finally {
      setDownloadingReport(false);
    }
  }, [result]);

  const handleReset = useCallback(() => {
    resetForNewUpload();
    setPreviewUrl(null);
    setStatus("idle");
  }, [resetForNewUpload]);

  const isAnalyzing = status === "analyzing";
  const showSingleResult = status === "done" && result && !batchResults;
  const showBatchResults = status === "done" && batchResults;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="animate-fadeIn">
          <p className="text-xs font-semibold uppercase tracking-widest text-forensic-cyan">
            Forensic Analyzer
          </p>
          <h1 className="mt-1 text-2xl font-extrabold text-forensic-text sm:text-3xl">
            Is it AI-Generated or Real?
          </h1>
          <p className="mt-1 text-sm text-forensic-muted">
            Upload an image to run a multi-signal forensic analysis.
          </p>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-forensic-border bg-forensic-panel px-4 py-2.5">
          <span className="text-sm font-medium text-forensic-text">Batch Mode</span>
          <button
            onClick={() => {
              setBatchMode((b) => !b);
              handleReset();
            }}
            className={`relative h-6 w-11 rounded-full transition-colors ${
              batchMode ? "bg-forensic-cyan" : "bg-forensic-border"
            }`}
            aria-pressed={batchMode}
          >
            <span
              className={`absolute top-0.5 h-5 w-5 rounded-full bg-white transition-transform ${
                batchMode ? "translate-x-5" : "translate-x-0.5"
              }`}
            />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1fr_280px]">
        <div className="space-y-6">
          {status === "idle" && (
            <UploadZone onFilesSelected={handleFilesSelected} multiple={batchMode} />
          )}

          {isAnalyzing && (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
              {previewUrl && !batchMode && (
                <div className="glass-panel animate-fadeIn overflow-hidden rounded-2xl">
                  <img src={previewUrl} alt="Preview" className="h-full w-full object-contain" />
                </div>
              )}
              <AnalyzingProgress />
            </div>
          )}

          {status === "error" && (
            <div className="glass-panel animate-fadeIn rounded-2xl border border-forensic-red/40 p-6 text-center">
              <p className="font-semibold text-forensic-red">Analysis failed</p>
              <p className="mt-1 text-sm text-forensic-muted">{error}</p>
              <button
                onClick={handleReset}
                className="mt-4 rounded-lg border border-forensic-cyan/40 bg-forensic-cyan/10 px-4 py-2 text-sm font-medium text-forensic-cyan hover:bg-forensic-cyan/20"
              >
                Try again
              </button>
            </div>
          )}

          {showBatchResults && (
            <div>
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-semibold uppercase tracking-wider text-forensic-cyan">
                  Batch Results ({batchResults.results.length})
                </h2>
                <button
                  onClick={handleReset}
                  className="text-xs font-medium text-forensic-muted hover:text-forensic-cyan"
                >
                  New batch
                </button>
              </div>
              <BatchGrid
                results={batchResults.results}
                errors={batchResults.errors}
                onSelect={handleSelectBatchResult}
              />
              {result && (
                <div className="mt-8 grid grid-cols-1 gap-6 sm:grid-cols-2">
                  <VerdictCard
                    result={result}
                    onDownloadReport={handleDownloadReport}
                    downloadingReport={downloadingReport}
                  />
                  <SignalBreakdown breakdown={result.breakdown} />
                  <HeatmapViewer
                    originalSrc={`data:image/jpeg;base64,${result.thumbnail_base64}`}
                    overlaySrc={`data:image/png;base64,${result.heatmap_overlay_base64}`}
                  />
                  <FrequencyPanel spectrumSrc={`data:image/png;base64,${result.fft_spectrum_base64}`} />
                  <div className="sm:col-span-2">
                    <MetadataPanel metadata={result.metadata} />
                  </div>
                </div>
              )}
            </div>
          )}

          {showSingleResult && (
            <div>
              <div className="mb-4 flex justify-end">
                <button
                  onClick={handleReset}
                  className="text-xs font-medium text-forensic-muted hover:text-forensic-cyan"
                >
                  Analyze another image
                </button>
              </div>
              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
                <VerdictCard
                  result={result}
                  onDownloadReport={handleDownloadReport}
                  downloadingReport={downloadingReport}
                />
                <SignalBreakdown breakdown={result.breakdown} />
                <HeatmapViewer
                  originalSrc={previewUrl || `data:image/jpeg;base64,${result.thumbnail_base64}`}
                  overlaySrc={`data:image/png;base64,${result.heatmap_overlay_base64}`}
                />
                <FrequencyPanel spectrumSrc={`data:image/png;base64,${result.fft_spectrum_base64}`} />
                <div className="sm:col-span-2">
                  <MetadataPanel metadata={result.metadata} />
                </div>
              </div>
            </div>
          )}
        </div>

        <aside className="lg:sticky lg:top-20 lg:self-start">
          <HistoryPanel
            history={history}
            onSelect={handleSelectHistoryEntry}
            onClear={clearHistory}
            activeId={activeHistoryId}
          />
        </aside>
      </div>
    </div>
  );
}
