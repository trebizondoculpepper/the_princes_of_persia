# The Princes of Persia

Start with the [animation workflow](doc/animation.md) and [agent guide](AGENTS.md).

Use Python 3.11+ and uv. From the repository root, run `uv sync --locked` to install the project. Check imports with `uv run python -c "import automation, image_generation, google.genai"`.

## Re-render The Inheritance in 3D

From a fresh checkout with uv, FFmpeg, ffprobe and a working desktop OpenGL
3.3 context, run `uv run --script productions/cast_study/render.py`.
The [render guide](productions/cast_study/README.md#remote-render) explains
the resolution choices and how to edit the scene. The command uses the
committed WAVs and motion data. No camera recording or API key is required.

## Start a production

Copy the template to a new name with `cp -R productions/_template productions/episode_01`. Repeat with a unique name for each production. Follow the [starter guide](productions/_template/README.md) and compare [The Inheritance](productions/the_inheritance/film.py).

```sh
uv run python productions/episode_01/film.py plan
uv run python productions/episode_01/film.py still 010_speaker
```

- Keep screenplays in `scripts/` and shot descriptions in `shots/`.
- Match prompt filenames to shot IDs, for example `shots/010.md` and `prompts/010.txt`.
- Save generated work under `out/<project>/<clip>/` at the repository root. Git ignores this tree. Existing production renders can stay in place.

## Shared artwork

Keep each character’s artwork separate under `references/characters/` in `red_prince/`, `blue_prince/` or `gold_prince/`. Use `references/locations/` for settings and backgrounds and `references/style/` for visual style guides.

## Python packages

Use `src/automation/` for production workflows and `src/image_generation/` for Google stills and motion. Local planning and editing need no API credentials.

## Gemini on macOS

Run `uv run python -m image_generation.keychain status` for metadata only.
The generic password uses service **Princes of Persia** and account **Gemini**.
“Not visible” can mean the host lacks access. It does not prove an item is absent from iCloud.

Import `image_generation.keychain` in Python. Use `lookup(sync=False)` for local bytes or
`lookup(sync=True)` for the synchronizable item. Decode in memory only where needed.
Use `save(key_bytes, sync=False)` for a new local entry or `sync=True` for a new
synchronizable entry. Never pass keys as command arguments or log them. macOS may
ask for permission to read the local entry. No operation updates or deletes a password.

### Enable cross-Mac access

The ordinary uv interpreter on Dobson lacks the entitlement for synchronizable writes
(OSStatus -34018). Installing PyObjC alone cannot grant it. Use a signed macOS app
hosting this module in the logged-in user session, with a provisioning profile
authorizing the same default Keychain access group on both Macs. A separately
launched Python interpreter does not inherit the app's entitlements.
See [Apple TN3137](https://developer.apple.com/documentation/technotes/tn3137-on-mac-keychains).

With iCloud Keychain enabled on the same Apple Account, call `copy_to_sync()` inside
that host on Dobson (or invoke the module's `copy` action in the entitled runtime).
It checks the destination, copies in memory, keeps the local original and checks
the synchronizable flag. Existing visible entries stop the copy. An offline Mac
cannot detect pending changes on other devices, so use one source Mac.
Check `exists(sync=True)` inside the same signed host on Trebizondo after sync.
Local success alone cannot confirm delivery.

Run `uv run python -m unittest discover -s tests` for mocked tests without Keychain access.

## Render naming

Use the same numbered clip name for prompts, dialogue and output folders.
For example, save the first blue princess still as
`out/the_inheritance/030_second_daughter/030_second_daughter_still_v001.png`.
Keep the actual file extension. Use `still`, `motion`, `lipsync` or `edit` for the stage.
Increment the version for each attempt. Record selected filenames in the shot plan.
Keep original recordings, references and prompts outside the ignored output tree.

Recreate the folders from the project root with
`mkdir -p out/the_inheritance/{000_wide,010_old_king,020_first_daughter,030_second_daughter,040_third_daughter,050_live_show}`
in zsh or bash. See the [shot plan](productions/the_inheritance/shots/plan.md).

## Nano Banana 2 stills

From the project root on macOS, check the inputs with
`uv run python productions/the_inheritance/film.py still 000_wide`.
Append `--render` to read the local Gemini credential and send the prompt and
reference images to Google for one potentially billable 9:16 image.
If macOS requests Keychain access for Python, allow once for this run.

Portraits default to approved wide v003. Use --wide to override it.

```sh
uv run python productions/the_inheritance/film.py still 030_second_daughter --render
```

The command prints the output path. Each new still gets a fresh version.

## Optional media storage

The project has a DigitalOcean Space at [mind-of-steele-1](https://mind-of-steele-1.lon1.digitaloceanspaces.com) in London (lon1). This is a reference only. No automatic uploads are configured.

## The Inheritance

See the [production guide](doc/production.md) for the sketch timeline, local edit command and speaking animation workflow.

## Machinima development

See the [local development rules](AGENTS.md#machinima-development-and-review) and [original Sonic project guides](doc/sonictest/README.md).
