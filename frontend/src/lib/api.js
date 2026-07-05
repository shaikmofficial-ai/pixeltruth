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
