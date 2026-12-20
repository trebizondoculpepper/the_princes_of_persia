"""Rigged Inheritance cast. Texture coordinates use a 720 x 405 sheet grid."""

from pathlib import Path
from math import sin, cos, pi
import sys
import bpy as b
from mathutils import Vector, Quaternion
from PIL import Image

actor = sys.argv[1]
role, source = {
    "green": ("040_green", "green_daughter/green_daughter_sheet.webp"),
    "red": ("020_red", "red_daughter/wealth_princess.png"),
    "blue": ("030_blue", "blue_daughter/horse_princess.png"),
    "shah": ("010_shah", "old_king/old_king_sheet.webp"),
}[actor]
green = actor == "green"
red, blue, king = (actor == key for key in ("red", "blue", "shah"))
building = "--build-only" in sys.argv
build = Path(sys.argv[sys.argv.index("--build-only") + 1]) if building else Path("out")
out = Path(build, "cast_study", role).resolve()
out.mkdir(exist_ok=True, parents=True)
out = next(out / f"v{i:03}" for i in range(1, 1000) if not (out / f"v{i:03}").exists())
out.mkdir()
b.ops.wm.read_factory_settings(use_empty=True)
scene = b.context.scene


def material(name, h):
    m = b.data.materials.new(name)
    m.use_nodes = True
    c = tuple((x / 255) ** 2.2 for x in bytes.fromhex(h)) + (1,)
    m.diffuse_color = c
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = c
    bs.inputs["Roughness"].default_value = 0.83
    return m


gold, cream, hair, skin, shoe, ivory, bronze, ruby, teal, paint, rose = [
    material(*s.split())
    for s in (
        "Gold e1ad53",
        "Pearl ffe7bb",
        "Hair 362227",
        "Skin e5a274",
        "Leather 753d24",
        "Ivory f8e5c8",
        "Antique 985526",
        "Ruby a41e2d",
        "Turquoise 358c94",
        "Atlas ffffff",
        "Lip 64202a",
    )
]
sage = material(
    "Brocade",
    "a0b898" if green else "b02d23" if red else "264488" if blue else "da9c4f",
)
silk = material(
    "Inner silk",
    "e9ce98" if green else "57a3ad" if blue else "a53223" if red else "ba4d29",
)
# Convert WebP to a glTF-compatible lossless texture without resizing.
atlas = out / "atlas.png"
art = (
    Path("productions/princess_study/shots/approved/portrait.jpeg")
    if green
    else Path("references/characters") / source
)
Image.open(art).convert("RGB").save(atlas)
im = b.data.images.load(str(atlas))
im.pack()
node = paint.node_tree.nodes.new("ShaderNodeTexImage")
node.image = im
paint.node_tree.links.new(
    node.outputs[0], paint.node_tree.nodes["Principled BSDF"].inputs[0]
)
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


import json

base = Path("references/rigs/makehuman")
skel = json.loads((base / "default.mhskel").read_text())
weights = json.loads((base / "default_weights.mhw").read_text())["weights"]
verts = []
faces = []
part = ""
for line in (base / "base.obj").read_text().splitlines():
    if line.startswith("g "):
        part = line.split()[1]
    if line.startswith("v "):
        x, z, y = map(float, line.split()[1:])
        verts.append(Vector((x, -y, z + 8.11)) * 0.35)
    if line.startswith("f ") and part == "body":
        faces.append([int(i.split("/")[0]) - 1 for i in line.split()[1:]])


def joint(k):
    ids = skel["joints"][k]
    return sum((verts[i] for i in ids), Vector()) / len(ids)


def pivot(name, end="head"):
    return joint(skel["bones"][name][end])


rig = b.data.objects.new(actor, b.data.armatures.new("MakeHuman default"))
scene.collection.objects.link(rig)
b.context.view_layer.objects.active = rig
b.ops.object.mode_set(mode="EDIT")
for name, data in skel["bones"].items():
    bone = rig.data.edit_bones.new(name)
    bone.head = pivot(name)
    bone.tail = pivot(name, "tail")
for name, data in skel["bones"].items():
    if data["parent"]:
        rig.data.edit_bones[name].parent = rig.data.edit_bones[data["parent"]]
b.ops.object.mode_set(mode="OBJECT")


def attach(o):
    o.parent = rig
    o.modifiers.new("Puppet", "ARMATURE").object = rig


def body(name, polys):
    ids = sorted(set(i for f in polys for i in f))
    index = {v: i for i, v in enumerate(ids)}
    ob = mesh(
        name,
        [verts[i] for i in ids],
        [[index[i] for i in f] for f in polys],
        skin,
        None,
    )
    for n, pairs in weights.items():
        vg = ob.vertex_groups.new(name=n)
        for i, w in pairs:
            if i in index:
                vg.add([index[i]], w, "REPLACE")
    attach(ob)
    return ob


# The intact fitting mesh stays available underneath the wardrobe in Blender.
mannequin = body("Body | fitting reference", faces)
mannequin.hide_render = True
mannequin.hide_set(True)
hands = body(
    "Articulated hands",
    [f for f in faces if all(abs(verts[i].x) > 1.26 and verts[i].y < -0.35 for i in f)],
)
hands.select_set(True)


def uv(x, y):
    return x / 720, 1 - y / 405


def tube(name, start, end, a, c, mat, bone, n=10):
    start, end = Vector(start), Vector(end)
    rot = (end - start).to_track_quat("Z", "Y")
    return grid(
        name,
        [
            [
                p + rot @ Vector((r * cos(i * 2 * pi / n), r * sin(i * 2 * pi / n), 0))
                for i in range(n)
            ]
            for p, r in [(start, a), (end, c)]
        ],
        mat,
        bone,
        True,
    )


def chain(name, pts, r, mat, bone):
    for a, c in zip(pts, pts[1:]):
        tube(name, a, c, r, r, mat, bone, 6)


# Tailored panels use the uninterrupted brocade on the back of each turnaround.
center = 368 if blue else 360


def textile(name, rows, coords, bone):
    return grid(name, rows, paint, bone, uv=[uv(x, y) for x, y in coords])


def coat(profile, bone):
    for s in [-1, 1]:
        for j in range(2):
            rows = []
            coords = []
            for z, a, d, y, py, span in profile:
                row = []
                for k in range(9):
                    u = k / 8 if s == 1 else 1 - k / 8
                    ang = s * (0.22 + (pi - 0.22) * (j + u) / 2)
                    row.append((a * sin(ang), y - d * cos(ang), z))
                    coords.append((center + (2 * u - 1) * span, py))
                rows.append(row)
            if green:
                grid("Sage silk", rows, sage, bone)
            else:
                textile("Brocade", rows, coords, bone)
            if j == 0:
                chain(
                    "Gold piping",
                    [row[0 if s == 1 else -1] for row in rows],
                    0.026,
                    gold,
                    bone,
                )


def under(profile, bone):
    dress(
        "Tunic",
        [(z, a * 0.96, d * 0.99, y) for z, a, d, y, *_ in profile],
        silk,
        bone,
        n=20,
    )


bottom = 342 if king else 330
if not king:
    skirt = [
        (0.42, 1.06, 0.81, 0, bottom, 43),
        (0.66, 1.03, 0.78, 0, 314, 41),
        (1.52, 0.9, 0.66, 0, 277, 32),
        (2.49, 0.74, 0.56, 0, 234, 28),
        (3.45, 0.52, 0.41, 0, 195, 21),
    ]
    under(skirt, "root")
    coat(skirt, "root")
    dress("Petticoat", [(0.21, 1, 0.75, 0), (0.65, 0.94, 0.73, 0)], silk, n=20)
    dress("Hem", [(0.23, 1.01, 0.76, 0), (0.3, 1, 0.76, 0)], gold, n=20)
else:
    # A seated robe falls over the knees to the floor.
    skirt = [
        (1.34, 0.93, 0.44, -1.31, 342, 36),
        (1.65, 0.94, 0.45, -1.31, 314, 35),
        (2.75, 0.88, 0.52, -1.23, 270, 33),
        (3.07, 0.91, 1.04, -0.73, 240, 31),
        (3.23, 0.86, 1, -0.67, 221, 29),
        (3.39, 0.54, 0.44, 0, 191, 23),
    ]
    under(skirt, "root")
    coat(skirt, "root")
    dress(
        "Seated folds",
        [(2.6, 0.77, 0.73, -0.14), (3.06, 0.91, 0.83, -0.22), (3.29, 0.61, 0.58, -0.1)],
        silk,
    )
for s in (-1, 1):
    gem(
        "Slipper",
        (
            s * (0.55 if king else 0.46),
            -1.56 if king else -0.15,
            1.21 if king else 0.14,
        ),
        (0.26, 0.46, 0.15),
        shoe,
    )
torso = [
    (3.39, 0.53, 0.42, 0, 187, 19),
    (3.74, 0.51, 0.43, 0, 174, 19),
    (4.23, 0.64, 0.5, 0, 148, 23),
    (4.62, 0.72, 0.39, 0, 133, 23),
    (4.83, 0.34, 0.31, 0, 126, 17),
]
under(torso, "spine02")
coat(torso, "spine02")
dress(
    "Sash",
    [
        (3.32, 0.63, 0.68 if king else 0.465, 0),
        (3.48, 0.56, 0.47, 0),
        (3.58, 0.56, 0.47, 0),
    ],
    gold,
    "spine03",
)
gem("Medallion", (0, -0.48, 3.45), (0.16, 0.07, 0.16), bronze, "spine03")
gem("Stone", (0, -0.54, 3.45), (0.085, 0.05, 0.1), ruby if red else teal, "spine03")
dress("Neck", [(4.65, 0.26, 0.26, 0), (5.43, 0.238, 0.23, 0)], skin, "neck01")
for s, side in [(-1, ".R"), (1, ".L")]:
    upper = "upperarm01" + side
    lower = "lowerarm01" + side
    a = pivot(upper)
    e = pivot(lower)
    w = pivot("wrist" + side)
    gem("Shoulder", a, (0.286, 0.29, 0.27), sage, upper, 10)
    tube("Mantle", a, a.lerp(e, 0.73), 0.28, 0.325, sage, upper)
    tube("Trim", a.lerp(e, 0.65), a.lerp(e, 0.75), 0.335, 0.338, gold, upper)
    tube("Sleeve", a, e, 0.22, 0.19, silk, upper)
    gem("Elbow", e, (0.195, 0.195, 0.195), silk, lower)
    tube("Forearm", e, w, 0.2, 0.145, silk, lower)
    tube("Cuff", e.lerp(w, 0.78), w, 0.168, 0.16, gold, lower)
    if blue:
        tube(
            "Hanging sleeve",
            a.lerp(e, 0.6),
            (s * 1.17, 0.16, 2.12),
            0.238,
            0.155,
            sage,
            upper,
        )
        tube(
            "Sleeve hem",
            (s * 1.17, 0.16, 2.18),
            (s * 1.17, 0.16, 2.08),
            0.16,
            0.16,
            gold,
            upper,
        )
    if red:
        gem("Purse", (s * 0.5, -0.35, 3.09), (0.13, 0.105, 0.17), gold, "root")
        chain(
            "Purse chain",
            [(0, -0.49, 3.47), (s * 0.49, -0.38, 3.21)],
            0.024,
            bronze,
            "root",
        )
        for layer in range(3):
            for j in range(10):
                t = j / 10
                gem(
                    "Pearl",
                    (
                        s * 0.322 * t,
                        -0.55 + 0.14 * t * t,
                        4.15 + layer * 0.2 + (0.64 - layer * 0.17) * t * t,
                    ),
                    (0.033,) * 3,
                    ivory,
                    "spine02",
                )
# Facial grid with landmarks at lips and eyelids. Mirror the Shah's near cheek.
cx, ey, lip, width = (
    (93, 90, 102, 13.8)
    if red
    else (88.5, 94, 107, 14.4)
    if blue
    else (99, 102, 116, 16)
)
rows = []
coords = []
for z, w, depth, py in [
    (5.1, 0.115, 0.35, lip + 7),
    (5.22, 0.27, 0.44, lip + 4),
    (5.34, 0.36, 0.475, lip + 1),
    (5.38, 0.38, 0.49, lip),
    (5.42, 0.39, 0.49, lip - 1),
    (5.55, 0.437, 0.51, lip - 4),
    (5.7, 0.47, 0.5, ey + 2),
    (5.77, 0.48, 0.5, ey),
    (5.84, 0.48, 0.5, ey - 2),
    (5.97, 0.475, 0.475, ey - 5),
    (6.12, 0.44, 0.428, ey - 10),
    (6.26, 0.35, 0.35, ey - 14),
]:
    row = []
    for i in range(-8, 9):
        t = i / 8
        nose = max(0, 1 - abs(t) * 4) * (
            0.117 if z == 5.55 else 0.048 if 5.55 < z < 5.9 else 0
        )
        row.append((w * t, -depth + 0.28 * t * t - nose, z))
        if green:
            # Original portrait landmarks in the 600 px wide reference.
            y = [245, 232, 210, 206, 202, 186, 157, 149, 140, 117, 89, 68][len(rows)]
            coords.append(((301 + t * w / 0.0071) * 720 / 600, (234 + y) * 405 / 1074))
        else:
            coords.append((cx + (-abs(t) if king else t) * width * w / 0.48, py))
    rows.append(row)
face = textile("Painted face", rows, coords, "head")
face.shape_key_add(name="Basis")
for key in ["Blink", "Speak", "Smile", "Brow.L", "Brow.R", "LookLeft", "LookRight"]:
    shape = face.shape_key_add(name=key)
    for idx, p in enumerate(shape.data):
        j, i = divmod(idx, 17)
        t = (i - 8) / 8
        if key == "Blink" and j in (6, 8) and 0.12 < abs(t) < 0.88:
            p.co.z += (7 - j) * 0.066
        if key == "Speak" and j <= 3:
            p.co.z -= 0.105 * max(0, 1 - abs(t) * 1.8)
        if key == "Smile" and 2 <= j <= 4:
            p.co.z += 0.065 * max(0, 1 - abs(abs(t) - 0.375) * 4)
        if key.startswith("Brow") and j == 9 and (t > 0) == key.endswith("L") and t:
            p.co.z += 0.075
        if key.startswith("Look") and j in (6, 7, 8) and 0 < abs(t) < 0.85:
            p.co.x += 0.032 if key == "LookLeft" else -0.032

dress(
    "Coiffure",
    [
        (5.14, 0.18, 0.18, 0.06),
        (5.42, 0.43, 0.38, 0.045),
        (5.79, 0.51, 0.44, 0.04),
        (6.16, 0.54, 0.49, 0.04),
        (6.4, 0.43, 0.404, 0.04),
        (6.53, 0.13, 0.13, 0.02),
    ],
    ivory if king else hair,
    "head",
    16,
)
for s in (-1, 1):
    gem("Ear", (s * 0.47, -0.12, 5.58), (0.076, 0.087, 0.153), skin, "head")
    if red or blue:
        gem("Earring", (s * 0.483, -0.235, 5.38), (0.058, 0.047, 0.126), gold, "head")
        gem("Drop", (s * 0.483, -0.25, 5.26), (0.04, 0.04, 0.065), cream, "head")
        chain(
            "Parting",
            [
                (0, -0.45, 6.27),
                (s * 0.29, -0.385, 6.15),
                (s * 0.435, -0.31, 6.0),
                (s * 0.49, -0.22, 5.72),
            ],
            0.069,
            hair,
            "head",
        )
if green:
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
    dress(
        "Shawl",
        [
            (4.53, 0.49, 0.45, 0.028),
            (4.68, 0.79, 0.465, 0.05),
            (4.91, 0.53, 0.36, 0.056),
            (5.02, 0.37, 0.31, 0.07),
        ],
        ivory,
        "spine01",
    )
    dress(
        "Shawl braid",
        [(4.59, 0.63, 0.47, 0.035), (4.63, 0.687, 0.484, 0.035)],
        gold,
        "spine01",
    )
    dress(
        "Back veil",
        [
            (2.78, 0.68, 0.15, 0.61),
            (3.7, 0.8, 0.22, 0.53),
            (4.73, 0.83, 0.32, 0.36),
            (5.69, 0.58, 0.34, 0.28),
        ],
        ivory,
        "spine01",
    )
    for sign in (-1, 1):
        for j in range(7):
            z = 0.8 + 0.39 * j
            a = 1.02 - 0.18 * (z - 0.8)
            gem(
                "Embroidery",
                (sign * 0.32 * a, -0.745 * a, z),
                (0.038, 0.033, 0.07),
                cream,
                n=4,
            )
elif blue:
    for i in range(13):
        t = i / 12
        gem(
            "Plait",
            (
                -0.49 + 0.12 * sin(t * 4) - 0.058 * (-1) ** i,
                -0.155 - 0.397 * min(t * 2, 1),
                5.47 - 1.96 * t,
            ),
            (0.133 - t * 0.052, 0.1, 0.17),
            hair,
            "neck01",
        )
    gem("Ribbon", (-0.58, -0.56, 3.58), (0.14, 0.085, 0.067), ruby, "neck01")
    for s in (-1, 1):
        chain(
            "Horseshoe",
            [
                (
                    s * (0.51 + 0.055 * sin(t * pi)),
                    -0.13 + 0.19 * cos(t * pi),
                    6.29 - 0.25 * sin(t * pi),
                )
                for t in [i / 10 for i in range(11)]
            ],
            0.034,
            cream,
            "head",
        )
        chain(
            "Circlet",
            [(0, -0.457, 6.27), (s * 0.32, -0.395, 6.22), (s * 0.53, -0.23, 6.17)],
            0.024,
            gold,
            "head",
        )
    gem("Ruby", (0, -0.49, 6.27), (0.06, 0.04, 0.07), ruby, "head")
elif red:
    dress(
        "Veil",
        [
            (2.12, 1.24, 0.2, 0.7),
            (3.7, 0.94, 0.22, 0.55),
            (5.48, 0.62, 0.39, 0.2),
            (6.31, 0.5, 0.27, 0.08),
        ],
        ruby,
        "spine01",
    )
    for s in (-1, 1):
        chain(
            "Veil border",
            [
                (s * 0.42, -0.22, 6.25),
                (s * 0.56, -0.14, 5.47),
                (s * 0.83, 0.18, 4.53),
                (s * 1.24, 0.64, 2.12),
            ],
            0.038,
            gold,
            "spine01",
        )
    dress(
        "Crown",
        [(6.12, 0.531, 0.51, 0), (6.22, 0.558, 0.54, 0), (6.47, 0.604, 0.59, 0)],
        gold,
        "head",
        20,
    )
    for i in range(10):
        a = i * pi / 5
        gem(
            "Finial",
            (0.585 * sin(a), -0.575 * cos(a), 6.46),
            (0.15, 0.15, 0.22),
            gold,
            "head",
        )
        gem(
            "Ruby",
            (0.66 * sin(a), -0.66 * cos(a), 6.42),
            (0.075, 0.075, 0.11),
            ruby,
            "head",
        )
        gem(
            "Pearl", (0.58 * sin(a), -0.58 * cos(a), 6.695), (0.038,) * 3, cream, "head"
        )
    gem("Aigrette", (0.08, 0, 6.82), (0.09, 0.06, 0.32), cream, "head")
else:
    dress(
        "Beard",
        [
            (4.56, 0.042, 0.08, -0.46),
            (4.88, 0.21, 0.23, -0.4),
            (5.17, 0.35, 0.26, -0.285),
            (5.38, 0.403, 0.16, -0.18),
        ],
        ivory,
        "head",
    )
    # Sit against the philtrum and carry the ends into the cheek whiskers.
    chain(
        "Moustache",
        [
            (-0.27, -0.451, 5.32),
            (-0.15, -0.541, 5.48),
            (0, -0.568, 5.49),
            (0.15, -0.541, 5.48),
            (0.27, -0.451, 5.32),
        ],
        0.054,
        ivory,
        "head",
    )
    for s in (-1, 1):
        chain(
            "Whiskers",
            [
                (s * 0.41, -0.222, 5.59),
                (s * 0.33, -0.336, 5.19),
                (s * 0.112, -0.49, 4.78),
            ],
            0.09,
            ivory,
            "head",
        )
    dress(
        "Turban",
        [
            (5.99, 0.54, 0.5, 0),
            (6.19, 0.715, 0.625, 0),
            (6.48, 0.67, 0.6, 0),
            (6.66, 0.45, 0.43, 0),
        ],
        ivory,
        "head",
        18,
    )
    for j in range(4):
        chain(
            "Wrap",
            [
                (
                    0.7 * sin(i * pi / 12),
                    -0.623 * cos(i * pi / 12),
                    6.23 + j * 0.074 + 0.16 * sin(i * pi / 12),
                )
                for i in range(25)
            ],
            0.06,
            cream,
            "head",
        )
    gem("Cap", (0, 0, 6.66), (0.42, 0.42, 0.37), gold, "head", 12)
    gem("Brooch", (0, -0.674, 6.37), (0.14, 0.072, 0.18), gold, "head")
    gem("Garnet", (0, -0.734, 6.37), (0.091, 0.044, 0.128), ruby, "head")
    for s in (-1, 1):
        tip = (s * 0.26, 0, 7.38 + 0.13 * s)
        tube("Quill", (0, -0.14, 6.7), tip, 0.023, 0.017, bronze, "head")
        gem("Peacock", tip, (0.13, 0.05, 0.28), teal, "head")
        gem("Eye spot", (tip[0], -0.05, tip[2]), (0.07, 0.026, 0.102), gold, "head")
        gem("Eye", (tip[0], -0.076, tip[2]), (0.045, 0.02, 0.067), hair, "head")
for ob, bone in meshes:
    ob.vertex_groups.new(name=bone).add(
        list(range(len(ob.data.vertices))), 1, "REPLACE"
    )
    attach(ob)
    ob.select_set(True)
rig.select_set(True)


def rotate(name, axis, angle):
    p = rig.pose.bones[name]
    q = p.bone.matrix_local.to_quaternion()
    p.rotation_quaternion = q.inverted() @ Quaternion(axis, angle) @ q
    return p


# Bring the relaxed arms in from the shared A-pose.
for sign, side in [(-1, ".R"), (1, ".L")]:
    rotate("upperarm01" + side, (0, 1, 0), sign * (0.36 if king else 0.25))
    if king:
        rotate("lowerarm01" + side, (0, 0, 1), -sign * 1.22)
if king:
    for side in [".L", ".R"]:
        rotate("upperleg01" + side, (1, 0, 0), -pi / 2)
        rotate("lowerleg01" + side, (1, 0, 0), pi / 2)
scene.frame_end = 48
for frame, t in [(1, 0), (24, 1), (48, 0)]:
    for name, axis, angle in [
        ("head", (0, 0, 1), 0.29),
        ("lowerarm01.R", (1, 0, 0), -1.12),
        ("upperarm01.R", (0, 1, 0), 0.18),
        ("finger2-2.R", (0, 0, 1), 0.45),
    ]:
        if name == "upperarm01.R":
            p = rotate(name, axis, t * angle - (0.36 if king else 0.25))
        elif name == "lowerarm01.R" and king:
            p = rotate(name, (0, 0, 1), 1.22 - 0.75 * t)
            q = p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion = (
                p.rotation_quaternion @ q.inverted() @ Quaternion(axis, t * angle) @ q
            )
        else:
            p = rotate(name, axis, t * angle)
        p.keyframe_insert(data_path="rotation_quaternion", frame=frame)
scene.frame_set(1)
if not building:
    b.ops.export_scene.gltf(
        filepath=str(out / (actor + ".glb")),
        use_selection=True,
        export_format="GLB",
        export_animation_mode="SCENE",
        export_animations=True,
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
scene.cycles.samples = 8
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


level = 4.33 if king else 3.55
height = 7.38 if king else 7.62
if not building:
    shot("front", 0, -15, level + 0.92, level, height)
    scene.frame_set(24)
    shot("gesture", -6, -13, level + 1, level, height)
    scene.frame_set(1)
    shot("detail", 1, -12, 5.94, 5.71, 3.14)
b.ops.wm.save_as_mainfile(filepath=str(out / (actor + ".blend")))
