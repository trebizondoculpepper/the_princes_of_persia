# From script to animated sketch

Use this guide for a new production. [The Inheritance](production.md) records one working implementation, including its exact timing, version selections and commands. Its final sketch is a 32.87-second portrait film with five shots, four voices performed by one actor and a stepped animation cadence.

## 1. Set up the story

From the repository root, choose an unused name. This example creates a working one-shot production with placeholder prompts and no media.

```sh
uv sync --locked
ffmpeg -version
ffprobe -version
project=example_story
test ! -e "productions/$project" && cp -R productions/_template "productions/$project"
uv run python "productions/$project/film.py" plan
```

Use the copied `scripts/story.md` for the screenplay. The [pilot script](script/the_inheritance.md) remains in its original location. Write one speakable thought per turn, with speaker, intention, physical action and pause. Keep the reveal and any planned cutaway explicit. Preserve the author's words. Record departures from the script in the take notes.

Make `productions/<project>/shots/plan.md` before rendering. Repeat this row for every picture cut, including reactions and shots sharing a voice track.

| Shot | Voice and in/out | Camera and background | Action and continuity | Selected media |
|---|---|---|---|---|
| 000_wide | Start of 010, continuous | Full room | Speaker gestures, others listen | Approved wide and motion layers |
| 010_speaker | Remainder of 010 | Listener's view | Match gaze and hand position | Still, motion and sync versions |

Use ten-step numbering to leave space for inserts. Decide orientation, output frame rate, drawing cadence and whether the editor needs clean handles. The pilot's 9:16 layout and four-frame holds are creative choices.

## 2. Record and split dialogue

Record dry mono WAV at 48 kHz with quiet space around each line. One continuous take is fine. Copy the unchanged master into the production's audio folder and compare the copy with the source using `cmp`. Keep a separate backup. Listen for slates, breaths and false starts. Use the waveform, local transcription and silence detection to find candidate boundaries. Confirm them by ear.

```sh
master="productions/$project/audio/master.wav"
ffprobe -v error -show_entries stream=sample_rate,channels,codec_name,duration "$master"
ffmpeg -i "$master" -af silencedetect=n=-35dB:d=0.35 -f null -
# Optional local Whisper CLI with a previously downloaded model
whisper "$master" --model small.en --word_timestamps True --output_dir "out/$project"
# Example in/out times in seconds. Replace both for each line.
ffmpeg -n -i "$master" -af 'atrim=start=17.65:end=24.8,asetpts=PTS-STARTPTS' -c:a pcm_f32le "productions/$project/audio/lines/010_speaker.wav"
```

Keep roughly half a second of quiet either side where possible. Record source in/out times, then trim handles during editing. Keep the float files for the mix. If levels exceed full scale, attenuate before making integer working copies. Check the first and last consonant of each clip.

## 3. Establish the art direction

- **Characters.** Give each identity its own folder under `references/characters/`. Use consistent front, three-quarter, profile and seated or standing views, including hands and signature clothing. Distinguish similar costumes and identities by name. Inspect each imported sheet and retain the original.
- **Location.** Save a clean, empty master under `references/locations/<place>/`, then request several vignettes of the same room from the entrance, reverse angle and side. Keep the light, floor plan and furniture consistent. See the [palace](../references/locations/audience_chamber/portrait.jpeg) and [room sheet](../references/locations/audience_chamber/views.jpeg).
- **Style.** Record palette, line texture, perspective and framing in the prompt. Store reusable art under `references/style/`. In the pilot, ink strokes, gouache, tilted planes and a decorative border established a Persian manuscript look.

Save plain-text prompts under the production's prompts folder. Preserve revisions. Start with the whole cast and empty location. Specify who stands where, who looks at whom, the limits of the foreground and which border must remain visible. Change the arrangement inside the frame when cropping would remove the border. Copy the selected result to shots/approved and note its version.

For each portrait attach the approved wide for continuity, room studies for the reverse angle and only the speaking character's sheet. Specify the camera's physical position, background behind the actor, posture, headroom and visible hands. A first-person view excludes the observer's head. Inspect all edges before animation. Compare the [wide prompt](../productions/the_inheritance/prompts/000_wide.txt) and [standing portrait](../productions/the_inheritance/prompts/020_first_daughter.txt).

## 4. Animate one pilot line

Choose a short expressive line. Make a rough timing pass with the voice and still before spending on multiple shots. For motion use the selected portrait, exact performed words, speech onset, pause and finish times. Specify a locked camera, visible articulation, a single motivated gesture and a quiet finish. Keep hands clear of the face. See the [blue princess speaking prompt](../productions/the_inheritance/prompts/030_second_daughter_motion_v002.txt).

Inspect a contact sheet and play the guide. Reject disappearing details, unwanted people, facial changes, a drifting camera or closed lips. The first closed-mouth test barely moved after lip sync. The successful version spoke the line with temporary audio. Remove that voice after using it to locate timing landmarks.

## 5. Align speech and animate the wide

Compare the guide and recorded WAV with silence detection or waveform markers. Pair matching events, such as first vowel, pause, restart and final consonant. Map guide time to actor time piecewise, keeping both columns increasing. Change picture speed only. Example from the blue princess: guide 2.075 s maps to recording 1.87 s. See the [take list](../productions/the_inheritance/shots/takes.json).

Inspect the retimed 720 × 1280 picture. Measure a rectangle around the whole head with space for the jaw and ears. Check the extremes of movement. A single box repeated across frames works only if it follows the face adequately. For a moving camera, track the face per frame or change the shot. Submit the muted video and matching voice clip to Sync Labs. Compare before and after around closures, rounded vowels and pauses. Reuse the stored job identifier to resume an interrupted download.

For a small speaker in a wide shot, animate a crop at higher resolution. Sync it to the same section of dialogue used by the close-up. Generate silent listener and environmental movement separately. Composite the crops at their original coordinates with feathered edges over the approved background. Check for duplicate hands, visible seams, changes of identity and moving borders. The [animated opening](production.md#animated-opening--sketch-v002) uses this approach.

## 6. Edit and finish

Build the timeline from the original WAVs. Use source frame in points and exclusive out points. At 30 fps and 48 kHz one frame spans 1,600 samples. Split the picture while leaving the audio continuous when the speaker changes framing. The pilot holds the wide for the first 2.5 seconds of speech. Level each original line and use short fades only in the quiet handles. Keep music, captions and live cutaways separate unless part of the brief.

For animation on fours, keep the first pose of each four-frame group and repeat it on the 30 fps timeline. Restart at cuts. Preserve the final partial group and the original soundtrack. Review the mouth at normal playback speed. Save a full-motion alternative if needed.

## Adapt the code for another story

Start with the [starter instructions](../productions/_template/README.md). Each directory owns a film.py and takes.json. The script derives paths from its own location. The old module commands remain shortcuts for The Inheritance only.

| Shared code | Responsibility | Story-specific input |
|---|---|---|
| [Production](../src/automation/production.py) | Paths, CLI, take selection, default single-speaker shots | Folder name, cuts and hold in film.py |
| [Still renderer](../src/image_generation/render.py) | Nano Banana requests and numbered outputs | Prompt text and ordered reference paths |
| [Motion](../src/image_generation/gesture.py) | Image crop, speaking guide and reaction generation | Selected image, crop, duration and acting instructions |
| [Lip sync](../src/automation/lipsync.py) | Retime, direct uploads, job recovery and download | Audio, timing pairs, face rectangle and versions |
| [Editor](../src/automation/assemble.py) | 30 fps portrait timeline, frame holds, mix and export | Picture selection and optional compositing in film.py |

The [pilot film script](../productions/the_inheritance/film.py) overrides three methods. `references` picks the room and cast. `guide` selects a region for each animated layer. `picture` splits the king's line across two shots, restores the garden and crops the blue portrait. Start with the defaults and override only what a story needs. A different aspect ratio, audio sample rate or moving face tracker requires adapting the shared code. The default is 9:16 portrait with 48 kHz mono sources.

For each shot record the still, motion and sync version, duration, crop, dialogue source, face rectangle and timing pairs. The frame size and origin matter. Re-measure for each new composition. Use the [pilot commands](production.md#produce-or-replace-a-performance) only after checking the target. The still renderer defaults to a local check. Motion and lip sync can submit paid jobs immediately. Do not rely on cached job names after changing inputs.

## Verify and handoff

```sh
uv run python -m unittest discover -s tests
movie=out/the_inheritance/edit/the_inheritance_sketch_v003.mp4
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames "$movie"
ffmpeg -v error -xerror -i "$movie" -f null -
ffmpeg -n -i "$movie" -vf 'fps=1/2,scale=144:-2,tile=6x3' -frames:v 1 "${movie%.mp4}_review.jpg"
```

Tests cover Keychain behavior, production isolation, input selection, timing validation and a synthetic three-second export when FFmpeg is available. Inspect the movie separately. Watch at normal speed with sound, then step through each cut. Check identity, eyelines, hands, background continuity, lip closures, speech tails and unintended silence. Confirm equal audio and picture duration. For a cadence-only change, compare decoded audio hashes using `ffmpeg -v error -i "$movie" -map 0:a -f md5 -`.

Hand over the selected movie, editable script, shot plan, prompts, reference art, take list, source audio and selected intermediate renders. Keep the master private unless its transfer is intended. Archive the required ignored media separately from Git, excluding credentials, signed URLs and provider cache files. Regeneration may vary. The approved files make the edit repeatable.
