import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { checkHealth } from "../lib/api.js";

export default function DetectorStatus() {
  const [error, setError] = useState("");
  const { pathname } = useLocation();
  useEffect(() => {
    let live = true;
    const refresh = () => checkHealth().then((data) => { if (live) setError(data.hf_detector?.active ? "" : `Detector unavailable: ${data.hf_detector?.error || "model not loaded"}`); }).catch(() => { if (live) setError("Backend unavailable. Analysis cannot run."); });
    refresh(); const timer = setInterval(refresh, 30000);
    return () => { live = false; clearInterval(timer); };
  }, [pathname]);
  return error ? <div role="alert" className="mx-auto mt-4 max-w-6xl rounded-lg border border-forensic-red/40 p-4 text-sm text-forensic-red">{error}</div> : null;
}
