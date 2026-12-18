"""Render a five-second camera orbit around the acting rig."""

from pathlib import Path
from math import cos, sin, pi
import bpy
from mathutils import Vector
import subprocess

out = Path("out/princess_study/010_green").resolve()
bpy.ops.wm.open_mainfile(filepath=str(out / "youngest_v001.blend"))
s = bpy.context.scene
s.render.resolution_x = 360
s.render.resolution_y = 540
s.cycles.samples = 5
cam = s.camera
with subprocess.Popen(
    [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "image2pipe",
        "-framerate",
        "12",
        "-i",
        "-",
        "-vf",
        "scale=720:1080:flags=neighbor",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "15",
        "-movflags",
        "+faststart",
        out / "turntable_v001.mp4",
    ],
    stdin=subprocess.PIPE,
) as proc:
    for i in range(60):
        s.frame_set(min(48, 1 + 2 * i))
        angle = 2 * pi * i / 60
        cam.location = (sin(angle) * 14, -cos(angle) * 14, 4.4)
        cam.rotation_euler = (
            (Vector((0, 0, 3.36)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        )
        s.render.filepath = str(out / "turn.png")
        bpy.ops.render.render(write_still=True)
        proc.stdin.write((out / "turn.png").read_bytes())
if proc.returncode:
    raise SystemExit(proc.returncode)
(out / "turn.png").unlink()
