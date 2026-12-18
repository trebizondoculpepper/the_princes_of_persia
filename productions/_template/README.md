# One speaking shot

Copy this entire directory to an unused sibling name such as `productions/episode_01`. Run from the repository root. The folder name selects the output directory automatically.

```sh
film=productions/episode_01/film.py
uv run python "$film" plan
uv run python "$film" still 010_speaker
```

These are local checks. The template ships without art, audio or rendered media, so expect missing voice and video and zero references at first.

1. Edit [the screenplay](scripts/story.md), [shot plan](shots/plan.md) and both files under prompts. Add the dry 48 kHz mono line at `audio/lines/010_speaker.wav`.
2. In [takes.json](shots/takes.json), add image paths relative to the repository's references folder, for example `"references": ["characters/sinbad_the_sailor/sinbad_the_sailor_sheet.jpeg"]`. The default prompt also works without references. Use a portrait still. Set duration in whole seconds for the guide.
3. In [film.py](film.py) set the source frame range. The example uses frames 0 through 89 inclusive at 30 fps. Match it to your WAV. Set hold to 1 for smooth movement or 4 for stepped animation.
4. Generate the still and inspect it. Set still to the selected version. The motion prompt must end in the selected motion version. Review the guide, then set marks and face using the [workflow](../../doc/animation.md). The supplied numbers are examples only.
5. Run sync, review it and assemble. To add shots, repeat the take entry, prompts, WAV and cut under a new clip name. Cuts play in dictionary order. Change a version before replacing a take.

Run these individually. The first three can incur charges and transfer media. The final command is local.

```sh
uv run python "$film" still 010_speaker --render
uv run python "$film" motion 010_speaker
uv run python "$film" sync 010_speaker
uv run python "$film" assemble
```

Find the movie in `out/episode_01/edit/`. The [worked example](../the_inheritance/film.py) shows how to add a multi-character opening, extra reference images and custom picture cuts.
