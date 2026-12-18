"""Local Inheritance motion test, 24 fps. Run track.py first."""

import json
import sys
from pathlib import Path

import bpy as b
from mathutils import Quaternion, Vector
from resting_hands import rest_hands

out = Path(sys.argv[1]).resolve()
take = json.loads((out / "tracking.json").read_text())
b.ops.wm.open_mainfile(
    filepath=str(Path("out/cast_study/000_stage/v004.blend").resolve())
)
scene = b.context.scene
shot = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "blue"
actor = "shah" if shot == "wide" else shot
group = b.data.collections[actor]
rig = next(o for o in group.objects if o.type == "ARMATURE")
for g in ("shah", "red", "green", "blue"):
    if g == actor:
        continue
    b.data.collections[g].hide_render = shot != "wide"
    if shot == "wide":
        listener = next(
            o for o in b.data.collections[g].objects if o.type == "ARMATURE"
        )
        scene.frame_set(1)
        listener.animation_data_clear()
        for frame, amount in [(1, 0), (41, 0.055), (90, -0.035)]:
            head = listener.pose.bones["head"]
            head.rotation_quaternion = Quaternion(
                (1, 0, 0), amount * (1 if g == "blue" else -1)
            )
            head.keyframe_insert(data_path="rotation_quaternion", frame=frame)

rig.animation_data_clear()
for p in rig.pose.bones:
    if actor != "shah" or not p.name.startswith(("upperleg", "lowerleg")):
        p.rotation_quaternion = Quaternion()
face = next(o for o in group.objects if o.name.startswith("Painted face"))
keys = face.data.shape_keys.key_blocks
# A narrow dark inner lip follows the same captured opening as the face.
# Bind to the original head so the mouth follows every turn.
verts = []
for i in range(-6, 7):
    x = i * 0.021
    w = 1 - (i / 6) ** 2
    for z in (5.36 - 0.003 * w, 5.36 + 0.003 * w):
        verts.append((x, -0.504 + 1.67 * x * x, z + 0.025 * (1 - w)))
mouth = b.data.meshes.new("Inner lip")
mouth.from_pydata(verts, [], [(i, i + 2, i + 3, i + 1) for i in range(0, 24, 2)])
lip = b.data.objects.new("Inner lip", mouth)
group.objects.link(lip)
lip.parent = rig
lip.vertex_groups.new(name="head").add(list(range(len(verts))), 1, "REPLACE")
lip.modifiers.new("Skin", "ARMATURE").object = rig
mat = b.data.materials.new("Inside mouth")
mat.diffuse_color = (0.061, 0.009, 0.011, 1)
mouth.materials.append(mat)
lip.shape_key_add(name="Basis")
opening = lip.shape_key_add(name="Opening")
for i, pt in enumerate(opening.data):
    w = 1 - ((i // 2 - 6) / 6) ** 2
    pt.co.z += w * (-0.105 if i % 2 == 0 else -0.009)
    pt.co.y -= 0.013 * w
scene.frame_end = take["n"]
scene.render.fps = take["fps"]
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.cycles.samples = 4
scene.render.use_persistent_data = True
cam = scene.camera
cam.location = (-1.32, 1, 1.25)
cam.rotation_euler = (
    (Vector((0.72, 1, 1.205)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.lens = 66
if shot == "wide":
    cam.location = (-1.67, -5.75, 1.71)
    target = (-0.18, 1, 1.15)
    cam.data.lens = 39
    scene.frame_start = 19
    scene.frame_end = 90
elif shot == "shah":
    cam.location = (0.72, 1, 1.46)
    target = (-1.32, 1, 1.10)
    cam.data.lens = 53
    scene.frame_start = 91
else:
    if actor == "red":
        rig.location.y = 2.42
    target = tuple(rig.location[:2]) + (1.205,)
    cam.data.lens = (
        (60 if actor == "red" else 66) * (Vector(target) - cam.location).length / 2.04
    )
    rig.rotation_euler.z = (
        (cam.location - Vector(target)).to_track_quat("-Y", "Z").to_euler().z
    )
cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
if "--metal" in sys.argv:
    prefs = b.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "METAL"
    scene.cycles.device = "GPU"
    scene.cycles.denoising_use_gpu = True
    scene.cycles.denoising_prefilter = "FAST"
    scene.cycles.denoising_quality = "BALANCED"
data = take["data"]


def clip(v):
    return max(0, min(1, v))


def turn(name, q):
    p = rig.pose.bones[name]
    rest = p.bone.matrix_local.to_quaternion()
    p.rotation_quaternion = rest.inverted() @ q @ rest
    p.keyframe_insert(data_path="rotation_quaternion", frame=i + 1)


def rest_dir(name):
    bone = rig.data.bones[name]
    return (bone.tail_local - bone.head_local).normalized()


X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
if actor == "green":
    rest_hands(rig)
for i in range(take["n"]):
    a = {k: v[i] for k, v in data.items()}
    for k, weight in [
        ("Speak", clip((a["jaw"] - 0.024) * 1.95)),
        ("Blink", clip((0.135 - a["eye"]) * 13)),
    ]:
        keys[k].value = weight
        keys[k].keyframe_insert(data_path="value", frame=i + 1)
    opening.value = keys["Speak"].value
    opening.keyframe_insert(data_path="value", frame=i + 1)
    turn("spine02", Quaternion(Y, (a["lean"] - 0.045) * 0.48))
    turn(
        "head",
        Quaternion(Z, (a["yaw"] - 0.1) * 0.88)
        @ Quaternion(Y, (a["roll"] - 0.09) * 0.75)
        @ Quaternion(
            X,
            (-0.12 if actor == "shah" else 0.08)
            + (a["pitch"] - sorted(data["pitch"])[take["n"] // 2]) * 0.45,
        ),
    )
    if actor == "green":
        continue
    for side, s in [("L", 1), ("R", -1)]:
        upper = "upperarm01." + side
        lower = "lowerarm01." + side
        dx = a[side + "elbowx"]
        dy = a[side + "elbowy"]
        # Use projected joints with a forward depth prior for bent elbows.
        uq = rest_dir(upper).rotation_difference(Vector((dx, -0.22, -dy)))
        turn(upper, uq)
        v = Vector((a[side + "wristx"] - dx, -0.5, dy - a[side + "wristy"]))
        lq = (uq @ rest_dir(lower)).rotation_difference(v) @ uq
        turn(lower, uq.inverted() @ lq)
        direction = Vector((-0.22 * s, -0.24, 0.76))
        hand = "wrist." + side
        turn(
            hand,
            lq.inverted() @ (lq @ rest_dir(hand)).rotation_difference(direction) @ lq,
        )
        curl = clip((2.05 - a.get(side + "curl", 1.5)) / 1.24)
        for digit in range(2, 6):
            for joint in (1, 2, 3):
                turn(f"finger{digit}-{joint}.{side}", Quaternion(Z, -s * curl * 1.14))
scene.render.filepath = str(out / "frames") + "/"
if "--pose-check" in sys.argv:
    scene.frame_set(58)
    for j, angle in enumerate([0, 1.1, -1.1]):
        target = rig.matrix_world @ Vector((0, -0.65, 3.60))
        cam.location = target + Quaternion((0, 0, 1), angle) @ (
            rig.rotation_euler.to_matrix() @ Vector((0, -1.42, 0.32))
        )
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 68
        scene.render.resolution_x = 580
        scene.render.resolution_y = 390
        scene.render.filepath = str(out / f"hands{j}.png")
        b.ops.render.render(write_still=True)
elif "--preview" in sys.argv:
    for frame in [50] if shot == "wide" else [135] if shot == "shah" else [58]:
        scene.frame_set(frame)
        scene.render.filepath = str(out / f"{shot}_test{frame}.png")
        b.ops.render.render(write_still=True)
else:
    scene.frame_set(scene.frame_start)
    b.ops.wm.save_as_mainfile(filepath=str(out / f"{shot}.blend"))
    b.ops.render.render(animation=True)
