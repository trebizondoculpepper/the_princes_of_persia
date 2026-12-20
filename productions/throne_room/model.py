"""Build the open audience chamber in metres with the garden to the north."""

from math import sin, cos, pi
from pathlib import Path
import sys
from random import Random
import bpy as b
from mathutils import Vector
from PIL import Image, ImageDraw

building = "--build-only" in sys.argv
build = Path(sys.argv[sys.argv.index("--build-only") + 1]) if building else Path("out")
out = (build / "throne_room/010_set").resolve()
out.mkdir(parents=True, exist_ok=True)
version = next(i for i in range(1, 1000) if not list(out.glob(f"v{i:03}*")))
prefix = str(out / f"v{version:03}")
b.ops.wm.read_factory_settings(use_empty=True)
scene = b.context.scene
rng = Random(7)
gold, ink, red, teal, ivory = "d9a451", "18355b", "962839", "298d89", "f7e3ba"
materials = {}


def material(color, fabric=None):
    if color in materials:
        return materials[color]
    m = b.data.materials.new(color)
    materials[color] = m
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = 0.85
    if fabric:
        path = prefix + "_" + color + ".png"
        fabric.save(path)
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = b.data.images.load(path)
        node.image.pack()
        m.node_tree.links.new(node.outputs[0], bs.inputs[0])
    else:
        bs.inputs[0].default_value = [
            (v / 255) ** 2.2 for v in bytes.fromhex(color)
        ] + [1]
    return m


def pattern(kind, w, h, base):
    im = Image.new("RGB", (w, h), "#" + base)
    d = ImageDraw.Draw(im)

    def flower(x, y, r, c):
        for i in range(8):
            a = i * pi / 4
            u, v = x + r * cos(a), y + r * sin(a)
            d.ellipse(
                (u - r * 0.5, v - r * 0.5, u + r * 0.5, v + r * 0.5),
                "#" + c,
                "#" + gold,
                2,
            )
        d.ellipse((x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6), "#" + gold)

    def chain(x, y, dx, dy, n):
        pts = []
        for i in range(n * 32 + 1):
            t = i / 32
            a = 24 * sin(pi * t)
            pts.append((x + dx * t - dy * a / 96, y + dy * t + dx * a / 96))
        d.line(pts, "#" + gold, 4)
        for i in range(n):
            t = i + 0.5
            flower(x + dx * t, y + dy * t, 18, teal if i % 2 else ivory)

    if kind == "Plaster":
        for i in (8, 16, 30):
            d.rectangle((i, i, w - i, h - i), "#" + base, "#bd9256", 3)
        for s in (-1, 1):
            d.line(
                [
                    (
                        w / 2 + s * (w / 2 - 40) * cos(i * pi / 80),
                        235 - 185 * sin(i * pi / 80) ** 0.7 + 20 * cos(i * pi / 80),
                    )
                    for i in range(41)
                ],
                "#bc945a",
                4,
            )
            for j in range(4):
                y = h - 90 - j * 114
                d.line(
                    [
                        (w / 2, y),
                        (w / 2 + s * 105, y - 100),
                        (w / 2 + s * 124, y - 158),
                    ],
                    "#ab844a",
                    4,
                )
                for i in range(3):
                    x = w / 2 + s * (50 + i * 29)
                    v = y - 55 - i * 30
                    d.polygon(
                        [(x, v), (x + s * 7, v - 45), (x - s * 12, v - 21)], "#a6a16a"
                    )
                flower(w / 2 + s * 124, y - 158, 14, "be7956")
        d.line((w / 2, h - 35, w / 2, 245), "#ac844e", 5)
        flower(w / 2, 245, 24, "c88565")
    else:
        for i, c, l in [(3, gold, 9), (14, ink, 6), (23, ivory, 3)]:
            d.rectangle((i, i, w - i, h - i), outline="#" + c, width=l)
        for y in (76, h - 76) if h > 152 else (76,):
            chain(76, y, 96, 0, (w - 152) // 96)
        if h > 152:
            for x in (76, w - 76):
                chain(x, 76, 0, 96, (h - 152) // 96)
                for y in (76, h - 76):
                    flower(x, y, 29, gold)
            for i, c, l in [(128, gold, 9), (140, ink, 5), (150, gold, 4)]:
                d.rectangle((i, i, w - i, h - i), outline="#" + c, width=l)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for i in range(6):
                        a = i * pi / 10
                        flower(
                            w / 2 + sx * (w / 2 - 198 - 205 * sin(a)),
                            h / 2 + sy * (h / 2 - 198 - 205 * cos(a)),
                            20,
                            teal,
                        )
            if kind == "Divan":
                for r, c in [(230, gold), (215, ink), (170, gold), (160, red)]:
                    d.polygon(
                        [
                            (
                                w / 2 + r * cos(i * pi / 8) * (1 if i % 2 else 0.72),
                                h / 2
                                + r * 1.8 * sin(i * pi / 8) * (1 if i % 2 else 0.72),
                            )
                            for i in range(16)
                        ],
                        "#" + c,
                    )
                flower(w / 2, h / 2, 62, ivory)
    material(kind, im)


pattern("Plaster", 512, 1024, ivory)
pattern("Carpet", 1496, 2072, red)
pattern("Divan", 824, 1592, "a83738")
pattern("Frieze", 1112, 152, ink)
pattern("Braid", 1112, 152, red)


def mesh(name, verts, faces, c, uv=False):
    data = b.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(material(c))
    if uv:
        layer = data.uv_layers.new()
        for loop, coord in zip(layer.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop.uv = coord
    obj = b.data.objects.new(name, data)
    group.objects.link(obj)
    return obj


def section(name):
    global group
    group = b.data.collections.new(name)
    scene.collection.children.link(group)


def quad(name, points, c):
    return mesh(name, points, [(0, 1, 2, 3)], c, True)


def box(name, x, y, z, w, d, h, c):
    vs = [
        (i * w / 2, j * d / 2, k * h / 2)
        for k in (-1, 1)
        for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    ]
    obj = mesh(
        name,
        vs,
        [(3, 2, 1, 0), (4, 5, 6, 7)]
        + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)],
        c,
    )
    obj.location = (x, y, z)
    return obj


def rod(name, a, end, r, c, r2=None, n=12):
    p = Vector(end) - Vector(a)
    rot = p.to_track_quat("Z", "Y")
    vs = [
        Vector(v) + rot @ Vector((s * cos(i * 2 * pi / n), s * sin(i * 2 * pi / n), 0))
        for v, s in ((a, r), (end, r if r2 is None else r2))
        for i in range(n)
    ]
    return mesh(
        name,
        vs,
        [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)],
        c,
    )


def oval(name, x, y, z, w, d, h, c):
    b.ops.mesh.primitive_ico_sphere_add(subdivisions=2, location=(x, y, z))
    ob = b.context.object
    ob.name = name
    ob.scale = (w, d, h)
    ob.data.materials.append(material(c))
    scene.collection.objects.unlink(ob)
    group.objects.link(ob)
    return ob


section("01 | Audience floor")
box("Limestone", 0, 0, -0.1, 6.4, 8, 0.2, "e8bf88")
quad(
    "Madder carpet",
    [
        (-2.85, -3.88, 0.01),
        (2.85, -3.88, 0.01),
        (2.85, 3.88, 0.01),
        (-2.85, 3.88, 0.01),
    ],
    "Carpet",
)
for side in (-1, 1):
    section("02 | West" if side < 0 else "03 | East")
    box("Wall", side * 3.1, 0, 2.45, 0.2, 8, 4.9, ivory)
    box("Wainscot", side * 2.98, 0, 0.36, 0.06, 8, 0.72, "dbb47c")
    for z in (0.07, 0.7, 2.97, 3.35, 4.78):
        box("Gilded rail", side * 2.94, 0, z, 0.12, 8, 0.055, gold)

    def panel(y, w, z, h, c, x=2.99):
        quad(
            c,
            [
                (side * x, y + side * i * w / 2, z + j * h)
                for i, j in [(1, 0), (-1, 0), (-1, 1), (1, 1)]
            ],
            c,
        )

    for i in range(8):
        panel(i - 3.5, 1, 0.73, 2.22, "Plaster")
    for y in (-3, -1, 1, 3):
        panel(y, 2, 2.98, 0.36, "Frieze", 2.93)
        for j in range(-6, 7):
            h = 0.97 - 0.38 * (abs(j) / 6) ** 2
            box(
                "Vent",
                side * 2.984,
                y + j * 0.063,
                3.5 + h / 2,
                0.04,
                0.064,
                h,
                "633e2c",
            )
            box(
                "Lattice", side * 2.95, y + j * 0.063, 3.5 + h / 2, 0.04, 0.014, h, gold
            )
        for j in range(12):
            box(
                "Lattice",
                side * 2.94,
                y,
                3.53 + j * 0.08,
                0.03,
                min(0.82, 1.3 * (1 - j * 0.08) ** 0.5),
                0.012,
                gold,
            )

section("04 | Garden portal")
for s in (-1, 1):
    box("Pier", s * 2.5, 4.14, 2.45, 1, 0.28, 4.9, ivory)
    quad(
        "Painted pier",
        [
            (s * 2.5 + i * 0.49, 3.995, 0.72 + j * 2.22)
            for i, j in [(-1, 0), (1, 0), (1, 1), (-1, 1)]
        ],
        "Plaster",
    )
    box("Plinth", s * 2.64, 3.99, 0.35, 0.72, 0.1, 0.7, "dbb47c")

    def arc(i, r, y):
        t = i * pi / 32
        return (
            s * (2 + r) * cos(t),
            y,
            2.75 + (1.63 + r) * sin(t) * (1 - 0.32 * cos(t)),
        )

    for i in range(16):
        a, bp = arc(i, 0, 4), arc(i + 1, 0, 4)
        for y in (4, 4.28):
            quad(
                "Spandrel",
                [arc(i, 0, y), arc(i + 1, 0, y), (bp[0], y, 4.9), (a[0], y, 4.9)],
                ink,
            )
        quad("Reveal", [a, bp, arc(i + 1, 0, 4.28), arc(i, 0, 4.28)], "c99d67")
    for r, R, c in [
        (0, 0.045, gold),
        (0.045, 0.145, teal),
        (0.145, 0.18, gold),
        (0.18, 0.25, ink),
        (0.25, 0.28, gold),
    ]:
        box("Jamb", s * (2 + (r + R) / 2), 3.97, 1.375, R - r, 0.06, 2.75, c)
        for i in range(16):
            quad(
                "Arch band",
                [
                    arc(i, r, 3.94),
                    arc(i + 1, r, 3.94),
                    arc(i + 1, R, 3.94),
                    arc(i, R, 3.94),
                ],
                c,
            )
    for i in range(10):
        x = s * (0.24 + i * 0.184)
        z = 4.56 - 0.18 * abs(x)
        box("Kashi", x, 3.96, z, 0.125, 0.03, 0.125, gold).rotation_euler.y = pi / 4
        box("Inlay", x, 3.93, z, 0.084, 0.03, 0.084, teal).rotation_euler.y = pi / 4
quad(
    "Crown",
    [(-3, 3.92, 4.62), (3, 3.92, 4.62), (3, 3.92, 4.9), (-3, 3.92, 4.9)],
    "Frieze",
)

section("05 | Royal divan")
for x in (-2.72, -1.34):
    for y in (-0.52, 2.52):
        rod("Foot", (x, y, 0), (x, y, 0.22), 0.07, gold, 0.11)
for z, h, c in [(0.18, 0.08, gold), (0.31, 0.2, red), (0.438, 0.055, gold)]:
    box("Platform", -2, 1, z, 1.72, 3.44, h, c)
quad(
    "Runner",
    [
        (-2.86, -0.72, 0.47),
        (-1.14, -0.72, 0.47),
        (-1.14, 2.72, 0.47),
        (-2.86, 2.72, 0.47),
    ],
    "Divan",
)
quad(
    "Skirt",
    [
        (-1.135, y, z)
        for y, z in [(-0.72, 0.21), (2.72, 0.21), (2.72, 0.41), (-0.72, 0.41)]
    ],
    "Braid",
)
quad(
    "Skirt",
    [
        (x, -0.725, z)
        for x, z in [(-2.86, 0.21), (-1.14, 0.21), (-1.14, 0.41), (-2.86, 0.41)]
    ],
    "Braid",
)
rod("Bolster", (-2.51, 0.04, 0.85), (-2.51, 1.96, 0.85), 0.38, teal, n=24)
for s in (-1, 1):
    for t, r, c in [(0.78, 0.387, gold), (0.85, 0.389, "88c2ac"), (0.93, 0.39, gold)]:
        rod(
            "Silk braid",
            (-2.51, 1 + s * t, 0.85),
            (-2.51, 1 + s * (t + 0.036), 0.85),
            r,
            c,
            n=24,
        )
    oval("Tuft", -2.51, 1 + s * 0.97, 0.85, 0.09, 0.048, 0.09, gold)
    oval(
        "Cushion", -2.43, 1 + s * 1.31, 0.68, 0.47, 0.32, 0.23, "cb632d"
    ).rotation_euler.y = 0.3
    oval(
        "Piping", -2.43, 1 + s * 1.31, 0.68, 0.49, 0.33, 0.045, gold
    ).rotation_euler.y = 0.3

section("06 | Walled garden")
box("Garden", 0, 9, -0.14, 16, 10, 0.24, "849352")
box("Boundary", 0, 13, 1.25, 16, 0.25, 2.5, "e4b881")
box("Coping", 0, 13, 2.5, 16, 0.35, 0.1, gold)
channel_x, channel_y = 0.52, 7.2
for x, y, w, d in [(channel_x, 9, 1, 9), (0, channel_y, 12, 1)]:
    box("Path", x, y, 0.004 * x, w + 0.48, d + 0.48, 0.05, "dfbb81")
    box("Channel", x, y, 0.036 + 0.004 * x, w, d, 0.025, "5bada4")

# A low octagonal basin at the crossing, with four streams feeding it.
rod("Fountain plinth", (channel_x, channel_y, 0.035), (channel_x, channel_y, 0.15), 0.68, "c4935d", n=8)
rim_sides = 8
rim = [
    (channel_x + radius * cos(i * pi / 4), channel_y + radius * sin(i * pi / 4), z)
    for radius, z in [(0.68, 0.15), (0.63, 0.30), (0.51, 0.30), (0.49, 0.15)]
    for i in range(rim_sides)
]
mesh(
    "Fountain stone rim",
    rim,
    [
        (row + i, row + j, row + j + rim_sides, row + i + rim_sides)
        for row in range(0, 3 * rim_sides, rim_sides)
        for i in range(rim_sides)
        for j in [(i + 1) % rim_sides]
    ],
    ivory,
)
rod("Fountain pool", (channel_x, channel_y, 0.15), (channel_x, channel_y, 0.25), 0.53, "419d9b", n=8)
rod("Fountain nozzle", (channel_x, channel_y, 0.24), (channel_x, channel_y, 0.43), 0.12, teal, r2=0.075, n=8)
for i in range(4):
    angle = (i + 0.5) * pi / 2
    points = [
        (
            channel_x + 0.45 * t * cos(angle),
            channel_y + 0.45 * t * sin(angle),
            0.43 - 0.18 * t + 1.72 * t * (1 - t),
        )
        for t in (0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1)
    ]
    for start, end in zip(points, points[1:]):
        rod("Fountain stream", start, end, 0.022, "b5eeef", n=6)

for x, y, h in [(-1.47, 6, 4.4), (-3, 9, 4), (2.9, 9, 4.7), (-1.12, 11, 3.8)]:
    rod("Trunk", (x, y, 0), (x, y, 2), 0.1, "704835")
    oval("Cypress", x, y, h * 0.48, 0.43, 0.44, h * 0.36, "245649")
    rod("Spire", (x, y, h * 0.58), (x + 0.12, y, h), 0.41, "245649", 0.015)
for x, y in [(1.6, 5.5), (-2.4, 8.45), (1.6, 10)]:
    rod("Trunk", (x, y, 0), (x - 0.12, y, 1.6), 0.105, "694534", 0.07)
    for i in range(9):
        tip = Vector(
            (
                x + rng.uniform(-1.18, 1.18),
                y + rng.uniform(-0.7, 0.7),
                rng.uniform(2, 3.95),
            )
        )
        base = Vector((x - 0.12, y, 1 + i * 0.07))
        rod("Branch", base, tip, 0.047, "694534", 0.012, 6)
        for j in range(5):
            p = base.lerp(tip, 0.53 + j * 0.115)
            p.x += 0.14 * (-1) ** j
            oval(
                "Leaf",
                *p,
                0.235,
                0.105,
                0.105,
                rng.choice(["53723e", "97a34d", "375c40"]),
            ).rotation_euler.y = 0.55 * (-1) ** j
            if j % 3 == 0:
                oval(
                    "Pomegranate",
                    p.x,
                    p.y - 0.09,
                    p.z - 0.09,
                    0.093,
                    0.093,
                    0.105,
                    "bd3724",
                )

scene.world = b.data.worlds.new("Parchment sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 0.87, 0.67, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 1.18
scene.render.engine = "CYCLES"
scene.cycles.samples = 6
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.48
section("07 | Cinematography")
for pos, power, size in [((1, -2, 5), 320, 5), ((-1, 6, 6), 540, 4)]:
    light = b.data.lights.new("Skylight", "AREA")
    light.energy = power
    light.shape = "DISK"
    light.size = size
    lamp = b.data.objects.new("Skylight", light)
    group.objects.link(lamp)
    lamp.location = pos

views = []
for name, pos, target, lens, w, h in [
    ("audience", (1.32, -6.85, 3.02), (-0.29, 1.48, 1.66), 34, 1080, 1350),
    ("reverse", (-1.84, 1, 1.37), (1.5, 1.75, 1.53), 23, 1200, 800),
    ("layout", (6, -9, 12), (0, 1.3, 0.4), 37, 1080, 1080),
]:
    camera = b.data.cameras.new(name)
    camera.lens = lens
    cam = b.data.objects.new(name, camera)
    group.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (
        (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    views.append((cam, w, h))

scene.camera, scene.render.resolution_x, scene.render.resolution_y = views[0]
scene.render.resolution_percentage = 100
if not building:
    b.ops.export_scene.gltf(
        filepath=prefix + ".glb",
        export_format="GLB",
        export_animations=False,
        export_cameras=True,
    )
b.ops.wm.save_as_mainfile(filepath=prefix + ".blend")
if not building:
    for cam, w, h in views:
        scene.camera = cam
        scene.render.resolution_x = w
        scene.render.resolution_y = h
        scene.render.filepath = prefix + "_" + cam.name + ".png"
        b.ops.render.render(write_still=True)
