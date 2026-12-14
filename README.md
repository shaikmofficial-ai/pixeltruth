# PixelTruth: configurable pretrained detector ensemble

The detectors were **not trained by us**. Modern fully generated videos, including Veo/Sora, may still be missed. A low score or model agreement does not prove authenticity. No new accuracy numbers are claimed.

## Configure detectors

From backend, set `HF_DETECTORS_CONFIG=detectors.example.json`, or set `HF_DETECTORS` to a JSON list with the same objects. Each object has model_id, license, enabled, weight (>0), scope (face/full_frame), and optional revision (pin a commit for reproducibility). Restart after changes. Each model has its own processor and config label mapping; all licenses, mappings and processors are logged. Disabled models do not download. Default configuration retains only the existing model; no candidate is silently substituted or enabled.

Candidate registry (all RGB 224x224; rounded inference weight bytes):

| Model | License | Labels | Weights |
| --- | --- | --- | --- |
| prithivMLmods/Deep-Fake-Detector-v2-Model | Apache-2.0 | Realism/Deepfake | 343.2 MB |
| Ateeqq/ai-vs-human-image-detector | Apache-2.0 | ai/hum | 371.6 MB |
| Organika/sdxl-detector | CC-BY-NC-3.0, noncommercial | artificial/human | 347.5 MB |
| dima806/ai_vs_real_image_detection | Apache-2.0 | REAL/FAKE | 343.2 MB |

Metadata was verified from Hugging Face config, processor and file metadata. Candidate runtime compatibility/CPU latency must be benchmarked. Publisher accuracy claims are not application results. Multiple models add memory and latency; use the sequential benchmark before enabling several on Replit. ONNX export/quantization remains a possible future deployment optimization, requiring parity checks.

## Benchmark and calibration

Use Python 3.12 (`.venv312` on this Windows workspace). Install requirements.txt; requirements-dev.txt adds the HTTP test client. Optional MediaPipe is in requirements-mediapipe.txt; otherwise Haar is used.

Provide all four folders (empty folders allowed): data/real/, data/ai/, data/real_video/, data/ai_video/. Images use full EXIF-oriented input; videos retain at least five face-bearing samples, with each model using its configured face crop or full frame. This also lets general-image detectors inspect the scene rather than only a face.

```bash
python scripts/benchmark_detectors.py data --config detectors.example.json --output benchmark-results
```

Every candidate is loaded sequentially, including disabled candidates, for evaluation only. JSON contains actual predictions and failures; CSV/table report accuracy, precision, recall, F1, ROC-AUC by image/video/all. FAKE/AI is positive, classification threshold 0.5. Seconds/frame includes processor and model inference but excludes extraction/detection/loading; it includes first-call overhead. Missing models and failed samples are never replaced with made-up scores. Counts can differ; inspect failures before comparing. ROC-AUC needs both classes. Set BENCHMARK_RESULTS_PATH to the JSON to display results in Model Info/About.

To derive video verdict thresholds, use a dedicated calibration split:

```bash
python scripts/benchmark_detectors.py calibration-data --config detectors.example.json --output calibration-run --calibrate --target-precision 0.95
```

This searches observed calibration predictions for authentic/AI thresholds meeting the requested empirical precision while maximizing covered samples. It uses only complete paired predictions from enabled detectors. It writes calibration-run.calibration.json only if a valid pair exists. Small calibration sets can overfit; this is not a statistical precision guarantee. Validate on a separate held-out test set, keeping related source videos/identities together. Set VERDICT_CALIBRATION to this artifact. Detector IDs, revisions, scopes and weights must match; otherwise video verdicts remain Uncertain. Without calibration, all video verdicts are Uncertain. The image FFT/EXIF mixture remains Uncertain because it is not calibrated by this video procedure.

## Ensemble and temporal measurements

Enabled successfully loaded detectors form a normalized weighted average per frame; the video score is its mean. Startup failures are visible in health/UI; available models may still run and models_used shows the exact subset. Calibration for a different subset is rejected. An inference failure aborts that analysis rather than mixing different model subsets across frames. Images use the same ensemble, with existing configurable FFT/EXIF supporting weights.

Video JSON includes model_scores and agreement per frame, per_model_aggregates and overall agreement at 0.5 (null for a single detector), plus the ensemble timeline. These are decision agreement indicators, not confidence calibration. PDF and UI display per-model lines and scores. Saliency identifies the first active detector and is not an ensemble explanation.

Temporal signals are separate, descriptive values, never added to the AI probability: ensemble frame-score variance; face flicker measured as motion-compensated grayscale absolute residual/255; optical-flow inconsistency as forward/backward residual in pixels on 96x96 face crops. They operate on consecutive sampled face-bearing frames, not every source frame; pair timestamps and intervals are returned. Largest-face crops are not identity-tracked. Lighting, camera motion, compression, crop movement and identity switches can affect these measurements. No temporal AI thresholds are claimed without benchmark evidence.

Video upload limits, temporary cleanup, face detection, sample script and existing image/batch/PDF endpoints remain available.

## Run and test

```bat
cd backend
.venv312\Scripts\activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For a fresh setup use Python 3.11/3.12, create a venv and install backend/requirements.txt. Frontend: npm install, npm run dev (or npm run build for single-port hosting). bash run.sh provides the Replit single-port setup. Configure HF_HOME to persistent storage. HF_DETECTORS_CONFIG and VERDICT_CALIBRATION paths are relative to the backend process working directory.

API: GET /api/health, /api/model-info; POST /api/analyze, /api/analyze/batch, /api/report, /api/analyze-video, /api/report-video. Video accepts MP4/MOV/WebM up to 50 MiB, 60 seconds and 4K pixel count. It samples about 2 fps, max 30 evenly spaced frames, with largest-face detection and 20% margins. Fewer than five face-bearing frames yields Insufficient face data. Decode, orientation and temporary-file cleanup handling remain in place. Video progress can stream with ?stream=true.

Install requirements-dev.txt and run python -m unittest discover -s tests -v. The sample script scripts/analyze_sample_video.py prints actual per-frame ensemble scores. The unused .keras placeholder is never loaded. No labelled dataset or Veo failure clip is bundled, so candidate accuracy and threshold tuning remain pending your data.
