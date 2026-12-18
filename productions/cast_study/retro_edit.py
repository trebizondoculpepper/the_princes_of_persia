"""Match the standard picture edit exactly and reuse its approved audio clock."""

import subprocess
import sys
from pathlib import Path

from timeline import LINES, REACTIONS, TRIM

out = Path(sys.argv[1])
style = "ps1" if "--locked" in sys.argv else "ps1_move"
frames = []
for role, (_, length) in LINES.items():
    for i in range(TRIM[role] + 1, length + 1):
        shot = "wide" if role == "shah" and i <= 90 else role
        frames.append(out / style / shot / f"{i:04}.png")
frames.extend(
    out / style / "reaction" / f"{i:04}.png" for i in range(1, REACTIONS["red"][1] + 1)
)
for frame in frames:
    if not frame.is_file():
        raise FileNotFoundError(frame)

cmd = [
    "ffmpeg",
    "-v",
    "error",
    "-n",
    "-f",
    "image2pipe",
    "-framerate",
    "24",
    "-vcodec",
    "png",
    "-i",
    "pipe:0",
    "-i",
    out / "the_inheritance.mp4",
    "-map",
    "0:v",
    "-map",
    "1:a",
    "-vf",
    "scale=1080:1920:flags=neighbor",
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "14",
    "-pix_fmt",
    "yuv420p",
    "-c:a",
    "copy",
    "-movflags",
    "+faststart",
    out / f"the_inheritance_{style}.mp4",
]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for frame in frames:
        proc.stdin.write(frame.read_bytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("PS1 encode failed")
print(len(frames), "frames")
