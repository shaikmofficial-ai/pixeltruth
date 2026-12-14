// API client for the PixelTruth backend.
//
// In development, Vite's dev server proxies "/api/*" to the FastAPI
// backend (see vite.config.js), so we always call relative "/api" paths
// here and never hardcode a host/port. That also makes this work
// unmodified on Replit, where frontend and backend are exposed through
// different ports behind the same webview proxy.
const API_BASE = "/api";

async function parseErrorResponse(response) {
  try {
    const data = await response.json();
    return data.detail || data.message || response.statusText;
  } catch {
    return response.statusText || `Request failed (${response.status})`;
  }
}

export async function analyzeImage(file, { signal } = {}) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/analyze`, {
    method: "POST",
    body: formData,
    signal,
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  return response.json();
}

export async function analyzeBatch(files, { signal } = {}) {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));

  const response = await fetch(`${API_BASE}/analyze/batch`, {
    method: "POST",
    body: formData,
    signal,
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  return response.json();
}

export async function downloadReport(payload) {
  const response = await fetch(`${API_BASE}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(await parseErrorResponse(response));
  }
  return response.blob();
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  if (!response.ok) throw new Error("Backend unreachable");
  return response.json();
}

export async function getModelInfo() {
  const response = await fetch(`${API_BASE}/model-info`);
  if (!response.ok) throw new Error(await parseErrorResponse(response));
  return response.json();
}

export async function analyzeVideo(file, { signal, onProgress } = {}) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE}/analyze-video?stream=true`, { method: "POST", body: formData, signal });
  if (!response.ok) throw new Error(await parseErrorResponse(response));
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let result;
  const process = (line) => {
    if (!line.trim()) return;
    const event = JSON.parse(line);
    if (event.type === "progress") onProgress?.(event.stage);
    if (event.type === "error") throw new Error(event.detail);
    if (event.type === "result") result = event.result;
  };
  try {
    while (true) {
      const { done, value } = await reader.read();
      buffer += done ? decoder.decode() : decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop();
      lines.forEach(process);
      if (done) break;
    }
    process(buffer);
    if (!result) throw new Error("Analysis connection ended before a result arrived.");
    return result;
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export async function downloadVideoReport(result) {
  const response = await fetch(`${API_BASE}/report-video`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(result),
  });
  if (!response.ok) throw new Error(await parseErrorResponse(response));
  return response.blob();
}
