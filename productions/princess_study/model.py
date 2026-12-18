"""Local pale-green princess study. Run from repo root with Blender Python."""

from argparse import ArgumentParser
from pathlib import Path
from math import sin, cos, pi, radians
import subprocess
import bpy as b
from mathutils import Vector
import numpy as np

b.ops.wm.read_factory_settings(use_empty=True)
scene = b.context.scene
b.context.preferences.filepaths.save_version = 0
parser = ArgumentParser(description=__doc__)
parser.add_argument(
    "--output-dir", type=Path, default=Path("out/princess_study/010_green")
)
parser.add_argument("--replace-study", action="store_true")
args = parser.parse_args()
out = args.output_dir.resolve()
if (out / "youngest_v001.glb").exists() and not args.replace_study:
    raise SystemExit("Use --replace-study to rebuild this study")
out.mkdir(parents=True, exist_ok=True)


def material(name, h):
    m = b.data.materials.new(name)
    m.use_nodes = True
    c = tuple((x / 255) ** 2.2 for x in bytes.fromhex(h)) + (1,)
    m.diffuse_color = c
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = c
    bs.inputs["Roughness"].default_value = 0.83
    return m


sage, leaf, cream, ivory, gold, bronze, hair, skin, shoe, paint, rose = [
    material(*x.split())
    for x in (
        "Sage a0b898",
        "Fold 638477",
        "Silk e9ce98",
        "Veil ede1ce",
        "Braid d9a452",
        "Sash 985633",
        "Hair 392131",
        "Skin e9a775",
        "Leather 663e36",
        "Face ffffff",
        "Lip 753537",
    )
]
tex = out / "face.png"
subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-i",
        "productions/princess_study/shots/approved/portrait.jpeg",
        "-vf",
        "scale=600:-2,crop=320:360:140:234",
        "-frames:v",
        "1",
        tex,
    ],
    check=True,
)
im = b.data.images.load(str(tex))
im.pack()
t = paint.node_tree.nodes.new("ShaderNodeTexImage")
t.image = im
t.interpolation = "Closest"
paint.node_tree.links.new(
    t.outputs[0], paint.node_tree.nodes.get("Principled BSDF").inputs[0]
)

glove = material("Ivory woven silk", "dccab1")
glove_nodes = glove.node_tree
glove_shader = glove_nodes.nodes.get("Principled BSDF")
glove_shader.inputs["Roughness"].default_value = 0.72
weave_image = b.data.images.new("Ivory silk weave", width=128, height=128, alpha=False)
phase = np.arange(128) * (2 * pi * 16 / 128)
threads = np.sin(phase)[None, :] * np.sin(phase)[:, None]
pixels = np.ones((128, 128, 4), dtype=np.float32)
pixels[:, :, :3] = (0.85 + 0.035 * threads[:, :, None]) * np.array([1, 0.91, 0.79])
weave_image.pixels.foreach_set(pixels.ravel())
weave_image.pack()
weave = glove_nodes.nodes.new("ShaderNodeTexImage")
weave.image = weave_image
glove_nodes.links.new(weave.outputs["Color"], glove_shader.inputs["Base Color"])
meshes = []


def mesh(name, v, f, m, bone="root", uv=None):
    d = b.data.meshes.new(name)
    d.from_pydata(v, [], f)
    d.update()
    o = b.data.objects.new(name, d)
    scene.collection.objects.link(o)
    d.materials.append(m)
    if uv:
        layer = d.uv_layers.new()
        for l in d.loops:
            layer.data[l.index].uv = uv[l.vertex_index]
    if bone:
        meshes.append((o, bone))
    return o


def grid(name, rows, m, bone="root", wrap=False, uv=None):
    n = len(rows[0])
    faces = []
    for j in range(len(rows) - 1):
        for i in range(n if wrap else n - 1):
            k = j * n + i
            q = j * n + (i + 1) % n
            faces.append((k, q, q + n, k + n))
    if wrap:
        faces.extend(
            [
                tuple(reversed(range(n))),
                tuple(range((len(rows) - 1) * n, len(rows) * n)),
            ]
        )
    return mesh(name, sum(rows, []), faces, m, bone, uv)


def rings(name, profiles, m, bone="root", n=12):
    return grid(
        name,
        [
            [
                (x + a * sin(i * 2 * pi / n), y - c * cos(i * 2 * pi / n), z)
                for i in range(n)
            ]
            for z, a, c, x, y in profiles
        ],
        m,
        bone,
        True,
    )


def dress(name, profiles, m, bone="root", n=12):
    return rings(name, [(z, a, c, 0, y) for z, a, c, y in profiles], m, bone, n)


def gem(name, p, r, m, bone="root", n=6):
    x, y, z = p
    a, c, h = r
    return rings(
        name,
        [(z + h * k, a * w, c * w, x, y) for k, w in [(-1, 0.23), (0, 1), (1, 0.23)]],
        m,
        bone,
        n,
    )


def strip(name, pts, width, m, bone="root"):
    return grid(
        name, [[(x - width, y, z), (x + width, y, z)] for x, y, z in pts], m, bone
    )


dress(
    "Underdress",
    [(0.22, 1.03, 0.77, 0), (0.34, 1.03, 0.77, 0), (3.62, 0.45, 0.34, 0)],
    cream,
    n=16,
)
dress("Gold hem", [(0.23, 1.04, 0.78, 0), (0.29, 1.04, 0.78, 0)], gold, n=16)
profile = [
    (0.48, 1.09, 0.82, 0.02),
    (0.65, 1.07, 0.81, 0.02),
    (2.28, 0.75, 0.56, 0),
    (3.49, 0.47, 0.375, 0),
    (3.65, 0.46, 0.39, 0),
    (4.24, 0.61, 0.44, 0),
    (4.67, 0.69, 0.35, 0),
    (4.8, 0.43, 0.28, 0),
]


def robe(z, a, c, y, u):
    return a * sin(u), y - c * cos(u), z


angles = [0.29, 0.345, 0.7, 1.04, 1.4, 1.77, 2.1, 2.44, 2.8, pi]
for sign in [-1, 1]:
    grid(
        "Robe",
        [[robe(*row, sign * u) for u in angles[::sign]] for row in profile],
        sage,
    )
    grid(
        "Edging",
        [
            [robe(z, a + 0.008, c + 0.008, y, sign * u) for u in [0.287, 0.34][::sign]]
            for z, a, c, y in profile
        ],
        gold,
    )
    for z, a, c, y in profile[:1]:
        grid(
            "Hem",
            [
                [
                    robe(z + dz, a + 0.009, c + 0.009, y, sign * u)
                    for u in angles[::sign]
                ]
                for dz in [0, 0.045]
            ],
            gold,
        )
    gem("Slipper", (sign * 0.37, -0.17, 0.145), (0.265, 0.49, 0.145), shoe)
    for i in range(7):
        z = 0.8 + i * 0.39
        a = 1.045 - (z - 0.8) * 0.21
        gem(
            "Embroidery",
            (sign * 0.4 * a, -0.71 * a, z),
            (0.043, 0.036, 0.082),
            cream,
            n=4,
        )
dress(
    "Bodice",
    [(3.52, 0.27, 0.38, 0), (4.25, 0.35, 0.46, 0), (4.71, 0.39, 0.36, 0)],
    cream,
)
dress(
    "Waist sash",
    [(3.38, 0.53, 0.398, 0), (3.55, 0.51, 0.39, 0), (3.67, 0.5, 0.38, 0)],
    bronze,
)
dress("Woven band", [(3.45, 0.535, 0.404, 0), (3.56, 0.525, 0.4, 0)], gold)
gem("Clasp", (0, -0.404, 3.51), (0.15, 0.064, 0.15), gold)
gem("Jade", (0, -0.466, 3.51), (0.075, 0.04, 0.084), leaf)
dress("Neck", [(4.64, 0.25, 0.24, 0), (5.45, 0.225, 0.233, 0)], skin)
dress(
    "Shawl",
    [
        (4.53, 0.49, 0.45, 0.028),
        (4.68, 0.79, 0.465, 0.05),
        (4.91, 0.53, 0.36, 0.056),
        (5.02, 0.37, 0.31, 0.07),
    ],
    ivory,
)
dress("Shawl braid", [(4.59, 0.63, 0.47, 0.035), (4.63, 0.687, 0.484, 0.035)], gold)
dress(
    "Back veil",
    [
        (2.78, 0.68, 0.15, 0.61),
        (3.7, 0.8, 0.22, 0.53),
        (4.73, 0.83, 0.32, 0.36),
        (5.69, 0.58, 0.34, 0.28),
    ],
    ivory,
)
bones = [
    ("root", (0, 0, 0), (0, 0, 4.8), None),
    ("head", (0, 0, 4.9), (0, 0, 6.1), "root"),
]
for s, side in [(-1, "R"), (1, "L")]:
    upper = "upper." + side
    lower = "forearm." + side
    hand = "hand." + side
    a = (s * 0.61, 0, 4.55)
    e = (s * 0.98, -0.04, 3.69)
    w = (s * 1.25, -0.31, 2.99)
    bones.extend(
        [
            (upper, a, e, "root"),
            (lower, e, w, upper),
            (hand, w, (s * 1.31, -0.4, 2.62), lower),
        ]
    )

    def arm(name, rows, m, bone):
        return rings(name, [(z, r, r, s * x, y) for z, r, x, y in rows], m, bone, 8)

    arm("Sleeve", [(3.56, 0.155, 0.99, -0.04), (4.45, 0.22, 0.65, 0)], cream, upper)
    arm(
        "Mantle",
        [(3.99, 0.32, 0.875, 0), (4.49, 0.28, 0.635, 0), (4.68, 0.168, 0.58, 0)],
        sage,
        upper,
    )
    arm("Sleeve braid", [(3.98, 0.326, 0.875, 0), (4.06, 0.322, 0.843, 0)], gold, upper)
    arm(
        "Silk",
        [
            (2.96, 0.21, 1.25, -0.31),
            (3.64, 0.18, 0.98, -0.04),
            (3.8, 0.135, 0.93, -0.02),
        ],
        cream,
        lower,
    )
    arm("Cuff", [(2.94, 0.216, 1.25, -0.31), (3.05, 0.215, 1.214, -0.27)], gold, lower)
    # Shape the thumb into the inner edge of the mitten's continuous surface.
    mitten_profiles = [
        (2.56, 0.018, 0.028, 1.34, -0.39, 0),
        (2.59, 0.065, 0.087, 1.34, -0.39, 0),
        (2.65, 0.089, 0.115, 1.33, -0.38, 0),
        (2.73, 0.098, 0.125, 1.31, -0.37, 0.03),
        (2.81, 0.104, 0.121, 1.29, -0.36, 0.088),
        (2.87, 0.1, 0.109, 1.28, -0.35, 0.06),
        (2.93, 0.083, 0.094, 1.26, -0.33, 0.014),
        (3.03, 0.084, 0.084, 1.24, -0.3, 0),
    ]
    sides = 16
    rows = []
    for z, width, depth, x, y, thumb in mitten_profiles:
        row = []
        for i in range(sides):
            angle = 2 * pi * i / sides
            inward = max(0, -s * sin(angle)) ** 6
            row.append(
                (
                    s * x + width * sin(angle) - s * thumb * inward,
                    y - depth * cos(angle) - 0.22 * thumb * inward,
                    z,
                )
            )
        rows.append(row)
    glove_uv = [
        (i / sides, (z - 2.56) / 0.47)
        for z, *_ in mitten_profiles
        for i in range(sides)
    ]
    mitten = grid("Silk mitten", rows, glove, hand, wrap=True, uv=glove_uv)
    uv_data = mitten.data.uv_layers.active.data
    for polygon in mitten.data.polygons:
        if len(polygon.vertices) == 4:
            polygon.use_smooth = True
            if polygon.index % sides == sides - 1:
                for loop_index in polygon.loop_indices:
                    if uv_data[loop_index].uv.x == 0:
                        uv_data[loop_index].uv.x = 1
# Face is a convex grid with a projected UV portrait and an articulated lip seam.
rows = []
uv = []
for py, w, depth in [
    (245, 15, 0.33),
    (232, 36, 0.43),
    (217, 50, 0.46),
    (208, 55, 0.471),
    (206, 56, 0.473),
    (204, 57, 0.475),
    (186, 63, 0.49),
    (157, 65, 0.5),
    (149, 66, 0.502),
    (140, 67, 0.504),
    (117, 70, 0.5),
    (89, 65, 0.467),
    (68, 52, 0.4),
]:
    row = []
    for k in range(-5, 6):
        u = k / 5
        nose = (0.118 if py == 186 else 0.045 if py == 161 else 0) * max(
            0, 1 - abs(u) * 4
        )
        row.append(
            (u * w * 0.0071, -depth + 0.315 * u * u - nose, 5.8 + (150 - py) * 0.0071)
        )
        uv.append(((161 + u * w) / 320, 1 - py / 360))
    rows.append(row)
face = grid("Painted face", rows, paint, "head", uv=uv)
face.shape_key_add(name="Basis")
for name in ["Blink", "Speak"]:
    key = face.shape_key_add(name=name)
    for i, pt in enumerate(key.data):
        j, k = divmod(i, 11)
        if name == "Blink" and 1 <= abs(k - 5) <= 4:
            if j == 7:
                pt.co.z += 0.048
            if j == 9:
                pt.co.z -= 0.056
        if name == "Speak" and j <= 3:
            pt.co.z -= 0.077 * max(0, 1 - abs(k - 5) / 4)
dress(
    "Hair",
    [
        (5.20, 0.26, 0.26, 0.07),
        (5.54, 0.488, 0.45, 0.036),
        (6.06, 0.537, 0.46, 0.04),
        (6.36, 0.379, 0.355, 0.065),
        (6.48, 0.1, 0.1, 0.04),
    ],
    hair,
    "head",
)
# Arched hood, opening onto the painted face.
hood = [
    (-0.59, 4.78),
    (-0.57, 5.52),
    (-0.55, 6.04),
    (-0.42, 6.32),
    (-0.22, 6.48),
    (0, 6.56),
    (0.22, 6.48),
    (0.42, 6.32),
    (0.55, 6.04),
    (0.57, 5.52),
    (0.59, 4.78),
]
grid(
    "Hood",
    [
        [(x * scale, y, 5.67 + (z - 5.67) * scale) for x, z in hood]
        for y, scale in [
            (-0.29, 0.94),
            (-0.32, 1.055),
            (0.14, 1.09),
            (0.48, 0.98),
            (0.61, 0.69),
            (0.62, 0.01),
        ]
    ],
    ivory,
    "head",
)
for s in [-1, 1]:
    pts = [
        (s * x, y, z)
        for x, y, z in [
            (0.395, -0.35, 4.73),
            (0.538, -0.29, 5.21),
            (0.496, -0.271, 5.78),
            (0.445, -0.35, 6.124),
            (0.312, -0.45, 6.25),
            (0.15, -0.475, 6.355),
            (0, -0.47, 6.39),
        ]
    ]
    grid(
        "Temple",
        [[(x, y, z), (x + s * 0.115, y + 0.018, z + 0.085)] for x, y, z in pts],
        gold,
        "head",
    )
    strip(
        "Silk border",
        [(x + s * 0.11, y - 0.004, z + 0.07) for x, y, z in pts],
        0.04,
        ivory,
        "head",
    )
    gem("Pendant", (s * 0.436, -0.365, 5.458), (0.049, 0.042, 0.133), gold, "head")
    gem("Pearl", (s * 0.436, -0.365, 5.31), (0.037, 0.037, 0.048), ivory, "head")
gem("Diadem", (0, -0.457, 6.42), (0.133, 0.032, 0.111), gold, "head")
gem("Head jewel", (0, -0.5, 6.36), (0.08, 0.04, 0.1), bronze, "head")
rig = b.data.objects.new("Princess", b.data.armatures.new("Acting rig"))
scene.collection.objects.link(rig)
b.context.view_layer.objects.active = rig
b.ops.object.mode_set(mode="EDIT")
for name, a, c, parent in bones:
    bone = rig.data.edit_bones.new(name)
    bone.head = a
    bone.tail = c
    if parent:
        bone.parent = rig.data.edit_bones[parent]
b.ops.object.mode_set(mode="OBJECT")
for o, bone in meshes:
    o.parent = rig
    o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1, "REPLACE")
    o.modifiers.new("Actor", "ARMATURE").object = rig
    o.select_set(True)
rig.select_set(True)
print("tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o, _ in meshes))
from mathutils import Quaternion


def pose(frame, amt, blink, talk):
    for name, axis, angle in [
        ("upper.R", (0, 1, 0), 0.32),
        ("forearm.R", (1, 0, 0), -1.84),
        ("hand.R", (0, 0, 1), 0.52),
        ("head", (0, 0, 1), -0.34),
    ]:
        bone = rig.pose.bones[name]
        rest = bone.bone.matrix_local.to_quaternion()
        bone.rotation_mode = "QUATERNION"
        bone.rotation_quaternion = (
            rest.inverted() @ Quaternion(axis, amt * angle) @ rest
        )
        bone.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    for name, value in [("Blink", blink), ("Speak", talk)]:
        shape = face.data.shape_keys.key_blocks[name]
        shape.value = value
        shape.keyframe_insert(data_path="value", frame=frame)


scene.frame_start = 1
scene.frame_end = 48
scene.render.fps = 24
for state in [
    (1, 0, 0, 0),
    (7, 0.1, 0, 0),
    (9, 0.18, 1, 0),
    (11, 0.28, 0, 0.65),
    (16, 0.65, 0, 0.12),
    (21, 0.94, 0, 1),
    (26, 1, 0, 0),
    (31, 0.97, 0, 0.76),
    (35, 0.82, 0, 0.04),
    (43, 0.16, 0, 0),
    (48, 0, 0, 0),
]:
    pose(*state)
scene.frame_set(1)
b.ops.export_scene.gltf(
    filepath=str(out / "youngest_v001.glb"),
    export_format="GLB",
    use_selection=True,
    export_animations=True,
    export_animation_mode="SCENE",
    export_yup=True,
)
scene.world = b.data.worlds.new("Indigo")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.075,
    0.124,
    0.185,
    1,
)
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.view_settings.exposure = -0.83
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = 500
scene.render.resolution_y = 740
scene.render.resolution_percentage = 100


def point(o, at):
    o.rotation_euler = (Vector(at) - o.location).to_track_quat("-Z", "Y").to_euler()


def light(p, e, c):
    b.ops.object.light_add(type="AREA", location=p)
    o = b.context.object
    o.data.energy = e
    o.data.color = c
    o.data.size = 5
    point(o, (0, 0, 3.7))


light((-4, -6, 9), 625, (1, 0.86, 0.72))
light((4, -4, 5), 340, (0.75, 0.86, 1))
light((2, 3, 7), 610, (1, 0.83, 0.58))
b.ops.object.camera_add()
cam = b.context.object
scene.camera = cam
cam.data.type = "ORTHO"


def shot(name, x, y, z, at, h):
    cam.location = (x, y, z)
    point(cam, (0, 0, at))
    cam.data.ortho_scale = h
    scene.render.filepath = str(out / (name + ".png"))
    b.ops.render.render(write_still=True)


shot("front", 0, -15, 4.6, 3.36, 7.43)
shot("back", 8, 12, 5, 3.36, 7.43)
shot("detail", -4, -12, 5.94, 5.59, 2.8)
scene.frame_set(26)
shot("gesture", 10, -11, 5, 3.36, 7.43)
scene.frame_set(9)
shot("blink", 0, -12, 5.94, 5.59, 2.8)
scene.frame_set(21)
shot("talk", 0, -12, 5.94, 5.59, 2.8)
scene.frame_set(1)
cam.location = (-5, -13, 5)
point(cam, (0, 0, 3.36))
cam.data.ortho_scale = 7.43
b.ops.wm.save_as_mainfile(filepath=str(out / "youngest_v001.blend"))
