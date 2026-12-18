"""Mux a local performance take with the camera recording's first channel."""

import json
import subprocess
import sys
from pathlib import Path

out = Path(sys.argv[1])
take = json.loads((out / "tracking.json").read_text())
n = int(sys.argv[2]) if len(sys.argv) > 2 else take["n"]
if not 0 < n <= take["n"]:
    raise ValueError("Invalid preview length")
duration = n / take["fps"]
target = out / ("blue.mp4" if n == take["n"] else f"preview_{n}.mp4")
for i in range(1, n + 1):
    if not (out / "frames" / f"{i:04}.png").is_file():
        raise FileNotFoundError(f"Waiting for frame {i}")
subprocess.run(
    [
        "ffmpeg",
        "-n",
        "-v",
        "error",
        "-framerate",
        str(take["fps"]),
        "-start_number",
        "1",
        "-i",
        out / "frames/%04d.png",
        "-ss",
        str(take["start"]),
        "-i",
        "out/the_inheritance/performance_0012/master.wav",
        "-t",
        str(duration),
        "-af",
        "pan=mono|c0=c0",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        target,
    ],
    check=True,
)
streams = json.loads(
    subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_streams", target]
    )
)["streams"]
video, audio = streams
assert int(video["nb_frames"]) == n
assert audio["channels"] == 1 and int(audio["sample_rate"]) == 48000
assert abs(float(audio["duration"]) - duration) < 1 / take["fps"]
subprocess.run(
    ["ffmpeg", "-xerror", "-v", "error", "-i", target, "-f", "null", "-"], check=True
)
print(target, n, duration)
