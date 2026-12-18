"""Re-render an animated shot using snapped vertices and affine UVs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from automation.psx import Shot

out = Path(sys.argv[1])
name = sys.argv[2]
folder = out / ("shah" if name == "wide" else name)
if name == "blue" and not (folder / "blue.blend").exists():
    folder = Path("out/cast_study/030_blue/performance_v001")
height = (
    int(sys.argv[sys.argv.index("--height") + 1]) if "--height" in sys.argv else 384
)
if height <= 0 or height % 16:
    raise ValueError("Use a positive multiple of 16 for 9:16")
renderer = Shot(folder / (name + ".blend"), size=(height * 9 // 16, height))
# Leave a pixel of separation at the wide camera distance so the snapped
# stone floor cannot pierce the carpet. This affects the render copy only.
if name == "wide":
    renderer.scene.objects["Limestone"].location.z -= 0.095
    renderer.graph.update()
moving = "--locked" not in sys.argv
target = out / ("ps1_move" if moving else "ps1") / name
focus = {
    "wide": 6.95,
    "shah": 2.07,
    "red": 2.19,
    "blue": 2.04,
    "green": 2.45,
    "reaction": 2.04,
}[name]
mid = (renderer.scene.frame_start + renderer.scene.frame_end) / 2
target.mkdir(parents=True, exist_ok=True)
frames = range(renderer.scene.frame_start, renderer.scene.frame_end + 1)
if "--preview" in sys.argv:
    frames = [frames[len(frames) // 2]]
for f in frames:
    seconds = (f - mid) / 24 if moving and name != "reaction" else 0
    renderer.render(f, focus, seconds).save(target / f"{f:04}.png", compress_level=1)
