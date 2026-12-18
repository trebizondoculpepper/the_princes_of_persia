"""Local 24 fps assembly. Keep the actor comparison private."""

import json
import subprocess
import sys
from pathlib import Path

from timeline import LINES, REACTIONS, TRIM

out = Path(sys.argv[1]).resolve()
raw = Path("out/the_inheritance/performance_0012")
camera = raw / "performance_0012_1080p.mp4"
fps = 24
shots = []


def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-n", *args], check=True)


def verify(path, count):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]
    video, audio = streams[:2]
    assert int(video["nb_frames"]) == count, (path, video["nb_frames"], count)
    assert abs(float(audio["duration"]) - count / fps) < 0.01
    print(path, count, count / fps, flush=True)


def encode(name, folder, skip, count, start=None):
    frames = folder / "frames"
    if not (out / (name + ".mp4")).exists() and not all(
        (frames / f"{i:04}.png").is_file() for i in range(skip + 1, skip + count + 1)
    ):
        raise FileNotFoundError(f"Incomplete frames in {frames}")
    dest = out / (name + ".mp4")
    seconds = count / fps
    source = (
        ["-ss", str(start), "-i", raw / "master.wav"]
        if start is not None
        else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
    )
    if start is not None and (folder / "voice.wav").is_file():
        source = ["-ss", str(skip / fps), "-i", folder / "voice.wav"]
    if not dest.exists():
        run(
            "-framerate",
            "24",
            "-start_number",
            str(skip + 1),
            "-i",
            frames / "%04d.png",
            *source,
            "-t",
            str(seconds),
            "-af",
            f"pan=mono|c0=c0,afade=t=in:d=0.015,afade=t=out:st={seconds - 0.02}:d=0.02",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            dest,
        )
    verify(dest, count)
    shots.append((dest, count, start))


for name, (start, n) in LINES.items():
    skip = TRIM[name]
    folder = out / name
    if name == "blue" and not (folder / "frames").exists():
        folder = Path("out/cast_study/030_blue/performance_v001")
    encode(name, folder, skip, n - skip, start + skip / fps)
encode("reaction", out / "reaction", 0, REACTIONS["green"][1])
count = sum(n for _, n, _ in shots)
print("Montage insertion at", count - 84, "frames")
movie = out / "the_inheritance.mp4"
inputs = []
chains = []
for i, (path, n, _) in enumerate(shots):
    inputs += ["-i", path]
    chains.append(f"[{i}:a]atrim=end_sample={2000 * n},asetpts=PTS-STARTPTS[a{i}]")
chains.append(
    "".join(f"[{i}:v][a{i}]" for i in range(len(shots)))
    + f"concat=n={len(shots)}:v=1:a=1[v][a]"
)
if not movie.exists():
    run(
        *inputs,
        "-filter_complex",
        ";".join(chains),
        "-map",
        "[v]",
        "-map",
        "[a]",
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
        movie,
    )
verify(movie, count)

if "--no-comparison" in sys.argv or not camera.is_file():
    sys.exit(0)

# Reconstruct the source timeline beside the finished edit, including three
# simultaneous reaction windows in left-to-right princess order.
inputs = ["-i", movie]
parts = []
for i, (_, n, start) in enumerate(shots[:-1], 1):
    inputs += ["-ss", str(start), "-t", str(n / fps), "-i", camera]
    parts.append(
        f"[{i}:v]fps=24,tpad=stop_mode=clone:stop=2,trim=end_frame={n},crop=1080:1080:480:0,scale=960:960,setsar=1,setpts=PTS-STARTPTS[s{i}]"
    )
for i, (start, n) in enumerate(REACTIONS.values(), 5):
    inputs += ["-ss", str(start), "-t", str(n / fps), "-i", camera]
    parts.append(
        f"[{i}:v]fps=24,tpad=stop_mode=clone:stop=2,trim=end_frame={n},crop=480:960:780:0,scale=320:640,setsar=1,setpts=PTS-STARTPTS[s{i}]"
    )
parts += [
    "[s5][s6][s7]hstack=inputs=3,pad=960:960:0:160[faces]",
    "[s1][s2][s3][s4][faces]concat=n=5:v=1:a=0,settb=1/24,setpts=N[src]",
    "[0:v]settb=1/24,setpts=N[render];[src][render]hstack=shortest=1[v]",
]
comparison = out / "comparison.mp4"
if not comparison.exists():
    run(
        *inputs,
        "-filter_complex",
        ";".join(parts),
        "-map",
        "[v]",
        "-map",
        "0:a",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        comparison,
    )
verify(comparison, count)
