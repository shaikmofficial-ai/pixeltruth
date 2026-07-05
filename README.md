# PixelTruth

A forensic-style AI image detector. Upload a photo and PixelTruth combines
three independent signals — a deep-learning classifier, frequency-domain
(FFT) artifact analysis, and metadata/EXIF inspection — into one weighted
verdict, with an explainability heatmap and a downloadable PDF forensic
report.

## Stack

- **Backend:** Python + FastAPI, Pillow/NumPy/OpenCV for image processing,
  `exifread` for metadata, HuggingFace `transformers` for the deep model,
  `reportlab` for PDF generation.
- **Frontend:** React + Vite + Tailwind CSS, dark "forensic lab" theme.

## Project layout

```
ai-image/
├── backend/
│   └── app/
│       ├── main.py            # FastAPI app entrypoint
│       ├── config.py          # env-driven settings
│       ├── schemas.py         # Pydantic response models
│       ├── routers/analyze.py # /api/analyze, /api/analyze/batch, /api/report
│       └── services/          # deep_model, frequency, metadata, heatmap,
│                               # scoring, pdf_report, analyzer (orchestrator)
├── frontend/
│   └── src/
│       ├── pages/              # Home (analyzer), About
│       ├── components/         # UploadZone, ConfidenceGauge, VerdictCard,
│       │                       # SignalBreakdown, HeatmapViewer, etc.
│       ├── hooks/useHistory.js # localStorage-backed session history
│       └── lib/api.js          # fetch client for the backend
├── run.sh          # combined install + build + start script
├── .replit / replit.nix
```

## Running locally (two terminals)

**Backend:**

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m app.main            # serves on http://0.0.0.0:8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev                   # serves on http://0.0.0.0:5173, proxies /api to :8000
```

Open the frontend URL in your browser. The Vite dev server proxies all
`/api/*` requests to the FastAPI backend (see `frontend/vite.config.js`), so
you never need to hardcode a backend host/port in the frontend code.

## Running on Replit

Replit's webview only reliably exposes a single port, so this repo is
configured to run everything through one process:

```bash
bash run.sh
```

This script:
1. Installs backend Python dependencies (`pip install -r backend/requirements.txt`).
2. Installs frontend dependencies and runs `npm run build`, producing
   `frontend/dist`.
3. Starts `uvicorn` bound to `0.0.0.0:$PORT` (defaults to 8000). FastAPI
   detects `frontend/dist` and serves the built React app for all
   non-`/api` routes, while `/api/*` continues to serve the JSON API.

The `.replit` file points Replit's "Run" button at `bash run.sh` and maps
the internal port to the externally exposed port automatically.

> First boot will be slower than usual: the deep-learning model
> (`transformers` + `torch`) and its weights need to download once. If the
> download fails (e.g. restricted network), the backend automatically falls
> back to a lightweight heuristic deep-signal so the rest of the pipeline
> (FFT, metadata, heatmap, scoring, PDF) keeps working end-to-end.

## API

All endpoints are served under `/api`.

| Method | Path                | Description                                      |
|--------|---------------------|---------------------------------------------------|
| GET    | `/api/health`       | Health check + whether the deep model loaded      |
| POST   | `/api/analyze`       | multipart `file` -> full analysis JSON            |
| POST   | `/api/analyze/batch` | multipart `files[]` -> `{results, errors}`        |
| POST   | `/api/report`        | JSON body -> PDF forensic report (binary)         |

`/api/analyze` response shape (abridged):

```json
{
  "filename": "photo.jpg",
  "verdict": "Likely AI-Generated",
  "final_ai_probability": 0.79,
  "confidence_percent": 79.0,
  "breakdown": [
    { "name": "deep_model", "label": "Deep Learning Model", "ai_probability": 0.82, "weight": 0.55, "verdict": "Likely AI-Generated", "details": "..." },
    { "name": "frequency", "label": "Frequency Domain (FFT)", "ai_probability": 0.65, "weight": 0.25, "verdict": "Uncertain — Needs Review", "details": "..." },
    { "name": "metadata", "label": "Metadata / EXIF", "ai_probability": 0.90, "weight": 0.20, "verdict": "Likely AI-Generated", "details": "..." }
  ],
  "metadata": { "has_camera_model": false, "has_gps": false, "has_timestamp": false, "...": "..." },
  "thumbnail_base64": "...",
  "heatmap_overlay_base64": "...",
  "fft_spectrum_base64": "...",
  "analyzed_at": "2026-07-05T12:00:00+00:00"
}
```

## Notes on the detector

This is a demonstration/portfolio-grade forensic tool, not a
production-grade or legally-admissible detector. See the in-app **About**
page for a plain-language explanation of each signal and its limitations.
