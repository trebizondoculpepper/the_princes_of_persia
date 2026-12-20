# The Inheritance · shared puppets

## Remote render

From the repository root, run the following command on a machine with uv,
FFmpeg, ffprobe and a desktop OpenGL 3.3 context. The isolated Python 3.11
environment installs Blender as a Python module. The first run requires
network access for packages. No generation providers or credentials are used.

```sh
uv run --script productions/cast_study/render.py
```

The command prints the movie path. Each run creates a fresh
`out/the_inheritance/machinima_vNNN/`, starting at v006. It builds the set,
actors and animated scenes there, then encodes `the_inheritance_ps1_move.mp4`.
The default internal raster is 216 × 384. Append `--height 320` for v005’s
180 × 320 raster, or `--height 480` for 270 × 480. All three scale to
1080 × 1920 using integer nearest-neighbour enlargement. Append `--standard`
to also render the 540 × 960 Cycles cut. This takes longer.

The [portable performance](../the_inheritance/performance_0012/) contains
one lossless 24-bit, 48 kHz mono voice.wav per speaking actor, cut at the
start times in [timeline.py](timeline.py) with the original handles. The JSON
files contain sampled poses, lip contours and reaction gaze. They are performance
data and should be treated as private. The full WAV, source video, proxy and
comparison movies stay local. To change the timing, adjust the trims or shot
boundary in timeline.py. The start times refer to the local camera master.
Re-extraction or making a side-by-side comparison requires that master.

Edit the set in ../throne_room/model.py, cast in model.py, framing and
performance in perform.py and reaction.py, and the camera drift in retro.py.
The manual steps below are for asset development and fresh motion capture.

## Build individual assets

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

## Blue princess performance test

Run locally from the repository root after defining `cast_python` above.
Use a fresh output directory for each take. The working copy and original
48 kHz WAV must share the camera recording's untrimmed time origin.

- `out/the_inheritance/performance_0012/performance_0012_1080p.mp4` supplies motion.
- `out/the_inheritance/performance_0012/master.wav` supplies one of two identical channels.
- `out/cast_study/000_stage/v004.blend` supplies the room and four puppets.
  Update the scene path in perform.py if using a freshly rebuilt stage.

```sh
take=out/cast_study/030_blue/performance_v002
uv run --no-project --python 3.11 --with 'mediapipe==0.10.21' --with 'numpy<2' python productions/cast_study/track.py "$take"
uv run --no-project --python 3.11 --with 'mediapipe==0.10.21' --with 'numpy<2' python productions/cast_study/lip_capture.py "$take" --blue
cast_python productions/cast_study/perform.py "$take" --preview
cast_python productions/cast_study/perform.py "$take"
uv run python productions/cast_study/finish.py "$take"
```

The first test starts at 76.125 seconds and samples 156 frames at 24 fps.
Inspect the tracking counts, then blue_test58.png.
The second Blender command saves blue.blend and renders numbered PNGs.
The last command makes blue.mp4 and checks the frame count, audio duration
and decodability. Pass an optional frame count to finish.py for a short preview.
Keep the recording, tracking data and media in ignored local storage.

This is a single-camera approximation. The shot uses a fixed seated camera,
smoothed projected shoulders, elbows and wrists, assumed arm depth and
one finger curl per hand. Wrist orientation is prescribed. The measured lip
contours drive separate keyed meshes and jaw movement. This does not infer
phonemes, eye direction or individual finger poses. The camera voice is
added during encoding. No lip-sync provider or style shader is involved.

## The Inheritance full local cut

The production uses the same camera master, proxy and v004 stage as the blue
test. All four speaking windows and the three reaction windows live in
[timeline.py](timeline.py). The red princess uses the retake. The Shah's
wide and close-up use the same motion file. Source frame 67 is the first close-up
frame, 2 seconds into the cut. [edit.py](edit.py) trims the quiet heads, keeps the King’s audio
continuous, and places the silent three-shot immediately after the date.
The live footage belongs in the edit between green.mp4 and reaction.mp4.

Run in Bash or Zsh from the root using the cast_python function above.
Choose a new output folder for a new render. Leave off --metal for CPU.
The first cut reused the already rendered blue test frames. The following
commands also work when the original test frames aren't present.

```sh
dest=out/the_inheritance/machinima_v006
study=productions/cast_study
track_performance() {
  uv run --no-project --python 3.11 --with 'mediapipe==0.10.21' --with 'numpy<2' python "$study/track.py" "$@"
}
uv run --no-project --python 3.11 --with 'mediapipe==0.10.21' --with 'numpy<2' python "$study/lip_capture.py" "$dest"
for actor in shah red blue green; do
  track_performance "$dest/$actor" "$actor"
  if [ "$actor" = shah ]; then
    cast_python "$study/perform.py" "$dest/shah" wide --metal
  else
    track_performance "$dest/${actor}_react" "$actor" --reaction
  fi
  cast_python "$study/perform.py" "$dest/$actor" "$actor" --metal
done
uv run --no-project --python 3.11 --with 'mediapipe==0.10.21' --with 'numpy<2' python "$study/gaze.py" "$dest"
cast_python "$study/reaction.py" "$dest" --metal
uv run python "$study/edit.py" "$dest"
```

Review the individual MP4s, the_inheritance.mp4 and comparison.mp4. Keep
comparison.mp4 private because it includes the camera performance. The
reaction uses recorded blinks and horizontal iris displacement. Missing eye
samples are interpolated. The older sisters’ glances are mirrored to match
screen direction, staggered and held. The frowns and smile are animated
expression controls. The comparison shows the three live reactions separately.
The youngest daughter’s wrists and fingers were unreliable in the recording,
so [resting_hands.py](resting_hands.py) places her hands together at her waist
for both her line and the reaction. Use --pose-check on the green performance
to render three wrist inspection angles. The other actors use approximate
wrist orientation and finger curl. No live show clips or PS1 shader
are baked into this version.

## Captured lip rig

[lip_capture.py](lip_capture.py) samples four lip contours in a head-relative
coordinate system, normalizes by outer eye spacing and interpolates missing
frames. [lip_rig.py](lip_rig.py) binds the curves to the shot copies of the
puppets. Inspect the shape keys on Upper lip, Lower lip, Mouth cavity,
Incisors and Tongue. The painted face has a separate Jaw drop key.
The horizontal spread, independent corners, opening, lift, seal and
roundness come from the contours. Pursing and visible teeth are estimates.
The Shah has less jaw travel to clear his beard. There is no phoneme pass.
Keep all lips.json files beside the corresponding tracking.json files.
The base character files still have their original controls.

## PS1-style render

After the regular edit, run from the root with the same dest folder.
This requires a local standalone OpenGL 3.3 context. Each shot reads its
animated Blender file. The shader uses actual post-projection vertex
snapping, affine UVs, nearest texture sampling and ordered dithering to five
bits per colour channel. The 216 × 384 portrait image is enlarged fivefold
without smoothing. Lighting and depth testing are modern approximations.

```sh
for shot in wide shah red blue green reaction; do
  uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' --with pillow --with moderngl python productions/cast_study/retro.py "$dest" "$shot"
done
uv run python productions/cast_study/retro_edit.py "$dest"
```

The default output is the_inheritance_ps1_move.mp4. The camera orbits its
subject at about 0.34 degrees per second and moves closer by 0.4 percent
of the starting focus distance per second. The reaction stays locked.
Use --locked on both scripts for a separate static-camera version.
The [shader](../../src/automation/psx.py) expects one material per mesh,
fixed topology, packed textures and a static room. Preview with --preview
on retro.py before a full render. Use fresh output paths for revisions.
