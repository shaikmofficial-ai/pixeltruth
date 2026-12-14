"""Descriptive temporal measurements, never calibrated AI probabilities."""
import cv2
import numpy as np


def measure_pair(previous, current):
    a = cv2.cvtColor(np.asarray(previous.resize((96, 96))), cv2.COLOR_RGB2GRAY)
    b = cv2.cvtColor(np.asarray(current.resize((96, 96))), cv2.COLOR_RGB2GRAY)
    forward = cv2.calcOpticalFlowFarneback(a, b, None, .5, 3, 15, 3, 5, 1.2, 0)
    backward = cv2.calcOpticalFlowFarneback(b, a, None, .5, 3, 15, 3, 5, 1.2, 0)
    y, x = np.mgrid[:96, :96].astype(np.float32)
    mx, my = x + forward[..., 0], y + forward[..., 1]
    valid = (mx >= 0) & (mx < 95) & (my >= 0) & (my < 95)
    warped = cv2.remap(b, mx, my, cv2.INTER_LINEAR)
    inverse = cv2.remap(backward, mx, my, cv2.INTER_LINEAR)
    return {"face_flicker": float(np.abs(a.astype(float) - warped)[valid].mean() / 255) if valid.any() else None,
            "flow_inconsistency_pixels": float(np.linalg.norm(forward + inverse, axis=2)[valid].mean()) if valid.any() else None}
