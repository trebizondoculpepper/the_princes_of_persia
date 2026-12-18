# The Inheritance · shared puppets

Run from the repository root. Each build creates a new numbered directory
under `out/cast_study`. All artwork stays local.

```sh
cast_python() {
  uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' --with pillow python "$@"
}
for actor in shah red blue green; do cast_python productions/cast_study/model.py "$actor"; done
cast_python productions/cast_study/check.py v001
cast_python productions/cast_study/stage.py v001
```

The commands above assume fresh v001 outputs. Omit the version argument
to check or stage the builds pinned in [cast_assets.py](cast_assets.py).
The current group preview is v004, with v002 of the Shah, red and blue,
and v001 of green. Staging also requires the local
[room](../throne_room/README.md) v003 Blender file. Update its path if
rebuilding the room under a new version. Blender files pack their textures.

Green uses the [earlier portrait](../princess_study/shots/approved/portrait.jpeg)
with a sage robe and an ivory hood. Both hands are free. The original
[green study](../princess_study/README.md) remains a separate asset.

## Motion mapping

All four actors use the same MakeHuman hierarchy and joint positions,
with Blender's default bone rolls. Convert source rotations through each
rest matrix. Do not assume arbitrary MakeHuman animation files share local axes.
Use spine02, neck01 and head for upper-body acting, upperarm01.L,
lowerarm01.L and wrist.L for the left arm, and .R for the right.
Use finger1-1.L through finger5-3.L for thumb through little finger.
Keep the Shah's seated hip and knee rotations when applying upper-body motion.
Clear the 48-frame gesture test on a working copy before recording new keys.

The complete weighted body is hidden for fitting in Blender. The GLB includes
the weighted hands and the visible costume and face, omitting covered anatomy.
Clothes use rigid sections. Check shoulder and wrist intersections in extreme
poses. The Shah's lap drape and slippers are specific to sitting. The standing
skirts do not support walking. The painted face uses Blink, Speak, Smile,
Brow.L, Brow.R, LookLeft and LookRight morphs. These warp painted features
and need close-up review before dialogue work.

## Source assets

The [MakeHuman data](https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data)
files in [references/rigs](../../references/rigs/makehuman) are the CC0
3dobjs/base.obj, rigs/default.mhskel and rigs/default_weights.mhw. Their
embedded credits and license notices are preserved. Face and garment UVs
are specific to the local character sheets. Distribute the packed files
with the same care as those sheets.
