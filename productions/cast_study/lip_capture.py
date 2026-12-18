"""Measure lip contours in a head-local coordinate system, scaled to eye spacing."""

import json
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from scipy.ndimage import gaussian_filter1d
from timeline import LINES, REACTIONS

out = Path(sys.argv[1])
cap = cv2.VideoCapture(
    "out/the_inheritance/performance_0012/performance_0012_1080p.mp4"
)
fps = cap.get(cv2.CAP_PROP_FPS)
contours = [
    [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291],
    [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308],
    [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308],
    [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291],
]


def local(p):
    axis = p[263] - p[33]
    scale = np.linalg.norm(axis)
    x = axis / scale
    y = p[152] - p[10]
    y -= x * (x @ y)
    y /= np.linalg.norm(y)
    return (p - p[2]) @ np.stack([x, y, np.cross(x, y)], axis=1) / scale


def extract(start, n):
    idx = int(start * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    result = []
    with mp.solutions.face_mesh.FaceMesh(refine_landmarks=True) as mesh:
        for frame in range(n):
            while idx <= round((start + frame / 24) * fps):
                ok, img = cap.read()
                assert ok
                idx += 1
            r = mesh.process(cv2.cvtColor(img[:900, 510:1530], cv2.COLOR_BGR2RGB))
            if not r.multi_face_landmarks:
                result.append(None)
                continue
            pts = np.array(
                [
                    (q.x * 1020, q.y * 900, q.z * 1020)
                    for q in r.multi_face_landmarks[0].landmark
                ]
            )
            p = local(pts)
            result.append(p[contours])
    valid = [i for i, r in enumerate(result) if r is not None]
    if not valid:
        raise ValueError(start)
    arr = np.array([result[i] for i in valid]).reshape(len(valid), -1)
    samples = np.stack([np.interp(np.arange(n), valid, col) for col in arr.T], axis=1)
    return gaussian_filter1d(samples, 0.68, axis=0).reshape(n, 4, 11, 3), len(valid)


for name, (start, n) in [(k + "_react", v) for k, v in REACTIONS.items()] + list(
    LINES.items()
):
    single = "--blue" in sys.argv
    if single and name != "blue":
        continue
    p, count = extract(start, n)
    dest = out if single else out / name
    dest.mkdir(exist_ok=True, parents=True)
    (dest / "lips.json").write_text(
        json.dumps({"start": start, "observed": count, "points": p.round(5).tolist()})
    )
    mid = p[:, 1:3, 5, 1].mean(axis=1)
    measures = np.stack(
        [
            p[:, 0, 10, 0] - p[:, 0, 0, 0],
            p[:, 2, 5, 1] - p[:, 1, 5, 1],
            mid - p[:, 0, 0, 1],
            mid - p[:, 0, 10, 1],
            p[:, 1, 5, 1],
            p[:, 3, 5, 1] - p[:, 0, 5, 1],
        ],
        axis=1,
    )
    print(
        name,
        count,
        np.round(np.percentile(measures, [5, 50, 95], axis=0), 3),
        flush=True,
    )
cap.release()
