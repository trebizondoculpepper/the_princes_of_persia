"""Exercise production isolation and export with no credentials or network."""

import json
import runpy
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from image_generation.render import save

ROOT = Path(__file__).resolve().parents[1]


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.root = self.repo / "productions/second_story"
        shutil.copytree(ROOT / "productions/_template", self.root)
        self.project = runpy.run_path(str(self.root / "film.py"))["film"]
        self.clip = "010_speaker"

    def test_local_inputs_and_versions(self):
        p = self.project
        self.assertEqual(p.out, self.repo / "out/second_story")
        with patch("image_generation.render.genai.Client") as client:
            p.cli(["still", self.clip])
            client.assert_not_called()
        first = save(p, self.clip, b"first", "image/png")
        second = save(p, self.clip, b"second", "image/jpeg")
        self.assertEqual(p.guide(self.clip, "motion")[1], first)
        self.assertEqual(first.read_bytes(), b"first")
        self.assertEqual(second.name, "010_speaker_still_v002.jpeg")

    def test_invalid_marks_stop_before_credentials(self):
        self.project.takes[self.clip]["marks"] = [[0, 0], [2, 1], [3, 0.5]]
        with patch("automation.lipsync.lookup") as lookup:
            from automation.lipsync import sync

            with self.assertRaises(ValueError):
                sync(self.project, self.clip)
            lookup.assert_not_called()

    def test_worked_example(self):
        pilot = runpy.run_path(str(ROOT / "productions/the_inheritance/film.py"))[
            "film"
        ]
        self.assertEqual(len(pilot.references(pilot.wide)), 6)
        self.assertEqual(pilot.audio(pilot.wide), pilot.audio("010_old_king"))
        self.assertEqual(sum(b - a for a, b in pilot.cuts.values()), 986)
        self.assertNotEqual(pilot.out, self.project.out)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg"
    )
    def test_template_renders_isolated_movie(self):
        p = self.project
        source = p.video(self.clip)
        source.parent.mkdir(parents=True)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=180x320:rate=30:duration=3",
                "-c:v",
                "libx264",
                source,
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:sample_rate=48000:duration=3",
                "-c:a",
                "pcm_f32le",
                p.audio(self.clip),
            ],
            check=True,
        )
        p.cli(["assemble"])
        movie = p.out / "edit/second_story_sketch_v001.mp4"
        info = json.loads(
            subprocess.check_output(
                ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie]
            )
        )
        video, audio = info["streams"]
        self.assertEqual(
            (video["width"], video["height"], int(video["nb_frames"])), (1080, 1920, 90)
        )
        self.assertEqual(float(audio["duration"]), 3)
