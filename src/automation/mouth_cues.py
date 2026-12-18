"""Extract editable speech cues from one isolated voice track, locally."""

import argparse
import csv
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

# Artist-adjustable jaw approximation for a single open/close control.
OPEN = dict(A=0, B=0.16, C=0.56, D=1, E=0.43, F=0.24, G=0.09, H=0.42, X=0)


def extract(wav, dest, executable, dialogue=None):
    dest.mkdir(parents=True, exist_ok=True)
    version = 1
    while any(dest.glob(f"{wav.stem}_mouth_v{version:03}.*")):
        version += 1
    path = dest / f"{wav.stem}_mouth_v{version:03}.json"
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "speech.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                wav,
                "-ac",
                "1",
                "-ar",
                "16000",
                "-af",
                "volume=-8dB",
                "-c:a",
                "pcm_s16le",
                source,
            ],
            check=True,
        )
        cmd = [executable, "-q", "-f", "json", "--extendedShapes", "GHX"]
        if dialogue:
            cmd.extend(["-d", dialogue])
        data = json.loads(subprocess.check_output([*cmd, source]))
    data["metadata"]["soundFile"] = wav.name
    cues = data["mouthCues"]
    if not cues or not any(c["value"] != "X" for c in cues):
        raise ValueError("No speech detected")
    with path.open("x") as f:
        json.dump(data, f, indent=2)
    with path.with_suffix(".csv").open("x") as f:
        writer = csv.writer(f)
        writer.writerow(["start_seconds", "end_seconds", "viseme", "suggested_open"])
        for cue in cues:
            writer.writerow(
                [cue["start"], cue["end"], cue["value"], OPEN[cue["value"]]]
            )
    print(path, len(cues), "cues")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("wav", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--rhubarb", default="rhubarb")
    parser.add_argument("--dialogue", type=Path)
    args = parser.parse_args()
    extract(args.wav, args.dest, args.rhubarb, args.dialogue)
