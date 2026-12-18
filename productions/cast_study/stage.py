"""Block the four puppets in the approved room study. No changes to source files."""

from math import pi
from pathlib import Path
import sys
import bpy as b
from mathutils import Vector

from cast_assets import assets

cast = assets(sys.argv[1] if len(sys.argv) > 1 else None)
building = "--build-only" in sys.argv
build = Path(sys.argv[sys.argv.index("--build-only") + 1]) if building else Path("out")
out = build.resolve()
b.ops.wm.open_mainfile(
    filepath=str(
        out / "throne_room/010_set" / ("v001.blend" if building else "v003.blend")
    )
)
scene = b.context.scene
dest = out / "cast_study/000_stage"
dest.mkdir(exist_ok=True)
prefix = next(
    str(dest / f"v{i:03}") for i in range(1, 100) if not list(dest.glob(f"v{i:03}*"))
)
for asset, pos, yaw in [
    (cast["shah"], (-1.32, 1, -0.18), pi / 2),
    (cast["red"], (0.35, 1.89, 0.01), -1.16),
    (cast["blue"], (0.72, 1, 0.01), -pi / 2),
    (cast["green"], (0.96, 0.11, 0.01), -1.98),
]:
    with b.data.libraries.load(str(out / (asset + ".blend"))) as (src, dst):
        dst.objects = list(src.objects)
    group = b.data.collections.new(Path(asset).name)
    scene.collection.children.link(group)
    for ob in dst.objects:
        if ob.type not in ("ARMATURE", "MESH"):
            continue
        group.objects.link(ob)
        if ob.type == "ARMATURE":
            ob.location = pos
            ob.scale = (0.25,) * 3
            ob.rotation_euler.z = yaw
        if ob.name.startswith("Body |"):
            ob.hide_set(True)
scene.frame_set(1)
scene.frame_end = 48
b.ops.object.camera_add(location=(-1.57, -5.2, 1.79))
cam = b.context.object
scene.camera = cam
cam.rotation_euler = (
    (Vector((-0.14, 1, 1.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.lens = 54
scene.render.resolution_x = 1440
scene.render.resolution_y = 960
scene.render.filepath = prefix + ".png"
b.ops.wm.save_as_mainfile(filepath=prefix + ".blend")
if not building:
    b.ops.render.render(write_still=True)
