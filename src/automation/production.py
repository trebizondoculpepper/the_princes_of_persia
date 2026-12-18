"""Production-local paths and one CLI for all portrait sketches."""

import argparse
import json
import runpy
import sys
from pathlib import Path


class Production:
    hold = 1
    cuts: dict[str, tuple[int, int]]
    wide = None

    def __init__(self, script):
        self.root = Path(script).resolve().parent
        self.repo = self.root.parent.parent
        self.out = self.repo / "out" / self.root.name
        self.art = self.repo / "references"
        self.approved = self.root / "shots/approved"
        self.takes = json.loads((self.root / "shots/takes.json").read_text())
        if not self.cuts or not isinstance(self.hold, int) or self.hold < 1:
            raise ValueError("Define cuts and a positive frame hold")
        for name, (start, end) in self.cuts.items():
            if name not in self.takes or not 0 <= start < end:
                raise ValueError(f"Invalid cut for {name}")

    def references(self, clip, wide=None):
        return [self.art / path for path in self.takes[clip].get("references", [])]

    def audio(self, clip):
        return (
            self.root / "audio/lines" / (self.takes[clip].get("audio", clip) + ".wav")
        )

    def video(self, clip):
        return self.out / clip / f"{clip}_lipsync_{self.takes[clip]['sync']}.mp4"

    def guide(self, clip, stage):
        take = self.takes[clip]
        size = take.get("crop_size", 1)
        y = take.get("crop_y", 0)
        if not 0 < size <= 1 or not 0 <= y <= 1 - size + 1e-8:
            raise ValueError("Crop exceeds frame")
        stem = f"{clip}_still_{take['still']}"
        files = [
            f
            for f in (self.out / clip).glob(stem + ".*")
            if f.suffix.lower() in {".png", ".jpeg", ".jpg", ".webp"}
        ]
        if len(files) != 1:
            raise ValueError(f"Expected one selected still for {stem}")
        return take, files[0], f"crop=iw*{size}:ih*{size}:(iw-ow)/2:ih*{y}"

    def picture(self, edit, name, start, end):
        edit.picture(self.video(name), start, end)

    def cli(self, argv=None):
        parser = argparse.ArgumentParser(
            description=f"Portrait production: {self.root.name}"
        )
        actions = parser.add_subparsers(dest="action", required=True)
        actions.add_parser("plan", help="Show the local edit and available sources")
        actions.add_parser("assemble", help="Export locally using selected takes")
        for action in ("still", "motion", "sync", "reactions"):
            cmd = actions.add_parser(action)
            cmd.add_argument("clip", choices=self.takes)
            if action == "still":
                cmd.add_argument("--wide", type=Path)
                cmd.add_argument(
                    "--render",
                    action="store_true",
                    help="Send prompt and art to Gemini",
                )
        args = parser.parse_args(argv)
        if args.action == "plan":
            print(self.root.name, "->", self.out)
            for name, (a, b) in self.cuts.items():
                print(
                    name,
                    a,
                    b,
                    "voice",
                    self.audio(name).is_file(),
                    "video",
                    self.video(name).is_file(),
                )
            return
        if args.action == "assemble":
            from .assemble import export

            return export(self)
        if self.root.name == "_template" and (args.action != "still" or args.render):
            parser.error("Copy the template to a new production before rendering")
        try:
            if args.action == "still":
                from image_generation.render import render

                return render(self, args.clip, args.wide, args.render)
            if args.action == "sync":
                from .lipsync import sync

                return sync(self, args.clip)
            if args.action == "reactions" and args.clip != self.wide:
                parser.error("No reaction layer for this shot")
            from image_generation.gesture import generate

            return generate(self, args.clip, args.action)
        except (FileNotFoundError, ValueError) as exc:
            parser.error(str(exc))
        except Exception as exc:  # noqa: BLE001 - avoid printing signed provider URLs
            parser.error(type(exc).__name__)


def legacy(action):
    """Existing module commands continue to use the original pilot."""
    script = Path("productions/the_inheritance/film.py")
    film = runpy.run_path(str(script))["film"]
    return film.cli(
        [action, film.wide] if action == "reactions" else [action, *sys.argv[1:]]
    )
