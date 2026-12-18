# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["bpy==4.3.0", "numpy==1.26.4", "pillow==13.0.0", "moderngl==5.13.0"]
# ///
"""Rebuild The Inheritance without the camera recording or any cached Blender files."""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from timeline import LINES, REACTIONS, TRIM, WIDE_END

root = Path(__file__).resolve().parents[2]
study = root / "productions/cast_study"
source = root / "productions/the_inheritance/performance_0012"


def run(*args):
    subprocess.run(args, cwd=root, check=True)


def script(name, *args):
    print(name, *args, flush=True)
    run(sys.executable, study / name, *args)


def soundtrack(out):
    inputs = []
    filters = []
    for i, (name, (_, length)) in enumerate(LINES.items()):
        inputs.extend(["-i", out / name / "voice.wav"])
        seconds = (length - TRIM[name]) / 24
        filters.append(
            f"[{i}:a]atrim=start_sample={TRIM[name] * 2000}:end_sample={length * 2000},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={seconds - 0.02}:d=0.02[a{i}]"
        )
    tail = REACTIONS["green"][1]
    filters.append(f"anullsrc=r=48000:cl=mono,atrim=end_sample={tail * 2000}[tail]")
    filters.append(
        "".join(f"[a{i}]" for i in range(len(LINES)))
        + f"[tail]concat=n={len(LINES) + 1}:v=0:a=1[dialogue]"
    )
    run(
        "ffmpeg",
        "-v",
        "error",
        "-n",
        *inputs,
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[dialogue]",
        "-c:a",
        "pcm_s24le",
        out / "dialogue.wav",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height", type=int, choices=[320, 384, 480], default=384)
    parser.add_argument(
        "--standard",
        action="store_true",
        help="Also render Cycles without the retro effect",
    )
    args = parser.parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            parser.error(f"Install {tool} first")
    parent = root / "out/the_inheritance"
    out = next(
        parent / f"machinima_v{i:03}"
        for i in range(6, 1000)
        if not (parent / f"machinima_v{i:03}").exists()
    )
    out.mkdir(parents=True)
    print("Output", out, flush=True)
    for name in [*LINES, *(k + "_react" for k in REACTIONS)]:
        shutil.copytree(source / name, out / name)
    soundtrack(out)
    build = out / "build"
    flags = ["--build-only", build]
    script("../throne_room/model.py", *flags)
    for actor in LINES:
        script("model.py", actor, *flags)
    script("stage.py", "v001", *flags)
    opts = ["--stage", build / "cast_study/000_stage/v001.blend"]
    if not args.standard:
        opts.append("--bake-only")
    for name in ["wide", *LINES, "reaction"]:
        if name == "reaction":
            script("reaction.py", out, *opts)
        else:
            script(
                "perform.py", out / ("shah" if name == "wide" else name), name, *opts
            )
        script("retro.py", out, name, "--height", str(args.height))
    if args.standard:
        script("edit.py", out, "--no-comparison")
    script("retro_edit.py", out)
    movie = out / "the_inheritance_ps1_move.mp4"
    result = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
        )
    )
    video, audio = result["streams"][:2]
    count = sum(n - TRIM[k] for k, (_, n) in LINES.items()) + REACTIONS["green"][1]
    if (
        int(video["nb_frames"]) != count
        or abs(float(audio["duration"]) - count / 24) > 0.01
    ):
        raise ValueError("Output duration mismatch")
    (out / "settings.json").write_text(
        json.dumps(
            {
                "height": args.height,
                "fps": 24,
                "wide_frames": WIDE_END - TRIM["shah"],
                "frames": count,
            },
            indent=2,
        )
    )
    print(movie)


if __name__ == "__main__":
    main()
