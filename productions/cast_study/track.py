"""Local performance capture from the 1080p working copy."""

import json
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from scipy.ndimage import gaussian_filter1d
from timeline import LINES, REACTIONS

out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
fps = 24
start, n = (REACTIONS if "--reaction" in sys.argv else LINES)[
    sys.argv[2] if len(sys.argv) > 2 else "blue"
]
cap = cv2.VideoCapture(
    "out/the_inheritance/performance_0012/performance_0012_1080p.mp4"
)
rate = cap.get(cv2.CAP_PROP_FPS)
idx = int(start * rate)
cap.set(cv2.CAP_PROP_POS_FRAMES, idx)


def xyz(landmarks):
    return np.array([[p.x, p.y * 9 / 16, p.z] for p in landmarks.landmark])


def dist(p, i, j):
    return np.linalg.norm(p[i, :2] - p[j, :2])


def ratio(p, a, c, d, e):
    return dist(p, a, c) / dist(p, d, e)


rows = []
with mp.solutions.holistic.Holistic(
    model_complexity=1, refine_face_landmarks=True
) as tracker:
    for i in range(n):
        target = round((start + i / fps) * rate)
        while idx <= target:
            ok, img = cap.read()
            assert ok
            idx += 1
        f = tracker.process(
            cv2.cvtColor(cv2.resize(img, (960, 540)), cv2.COLOR_BGR2RGB)
        )
        row = {}
        if f.face_landmarks:
            p = xyz(f.face_landmarks)
            w = dist(p, 33, 263)
            row.update(
                jaw=ratio(p, 13, 14, 61, 291),
                eye=(ratio(p, 159, 145, 33, 133) + ratio(p, 386, 374, 362, 263)) / 2,
                roll=np.arctan2(*(p[263, :2] - p[33, :2])[::-1]),
                pitch=(p[152, 2] - p[10, 2]) / w,
                yaw=(p[263, 2] - p[33, 2]) / w,
            )
        if f.pose_landmarks:
            p = xyz(f.pose_landmarks)
            width = dist(p, 11, 12)
            row["lean"] = (p[11, 1] - p[12, 1]) / width
            for side, a in [("L", 11), ("R", 12)]:
                for name, j in [("elbow", a + 2), ("wrist", a + 4)]:
                    offset = (p[j] - p[a]) / width
                    for axis, val in zip("xyz", offset):
                        row[side + name + axis] = val
        for side, hand in [("L", f.left_hand_landmarks), ("R", f.right_hand_landmarks)]:
            if hand:
                h = xyz(hand)
                row[side + "curl"] = np.mean(
                    [ratio(h, 0, k, 0, k - 3) for k in (8, 12, 16, 20)]
                )
        rows.append(row)
cap.release()
keys = set().union(*rows)
data = {}
for k in sorted(keys):
    series = np.array([r.get(k, np.nan) for r in rows])
    valid = np.isfinite(series)
    arr = np.interp(np.arange(n), np.where(valid)[0], series[valid])
    data[k] = gaussian_filter1d(arr, 0.58 if k in ("eye", "jaw") else 1.9).tolist()
    print(k, valid.sum(), np.round(np.percentile(data[k], [2, 50, 98]), 3))
(out / "tracking.json").write_text(
    json.dumps({"start": start, "fps": fps, "n": n, "data": data})
)
