import { useCallback, useEffect, useState } from "react";

const STORAGE_KEY = "pixeltruth_history_v1";
const MAX_ENTRIES = 30;

function readHistory() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeHistory(entries) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries));
  } catch {
    // localStorage may be unavailable (private mode / quota) -- fail silently,
    // history is a convenience feature, not critical path.
  }
}

// Manages the session history panel, persisted to localStorage so it
// survives page refreshes but stays scoped to this browser.
export function useHistory() {
  const [history, setHistory] = useState(readHistory);

  useEffect(() => {
    writeHistory(history);
  }, [history]);

  const addEntry = useCallback((result) => {
    const entry = {
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`,
      filename: result.filename,
      verdict: result.verdict,
      confidencePercent: result.confidence_percent,
      thumbnailBase64: result.thumbnail_base64,
      analyzedAt: result.analyzed_at,
      result,
    };
    setHistory((prev) => [entry, ...prev].slice(0, MAX_ENTRIES));
    return entry;
  }, []);

  const clearHistory = useCallback(() => setHistory([]), []);

  const removeEntry = useCallback((id) => {
    setHistory((prev) => prev.filter((e) => e.id !== id));
  }, []);

  return { history, addEntry, clearHistory, removeEntry };
}
