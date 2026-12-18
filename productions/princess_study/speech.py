"""Bake the chosen line as editable Speak keys in a new study file."""

import csv
from pathlib import Path
import bpy

folder = Path("out/princess_study/010_green").resolve()
voice = Path("productions/the_inheritance/audio/lines/040_third_daughter.wav").resolve()
source = Path(
    "out/the_inheritance/040_third_daughter/040_third_daughter_mouth_v001.csv"
)
target = folder / "youngest_speech_v001.blend"
if target.exists():
    raise SystemExit("Choose a new output version first")
with source.open() as f:
    rows = list(csv.DictReader(f))
bpy.ops.wm.open_mainfile(filepath=str(folder / "youngest_v001.blend"))
scene = bpy.context.scene
key = bpy.data.objects["Painted face"].data.shape_keys
action = key.animation_data.action
channel = 'key_blocks["Speak"].value'
action.fcurves.remove(action.fcurves.find(channel))
curve = action.fcurves.new(channel)
fps = scene.render.fps / scene.render.fps_base
for row in rows:
    start = 1 + fps * float(row["start_seconds"])
    end = 1 + fps * float(row["end_seconds"])
    value = float(row["suggested_open"])
    for t in (start, end - min(0.9, (end - start) / 2)):
        point = curve.keyframe_points.insert(t, value)
        point.interpolation = "LINEAR"
curve.update()
scene.frame_end = round(end) - 1
strip = scene.sequence_editor_create().sequences.new_sound(
    "Youngest princess", str(voice), 1, 1
)
scene.frame_end = strip.frame_final_end - 1
scene.frame_set(1)
scene.render.use_sequencer = False
scene.sync_mode = "AUDIO_SYNC"
scene.camera.data.ortho_scale = 2.9
scene.camera.location = (0, -12, 5.6)
from mathutils import Vector

scene.camera.rotation_euler = (
    (Vector((0, 0, 5.6)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(target))
bpy.ops.wm.open_mainfile(filepath=str(target))
scene = bpy.context.scene
action = bpy.data.objects["Painted face"].data.shape_keys.animation_data.action
points = action.fcurves.find(channel).keyframe_points
print(
    "CHECK",
    len(points),
    scene.frame_end,
    bool(scene.sequence_editor.sequences[0].sound.packed_file),
    max(p.co.y for p in points),
)
