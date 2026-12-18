# The Inheritance · making the animated sketch

The approved [wide](../productions/the_inheritance/shots/approved/000_wide_still_v003.jpeg) establishes the room. The [shot plan](../productions/the_inheritance/shots/plan.md) links the character sheets, prompts and original recordings. The [take list](../productions/the_inheritance/shots/takes.json) selects versions and records the settings for each performance.

## Rebuild the sketch locally

Run from the project root with Python 3.11+, uv, FFmpeg and ffprobe. The edit needs both images in `shots/approved`, four line WAVs, the four selected portrait lip-sync MP4s and both animated opening layers listed below. Back up the selected MP4s with the project. Git ignores the output tree.

```sh
uv sync --locked
uv run python productions/the_inheritance/film.py assemble
```

This local step makes no API requests. It writes a new numbered MP4 under `out/the_inheritance/edit/` at 1080 × 1920, 30 fps, H.264 with 48 kHz mono AAC. The 720 × 1280 performances are upscaled. No live material, titles, fades to black or music are included.

| Start | Frame | Picture |
|---|---:|---|
| 0.00 s | 0 | Full decorated page, with the king starting at about 0.28 s |
| 2.77 s | 83 | King, already speaking |
| 6.57 s | 197 | First daughter standing by the garden |
| 12.53 s | 376 | Second daughter against the central tiled niche |
| 17.60 s | 528 | Third daughter by the doorway, held through the date |
| 32.87 s | 986 | End, exclusive |

The king’s audio runs continuously across the first picture cut. For a manual live cutaway, listen for “watching the Bazaar” near 23.6 seconds. The edit uses the original float WAVs with a 65 Hz high-pass filter, short edge fades and per-line loudness processing. The first daughter’s garden opening uses the left edge of her approved standing portrait above her gesture. The second daughter has a small picture crop to remove the lower page ornament. Edit frame numbers in [film.py](../productions/the_inheritance/film.py). Source out points are exclusive.

## Produce or replace a performance

Google and Sync Labs calls can incur charges. The local Mac Keychain service is `Princes of Persia` with accounts `Gemini` and `Sync Labs`. Keep credentials out of scripts and prompts. Only the relevant artwork and text go to Google. Sync receives the muted, retimed shot and a copy of its dialogue via direct asset upload. The master recording stays local.

1. Split the master at pauses with quiet handles. Preserve 48 kHz mono float sound. Match each filename to the clip name. The delivered WAVs already have these handles.
2. Check the still inputs locally. Add `--render` to generate one Nano Banana portrait. Check the angle, costume, lower frame edge, and standing posture before animation.
3. Select the new JPEG version in the take list. Pick unused motion and sync versions. Save the speaking prompt as `productions/the_inheritance/prompts/<clip>_motion_<version>.txt`. Use the recorded words and allow the actor to speak visibly. A closed-mouth gesture pass produced almost no articulation even with a manually specified face box.
4. Generate the speaking guide. Compare its pauses to the WAV. Each pair in `marks` is [guide seconds, recording seconds]. Start at zero and end at the two full durations. The motion crop uses fractions of image height and width. Check the face after cropping. Set `face` to [left, top, right, bottom] in 720 × 1280 pixels with margin around forehead, ears and chin. This fixed box assumes a steady head.
5. Run lip sync. FFmpeg retimes the guide between marks and discards the generated audio. Sync-3 refines the moving mouth using the actor’s line. Rerunning resumes the saved job. Keep .asset and .job files private. If replacing the WAV, archive its cached voice_input_v001 WAV and asset sidecar before submitting a fresh job. If changing timing, archive the matching gesture input and asset sidecar too.
6. Compare mouth shapes, gestures and eyelines with the guide. Rebuild the local edit and check the audio at every cut.

Example commands for a new take after selecting versions and reviewing the inputs at each stage:

```sh
clip=020_first_daughter
uv run python productions/the_inheritance/film.py still "$clip"
uv run python productions/the_inheritance/film.py still "$clip" --render
uv run python productions/the_inheritance/film.py motion "$clip"
uv run python productions/the_inheritance/film.py sync "$clip"
uv run python productions/the_inheritance/film.py assemble
```

## Animated opening · sketch v002

Keep two more files in `out/the_inheritance/000_wide/` for local assembly. The king’s `000_wide_lipsync_v001.mp4` uses the first 3.55 seconds of his original line. The silent reaction layer `000_wide_reactions_v002.mp4` supplies the princesses and moving foliage. The compositor places both over the approved page with feathered edges. The king starts at source frame 8, matching the audio trim, and cuts to the close-up at source frame 91. The surrounding frame remains fixed.

For a fresh generation only, the following commands use paid services. Preserve existing assets and job caches before changing takes. Inspect the guide and update the face box and timing marks before lip sync.

```sh
uv run python productions/the_inheritance/film.py motion 000_wide
uv run python productions/the_inheritance/film.py sync 000_wide
uv run python productions/the_inheritance/film.py reactions 000_wide
```

## Animation on fours · sketch v003

The edit holds one pose for four frames at 30 fps (7.5 poses per second). Each cut starts a new hold, so a final hold may be shorter. Set hold in film.py to 1 to restore full motion. Audio and cut points stay unchanged.

## Pilot source log

The [pilot film script](../productions/the_inheritance/film.py) owns the cast, wide and special edits. See the [reusable workflow](animation.md) for starting a different production. The master was TX02_MIC020_20261219_063051_orig.wav. These times include quiet handles. Exclude the spoken slate. The performance is the authority when a line differs from the written script.

| Clip | Master in–out (s) | Selected portrait | Motion | Sync |
|---|---|---|---|---|
| 010_old_king | 17.65–24.80 | v002 | v001 | v001 |
| 020_first_daughter | 25.75–32.40 | v003 | v003 | v003 |
| 030_second_daughter | 34.00–40.10 | v002 | v002 | v003 |
| 040_third_daughter | 42.30–58.05 | v001 | v001 | v001 |

The original room studies were created manually in Nano Banana. For the final wide revision, supply the uncropped wide still v002 for the border and its tighter edit v002 for placement with the [revision prompt](../productions/the_inheritance/prompts/000_wide_v003.txt). The standard render command does not recreate this revision automatically. Keep the approved wide.

The finished sketch is `out/the_inheritance/edit/the_inheritance_sketch_v003.mp4`. The v002 sketch is the full-motion comparison. Ignore earlier live drafts for this handoff.
