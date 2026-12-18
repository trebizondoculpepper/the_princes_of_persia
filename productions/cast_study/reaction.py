"""Facial-only hold. Stagger the sisters' sideways glances for the final beat."""

import json
import sys
from pathlib import Path

import bpy as b
from mathutils import Quaternion, Vector
from resting_hands import rest_hands
from timeline import REACTIONS

out = Path(sys.argv[1]).resolve()
b.ops.wm.open_mainfile(
    filepath=str(Path("out/cast_study/000_stage/v004.blend").resolve())
)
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
    (Vector((0.72, 1, 1.135)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.lens = 32


def ramp(i, start, duration):
    t = min(1, max(0, (i - start) / duration))
    return t * t * (3 - 2 * t)


def frowning_lips(face, group, rig):
    # Sample adjacent skin in place of the permanently smiling painted lips.
    mesh = face.data
    layer = mesh.uv_layers.active.data
    for loop in mesh.loops:
        row, col = divmod(loop.vertex_index, 17)
        if 1 <= row <= 4 and abs(col - 8) < 6:
            edge = 2 if loop.index // 4 % 16 < 8 else 14
            ref = next(l.index for l in mesh.loops if l.vertex_index == 17 * row + edge)
            layer[loop.index].uv.x = layer[ref].uv.x
    verts = []
    for i in range(-8, 9):
        t = i / 8
        x = t * 0.215
        for sign in [-1, 1]:
            verts.append(
                (
                    x,
                    -0.507 + 1.55 * x * x,
                    5.382 + 0.027 * t * t + sign * (0.031 - 0.018 * t * t),
                )
            )
    lip = b.data.meshes.new("Closed lips")
    lip.from_pydata(verts, [], [(i, i + 2, i + 3, i + 1) for i in range(0, 32, 2)])
    ob = b.data.objects.new("Expression", lip)
    group.objects.link(ob)
    ob.parent = rig
    ob.vertex_groups.new(name="head").add(list(range(len(verts))), 1, "REPLACE")
    ob.modifiers.new("Skin", "ARMATURE").object = rig
    mat = b.data.materials.new("Rose")
    mat.diffuse_color = (0.142, 0.024, 0.023, 1)
    lip.materials.append(mat)
    ob.shape_key_add(name="Basis")
    down = ob.shape_key_add(name="Frown")
    for j, p in enumerate(down.data):
        t = (j // 2 - 8) / 8
        p.co.z += 0.027 - 0.136 * t * t
        p.co.y += 0.028 * t * t
    brow = face.shape_key_add(name="Furrow")
    for j, p in enumerate(brow.data):
        row, col = divmod(j, 17)
        if row == 9:
            p.co.z += max(-0.097, min(0.04, (abs(col - 8) - 5) * 0.029))
    return down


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
    rig.location = (0.72 if idx != 1 else 0.87, 1 + (1 - idx) * 0.426, 0.01)
    rig.rotation_euler.z = -1.571 + (1 - idx) * 0.11
    face = next(o for o in group.objects if o.name.startswith("Painted face"))
    keys = face.data.shape_keys.key_blocks
    if idx < 2:
        down = frowning_lips(face, group, rig)
        for j, v in enumerate(keys["LookLeft"].data):
            if j // 17 in (6, 7, 8):
                v.co.x += 0.034 * max(0, 1 - abs(abs(j % 17 - 8) - 4) / 3)
    else:
        for j, v in enumerate(keys["Smile"].data):
            row, col = divmod(j, 17)
            if row in (2, 3, 4):
                v.co.x += (col - 8) * 0.012 * max(0, 1 - abs(col - 8) / 6)
    held = 0.0
    for i in range(scene.frame_end):
        # Mirror the recorded leftward glances into the reverse shot and
        # delay the eldest by half a beat after the middle sister.
        source = max(0, min(83, i - 16 if idx == 0 else i + 9))
        glance = min(1, max(0, (baseline - iris[source]) * 7))
        if idx < 2:
            held = max(held, glance)
            glance = 0.88 * held + 0.12 * glance
            scowl = 0.65 + 0.35 * ramp(i, 29 if idx == 0 else 16, 10)
            down.value = scowl
            down.keyframe_insert(data_path="value", frame=i + 1)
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
                    "Smile": 0.18 + 0.82 * ramp(i, 17, 33),
                    "Speak": 0.12 * ramp(i, 20, 21),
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
    b.ops.render.render(animation=True)
