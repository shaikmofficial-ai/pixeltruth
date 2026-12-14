"""Benchmark candidate detectors sequentially on labelled images and videos."""
import argparse
import csv
import gc
import json
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

from PIL import Image, ImageOps
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.hf_detector import HFDetector
from app.services.video_analyzer import extract_frames, face_detector
from app.services.evaluation import metrics
from app.services.calibration import signature


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('--config', type=Path, default=Path(__file__).resolve().parents[1] / 'detectors.example.json')
    parser.add_argument('--output', type=Path, default=Path('benchmark-results'))
    parser.add_argument('--calibrate', action='store_true', help='Use this dataset as a calibration split, not an independent test set')
    parser.add_argument('--target-precision', type=float, default=.95)
    args = parser.parse_args()
    if not 0 < args.target_precision <= 1:
        parser.error('Target precision must be in (0,1]')
    groups = [('real', 0, 'image'), ('ai', 1, 'image'), ('real_video', 0, 'video'), ('ai_video', 1, 'video')]
    if not all((args.data / folder).is_dir() for folder, _, _ in groups):
        parser.error('Expected real/, ai/, real_video/, ai_video/ folders')
    specs = json.loads(args.config.read_text(encoding='utf-8'))
    face_detector.load()
    rows, failures, summaries = [], [], []
    for spec in specs:
        detector = HFDetector({**spec, 'enabled': True})
        detector.load()
        if not detector.active:
            failures.append({'model_id': detector.model_id, 'error': detector.error})
            continue
        times = []
        for folder, label, kind in groups:
            for path in sorted((args.data / folder).rglob('*')):
                if not path.is_file():
                    continue
                try:
                    if kind == 'video':
                        _, frames, _ = extract_frames(path)
                        inputs = []
                        for _, _, rgb in frames:
                            found = face_detector.crop(rgb)
                            if found is not None:
                                inputs.append(Image.fromarray(rgb) if detector.scope == 'full_frame' else found[0])
                        if len(inputs) < 5:
                            raise ValueError('Insufficient face data')
                    else:
                        with Image.open(path) as image:
                            inputs = [ImageOps.exif_transpose(image).convert('RGB')]
                    scores = []
                    sample_times = []
                    for image in inputs:
                        start = time.perf_counter()
                        scores.append(detector.predict(image))
                        elapsed = time.perf_counter() - start
                        times.append(elapsed)
                        sample_times.append(elapsed)
                    rows.append({'model_id': detector.model_id, 'path': str(path.relative_to(args.data)),
                                 'kind': kind, 'label': label, 'ai_probability': float(np.mean(scores)), 'inference_seconds': sum(sample_times), 'frame_count': len(scores)})
                except Exception as exc:
                    failures.append({'model_id': detector.model_id, 'path': str(path), 'error': str(exc)})
        selected = [r for r in rows if r['model_id'] == detector.model_id]
        for kind in ('image', 'video', 'all'):
            subset = [r for r in selected if kind == 'all' or r['kind'] == kind]
            result = metrics([r['label'] for r in subset], [r['ai_probability'] for r in subset])
            summaries.append({'model_id': detector.model_id, 'kind': kind, **(result or {}),
                              'seconds_per_frame': sum(r['inference_seconds'] for r in subset) / sum(r['frame_count'] for r in subset) if subset else None})
        detector.model = detector.processor = None
        del detector
        gc.collect()
    face_detector.close()
    enabled = [HFDetector(s) for s in specs if s.get('enabled', True)]
    paired = {}
    for row in rows:
        paired.setdefault(row['path'], {})[row['model_id']] = row
    ensemble = []
    for path, predictions in paired.items():
        if enabled and all(d.model_id in predictions for d in enabled):
            first = next(iter(predictions.values()))
            ensemble.append({**first, 'path': path, 'ai_probability': sum(predictions[d.model_id]['ai_probability'] * d.weight for d in enabled) / sum(d.weight for d in enabled)})
    output = {'evaluated_at': datetime.now(timezone.utc).isoformat(), 'dataset': str(args.data.resolve()),
              'config': specs, 'summaries': summaries, 'predictions': rows, 'failures': failures,
              'ensemble_video_predictions': [r for r in ensemble if r['kind'] == 'video']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix('.json').write_text(json.dumps(output, indent=2, allow_nan=False), encoding='utf-8')
    fields = ['model_id', 'kind', 'count', 'accuracy', 'precision', 'recall', 'f1', 'roc_auc', 'seconds_per_frame']
    with args.output.with_suffix('.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); writer.writeheader(); writer.writerows(summaries)
    print('\t'.join(fields))
    for summary in summaries:
        print('\t'.join(str(summary.get(k, 'not evaluated')) for k in fields))
    if args.calibrate:
        videos = output['ensemble_video_predictions']
        low, high = [], []
        if {r['label'] for r in videos} == {0, 1}:
            for threshold in np.linspace(0, 1, 201):
                real = [r for r in videos if r['ai_probability'] <= threshold]
                ai = [r for r in videos if r['ai_probability'] >= threshold]
                if real and sum(r['label'] == 0 for r in real) / len(real) >= args.target_precision:
                    low.append(float(threshold))
                if ai and sum(r['label'] == 1 for r in ai) / len(ai) >= args.target_precision:
                    high.append(float(threshold))
        valid = [(a,b) for a in low for b in high if a < b]
        if valid:
            a,b = max(valid, key=lambda pair: sum(r['ai_probability'] <= pair[0] or r['ai_probability'] >= pair[1] for r in videos))
            calibration = {'dataset': str(args.data.resolve()), 'detectors': signature(enabled), 'authentic_max': a, 'ai_min': b,
                           'sample_count': len(videos), 'target_precision': args.target_precision, 'source': str(args.output.with_suffix('.json'))}
            args.output.with_suffix('.calibration.json').write_text(json.dumps(calibration, indent=2), encoding='utf-8')
        else:
            print('No supported threshold pair; verdict remains Uncertain.')


if __name__ == '__main__':
    main()
