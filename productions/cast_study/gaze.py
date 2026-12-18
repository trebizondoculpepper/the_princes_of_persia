"""Measure horizontal iris positions relative to the eyelid corners."""

import json
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from scipy.ndimage import gaussian_filter1d
from timeline import REACTIONS

out = Path(sys.argv[1])
cap = cv2.VideoCapture(
    "out/the_inheritance/performance_0012/performance_0012_1080p.mp4"
)
rate = cap.get(cv2.CAP_PROP_FPS)
for role, (start, n) in REACTIONS.items():
    values = []
    idx = int(start * rate)
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    with mp.solutions.face_mesh.FaceMesh(refine_landmarks=True) as tracker:
        for frame in range(n):
            while idx <= round((start + frame / 24) * rate):
                ok, img = cap.read()
                assert ok
                idx += 1
            res = tracker.process(cv2.cvtColor(img[:810, 540:1500], cv2.COLOR_BGR2RGB))
            eyes = []
            if res.multi_face_landmarks:
                p = np.array(
                    [
                        (q.x * 960, q.y * 810)
                        for q in res.multi_face_landmarks[0].landmark
                    ]
                )
                for a, b, c, t, d in [
                    (33, 133, 468, 159, 145),
                    (362, 263, 473, 386, 374),
                ]:
                    axis = p[b] - p[a]
                    u = (p[c] - p[a]) @ axis / (axis @ axis)
                    if (
                        0.1 < u < 0.9
                        and np.linalg.norm(axis) > 24
                        and np.linalg.norm(p[t] - p[d]) / np.linalg.norm(axis) > 0.13
                    ):
                        eyes.append(u)
            values.append(np.mean(eyes) if eyes else np.nan)
    valid = np.isfinite(values)
    if not valid.any():
        raise ValueError(role)
    smooth = gaussian_filter1d(
        np.interp(np.arange(n), np.where(valid)[0], np.array(values)[valid]), 1.3
    )
    print(role, valid.sum(), np.round(smooth[::5], 3))
    (out / (role + "_react") / "iris.json").write_text(
        json.dumps({"horizontal": smooth.tolist(), "valid": valid.tolist()})
    )
