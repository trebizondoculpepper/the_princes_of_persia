"""Facial-only hold. Stagger the sisters' sideways glances for the final beat."""

import json
import sys
from pathlib import Path

import bpy as b
from lip_rig import bind_lips
from mathutils import Quaternion, Vector
from resting_hands import rest_hands
from timeline import REACTIONS

out = Path(sys.argv[1]).resolve()
stage = (
    Path(sys.argv[sys.argv.index("--stage") + 1])
    if "--stage" in sys.argv
    else Path("out/cast_study/000_stage/v004.blend")
)
b.ops.wm.open_mainfile(filepath=str(stage.resolve()))
scene = b.context.scene
scene.render.fps = 24
scene.frame_end = 84
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.cycles.samples = 4
if "--metal" in sys.argv:
    prefs = b.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.denoising_quality = "BALANCED"
scene.render.use_persistent_data = True
b.data.collections["shah"].hide_render = True
cam = scene.camera
cam.location = (-1.32, 1, 1.25)
cam.rotation_euler = (
    (Vector((0.72, 1, 1.343)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.lens = 39.5

# The blue princess leads the reaction with a stronger glance at her sister.
glance_gain = {"blue": 9}
eye_shift = {"blue": 0.055}


def furrow(face):
    brow = face.shape_key_add(name="Furrow")
    for j, p in enumerate(brow.data):
        row, col = divmod(j, 17)
        if row == 9:
            p.co.z += max(-0.097, min(0.04, (abs(col - 8) - 5) * 0.029))


for idx, name in enumerate(REACTIONS):
    iris = json.loads((out / (name + "_react") / "iris.json").read_text())["horizontal"]
    baseline = sum(iris[:8]) / 8

    data = json.loads((out / (name + "_react") / "tracking.json").read_text())["data"]
    group = b.data.collections[name]
    rig = next(o for o in group.objects if o.type == "ARMATURE")
    rig.animation_data_clear()
    for side, s in [("L", 1), ("R", -1)]:
        for bone, axis, angle in [
            ("upperarm01.", (0, 1, 0), s * 0.47),
            ("lowerarm01.", (0, 0, 1), -s * 1.29),
        ]:
            arm = rig.pose.bones[bone + side]
            q = arm.bone.matrix_local.to_quaternion()
            arm.rotation_quaternion = q.inverted() @ Quaternion(axis, angle) @ q
    if name == "green":
        rest_hands(rig)
    rig.location = (0.72 if idx != 1 else 0.92, 1 + (1 - idx) * 0.36, 0.01)
    rig.rotation_euler.z = -1.571 + (1 - idx) * 0.11
    face = next(o for o in group.objects if o.name.startswith("Painted face"))
    keys = face.data.shape_keys.key_blocks
    curves = bind_lips(out / (name + "_react") / "lips.json", name, face, group, rig)
    if idx < 2:
        furrow(face)
        shift = eye_shift.get(name, 0.034)
        for j, v in enumerate(keys["LookLeft"].data):
            if j // 17 in (6, 7, 8):
                v.co.x += shift * max(0, 1 - abs(abs(j % 17 - 8) - 4) / 3)
    held = 0.0
    for i in range(scene.frame_end):
        # Mirror the recorded leftward glances into the reverse shot and
        # delay the eldest by half a beat after the middle sister.
        source = max(0, min(83, i - 16 if idx == 0 else i + 9))
        glance = min(1, max(0, (baseline - iris[source]) * glance_gain.get(name, 7)))
        if idx < 2:
            held = max(held, glance)
            glance = 0.88 * held + 0.12 * glance
            scowl = min(
                0.84, 0.12 - 6 * (curves["Corner.L"][i] + curves["Corner.R"][i])
            )
        weights = {"Blink": min(1, max(0, (0.124 - data["eye"][i]) * 16))}
        if idx < 2:
            weights.update(
                {
                    "LookLeft": glance,
                    "Furrow": scowl,
                }
            )
        else:
            weights.update(
                {
                    "LookLeft": max(0, (iris[i] - baseline) * 3),
                    "LookRight": max(0, (baseline - iris[i]) * 3),
                }
            )
        for k, w in weights.items():
            keys[k].value = w
            keys[k].keyframe_insert(data_path="value", frame=i + 1)
dest = out / "reaction"
dest.mkdir(exist_ok=True)
if "--preview" in sys.argv:
    for frame in (1, 61):
        scene.frame_set(frame)
        scene.render.filepath = str(dest / f"test{frame}.png")
        b.ops.render.render(write_still=True)
else:
    scene.render.filepath = str(dest / "frames") + "/"
    b.ops.wm.save_as_mainfile(filepath=str(dest / "reaction.blend"))
    if "--bake-only" not in sys.argv:
        b.ops.render.render(animation=True)
