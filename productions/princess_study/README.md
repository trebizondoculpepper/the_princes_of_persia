# Youngest princess · local modelling study

The pale green [turnaround](../../references/characters/green_daughter/green_daughter_sheet.webp) guides the silhouette. The [portrait](shots/approved/portrait.jpeg) supplies the painted face texture. The mesh is built procedurally in Blender, with no cloud inference or artwork uploads. This is a standalone character asset study, separate from the dialogue pipeline.

Run from the repository root with FFmpeg and uv in a fresh output directory.

```sh
uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' python productions/princess_study/model.py
uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' python productions/princess_study/preview.py
```

Back up out/princess_study/010_green before rebuilding. The GLB and Blender project embed the texture. In a GLB viewer play the Princess skeletal clip and Painted face morph clip together. The arm and head controls use rigid weights. The skirt and feet are fixed. The blink and mouth shapes are exploratory and have no dialogue timing. The five-second turntable renders 60 frames with a short gesture, then holds the pose while the camera completes its orbit. The PS1 shader and palace set are separate future work.

## Dialogue cues

Install the [Rhubarb Lip Sync 1.14.0 executable](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0) with its resource directory intact. From the repository root, run the following for a single dry dialogue line. Use --rhubarb with an executable path if needed. The optional --dialogue argument takes a plain text file of exactly the spoken words.

```sh
uv run python -m automation.mouth_cues productions/the_inheritance/audio/lines/040_third_daughter.wav out/the_inheritance/040_third_daughter
uv run --no-project --python 3.11 --with bpy==4.3.0 --with 'numpy<2' python productions/princess_study/speech.py
```

The JSON holds Rhubarb mouth cues. CSV adds adjustable opening amounts. Both use seconds from the beginning of the untrimmed line, including silence. A is closed, B narrow, C open, D wide, E rounded, F pursed, G lip to teeth, H tongue up, X resting. These are inferred shapes, not measured facial motion. Use cue labels for a richer rig or sprite swaps.

The example Blender script reads CSV v001. Select new source and output versions when revising. The Speak curve follows the scene clock, with frame 1 at time zero. For the existing sketch subtract 0.4 s of leading handle from this line and place it at 17.6 s. Keep the original eye and gesture animation separate from speech.
