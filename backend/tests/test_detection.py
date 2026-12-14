"""Behavior tests use explicit stub scores; these are not evaluation results."""
import io
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.routers import video
from app.services import video_analyzer as va
from app.services.evaluation import metrics, read_evaluation
from app.services.hf_detector import HFDetector, hf_detector, label_mapping


def sample_result():
    image = va.encode_crop(Image.new("RGB", (64, 64), "white"))
    frames = [{"frame_index": i, "timestamp": float(i / 2), "ai_probability": .8,
               "face_crop_base64": image, "face_count": 1} for i in range(6)]
    return {"filename": "test.mp4", "duration_seconds": 3., "verdict": va.verdict(.8),
            "final_ai_probability": .8, "aggregate": va.aggregate([.8] * 6), "frames": frames,
            "top_frames": frames[:5], "models_used": [{"model_id": "test/stub", "license": "test"}]}


class MappingAndMetricsTests(unittest.TestCase):
    def test_weighted_ensemble_and_disagreement(self):
        from app.services.hf_detector import DetectorEnsemble
        config = json.dumps([{"model_id": "test/a", "weight": 3}, {"model_id": "test/b", "weight": 1}])
        with patch.dict("os.environ", {"HF_DETECTORS": config}):
            ensemble = DetectorEnsemble()
        for detector in ensemble.detectors:
            detector.model = object()
        with patch.object(ensemble.detectors[0], "predict", return_value=.2), patch.object(ensemble.detectors[1], "predict", return_value=.8):
            score, values, agreement = ensemble.score_models(Image.new("RGB", (32, 32)))
        self.assertAlmostEqual(score, .35)
        self.assertEqual(len(values), 2)
        self.assertFalse(agreement)

    def test_temporal_static_and_uncalibrated_verdict(self):
        from app.services.temporal import measure_pair
        from app.services.calibration import classify
        image = Image.new("RGB", (96, 96), "white")
        signals = measure_pair(image, image)
        self.assertEqual(signals["face_flicker"], 0)
        self.assertEqual(signals["flow_inconsistency_pixels"], 0)
        with patch.dict("os.environ", {"VERDICT_CALIBRATION": ""}):
            self.assertEqual(classify(.01, [])[0], "Uncertain")
            self.assertEqual(classify(.99, [])[0], "Uncertain")

    def test_label_variants_and_ambiguity(self):
        for real, fake in [("real", "fake"), ("human", "artificial"), ("authentic", "deepfake"), ("Realism", "AI-generated"), ("0_real", "1_fake")]:
            self.assertEqual(label_mapping({0: real, 1: fake}), {0: "real", 1: "ai"})
        for labels in [{0: "LABEL_0", 1: "LABEL_1"}, {0: "real_fake", 1: "fake"}]:
            with self.assertRaises(ValueError):
                label_mapping(labels)

    def test_auc_ties_and_single_class(self):
        self.assertEqual(metrics([0, 1], [.5, .5])["roc_auc"], .5)
        perfect = metrics([0, 0, 1, 1], [.1, .2, .8, .9])
        for key in ("accuracy", "precision", "recall", "f1", "roc_auc"):
            self.assertEqual(perfect[key], 1.)
        self.assertIsNone(metrics([1], [.8])["roc_auc"])
        self.assertIsNone(metrics([], []))
        with self.assertRaises(ValueError):
            metrics([0], [float("nan")])

    def test_no_evaluation_means_no_metrics(self):
        with patch("app.services.evaluation.EVALUATION_PATH", Path("missing-evaluation-test.json")):
            self.assertEqual(read_evaluation()["status"], "not yet evaluated")

    def test_load_failure_is_visible_and_attempted_once(self):
        model = HFDetector()
        with patch.dict("sys.modules", {"transformers": None, "torch": None}):
            model.load()
            error = model.error
            model.load()
        self.assertFalse(model.active)
        self.assertTrue(error)
        self.assertEqual(model.error, error)


class VideoPipelineTests(unittest.TestCase):
    def test_duration_limit_and_rotation_fallback(self):
        class Capture:
            def __init__(self, fps, count):
                self.fps, self.count, self.released = fps, count, False
            def isOpened(self):
                return True
            def set(self, *args):
                return False
            def get(self, key):
                return {cv2.CAP_PROP_FPS: self.fps, cv2.CAP_PROP_FRAME_COUNT: self.count, cv2.CAP_PROP_ORIENTATION_META: 90}.get(key, 0)
            def read(self):
                return True, np.zeros((20, 40, 3), dtype=np.uint8)
            def release(self):
                self.released = True
        long = Capture(10, 610)
        with patch.object(cv2, "VideoCapture", return_value=long), self.assertRaises(va.VideoValidationError):
            va.extract_frames("stub.mp4")
        self.assertTrue(long.released)
        rotated = Capture(10, 10)
        with patch.object(cv2, "VideoCapture", return_value=rotated):
            _, frames, _ = va.extract_frames("stub.mp4")
        self.assertEqual(frames[0][2].shape, (40, 20, 3))
        self.assertTrue(rotated.released)

    def test_real_decoder_sampling_and_no_face(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "blank.mp4"
            writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 64))
            if not writer.isOpened():
                self.skipTest("MP4 encoder not installed")
            for _ in range(200):
                writer.write(np.zeros((64, 64, 3), dtype=np.uint8))
            writer.release()
            duration, frames, _ = va.extract_frames(path)
            self.assertEqual(len(frames), 30)
            self.assertAlmostEqual(duration, 20)
            self.assertEqual(frames[0][0], 0)
            self.assertEqual(frames[-1][0], 199)
            with patch.object(va.face_detector, "crop", return_value=None), patch.object(hf_detector, "predict") as predict:
                result = va.analyze_video(path)
            self.assertEqual(result["verdict"], "Insufficient face data")
            self.assertIsNone(result["final_ai_probability"])
            self.assertIsNone(result["aggregate"])
            predict.assert_not_called()

    def test_corrupt_video_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.mp4"
            path.write_bytes(b"not a video")
            with self.assertRaises(va.VideoValidationError):
                va.extract_frames(path)

    def test_largest_face_and_margin(self):
        class Cascade:
            def detectMultiScale(self, *args, **kwargs):
                return [(0, 0, 10, 10), (40, 40, 40, 40)]
        detector = va.FaceDetector()
        detector.haar = Cascade()
        crop, box, count, backend = detector.crop(np.zeros((100, 100, 3), dtype=np.uint8))
        self.assertEqual(box, [32, 32, 88, 88])
        self.assertEqual(count, 2)
        self.assertEqual(crop.size, (56, 56))
        self.assertEqual(backend, "opencv-haar")

    def test_aggregation_top_five_and_progress(self):
        sampled = [(i, float(i), np.zeros((64, 64, 3), dtype=np.uint8)) for i in range(6)]
        crop = (Image.new("RGB", (64, 64)), [0, 0, 64, 64], 2, "test")
        stages = []
        with patch.object(va, "extract_frames", return_value=(6., sampled, 0)), patch.object(va.face_detector, "crop", return_value=crop), patch.object(hf_detector.detectors[0], "model", object()), patch.object(hf_detector, "score_models", side_effect=[(v, {hf_detector.detectors[0].model_id:v}, None) for v in [.1,.2,.3,.7,.8,.9]]), patch.object(hf_detector, "saliency", return_value={"overlay_base64": "test", "method": "test gradients"}) as saliency:
            result = va.analyze_video("stub.mp4", progress=stages.append)
        self.assertAlmostEqual(result["final_ai_probability"], .5)
        self.assertEqual(result["aggregate"]["fraction_above_threshold"], .5)
        self.assertEqual(len(result["top_frames"]), 5)
        self.assertEqual(result["top_frames"][0]["frame_index"], 5)
        self.assertEqual(saliency.call_count, 5)
        self.assertIn("Running pretrained detector", stages)
        self.assertTrue(result["warnings"])

    def test_failure_never_produces_a_score(self):
        sampled = [(i, float(i), np.zeros((64, 64, 3), dtype=np.uint8)) for i in range(6)]
        crop = (Image.new("RGB", (64, 64)), [0, 0, 64, 64], 1, "test")
        with patch.object(va, "extract_frames", return_value=(6., sampled, 0)), patch.object(va.face_detector, "crop", return_value=crop), patch.object(hf_detector.detectors[0], "model", object()), patch.object(hf_detector, "score_models", side_effect=RuntimeError("test failure")), patch.object(hf_detector, "disable") as disable:
            with self.assertRaises(RuntimeError):
                va.analyze_video("stub.mp4")
            disable.assert_called_once()


class ApiAndReportTests(unittest.TestCase):
    def setUp(self):
        self.patches = [patch.object(hf_detector, "load"), patch.object(va.face_detector, "load"), patch.object(va.face_detector, "close"), patch.object(hf_detector.detectors[0], "model", object())]
        for p in self.patches:
            p.start()
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        for p in reversed(self.patches):
            p.stop()

    def test_health_and_explicit_unavailable(self):
        with patch.object(hf_detector.detectors[0], "model", None), patch.object(hf_detector.detectors[0], "error", "test missing weights"):
            response = self.client.get("/api/health").json()
            self.assertEqual(response["status"], "degraded")
            self.assertIn("missing weights", response["hf_detector"]["error"])
            for endpoint in ("/api/analyze", "/api/analyze-video"):
                self.assertEqual(self.client.post(endpoint, files={"file": ("x.mp4", b"x", "video/mp4")}).status_code, 503)

    def test_upload_validation(self):
        for filename, data, mime in [("x.txt", b"x", "text/plain"), ("x.mp4", b"", "video/mp4"), ("x.mp4", b"bad", "video/mp4")]:
            self.assertEqual(self.client.post("/api/analyze-video", files={"file": (filename, data, mime)}).status_code, 400)
        with patch.object(video, "MAX_VIDEO_BYTES", 4):
            self.assertEqual(self.client.post("/api/analyze-video", files={"file": ("x.mp4", b"too large", "video/mp4")}).status_code, 413)

    def test_worker_thread_and_cleanup_on_failure(self):
        paths = []
        def fail(path, filename, progress):
            paths.append(path)
            self.assertTrue(path.exists())
            self.assertNotEqual(threading.current_thread().name, "MainThread")
            raise va.VideoValidationError("test corrupt")
        with patch.object(video, "analyze_video", side_effect=fail):
            response = self.client.post("/api/analyze-video", files={"file": ("x.mp4", b"\x00\x00\x00\x18ftypisom", "video/mp4")})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(paths)
        self.assertFalse(paths[0].exists())

    def test_stream_events_and_success_cleanup(self):
        paths = []
        def analyze(path, filename, progress):
            paths.append(path)
            progress("Extracting frames")
            return {"status": "insufficient_data"}
        with patch.object(video, "analyze_video", side_effect=analyze):
            response = self.client.post("/api/analyze-video?stream=true", files={"file": ("x.mp4", b"\x00\x00\x00\x18ftypisom", "video/mp4")})
        events = [json.loads(line) for line in response.text.splitlines()]
        self.assertEqual([e["type"] for e in events], ["progress", "result"])
        self.assertFalse(paths[0].exists())

    def test_image_contract_and_both_pdf_reports(self):
        source = io.BytesIO()
        Image.new("RGB", (64, 64), "white").save(source, "PNG")
        with patch.object(hf_detector, "predict", return_value=.8), patch.object(hf_detector, "saliency", return_value={"overlay_base64": "", "heatmap_only_base64": "", "method": "unavailable in test"}):
            response = self.client.post("/api/analyze", files={"file": ("x.png", source.getvalue(), "image/png")})
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        for field in ("breakdown", "metadata", "thumbnail_base64", "heatmap_overlay_base64", "fft_spectrum_base64"):
            self.assertIn(field, result)
        pdf = self.client.post("/api/report", json=result)
        self.assertEqual(pdf.status_code, 200, pdf.text[:100])
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        pdf = self.client.post("/api/report-video", json=sample_result())
        self.assertEqual(pdf.status_code, 200, pdf.text[:100])
        self.assertTrue(pdf.content.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
