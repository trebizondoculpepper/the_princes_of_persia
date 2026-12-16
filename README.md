# The Princes of Persia

Use Python 3.11+ and uv. From the repository root, run `uv sync --locked` to install the project. Check imports with `uv run python -c "import automation, image_generation, google.genai"`.

## Start a production

Copy the template to a new name with `cp -R productions/_template productions/episode_01`. Repeat with a unique name for each production.

- Keep screenplays in `scripts/` and shot descriptions in `shots/`.
- Match prompt filenames to shot IDs, for example `shots/010.md` and `prompts/010.txt`.
- Put generated images and video in `renders/`. Git ignores outputs there.

## Shared artwork

Keep each character’s artwork separate under `references/characters/` in `red_prince/`, `blue_prince/` or `gold_prince/`. Use `references/locations/` for settings and backgrounds and `references/style/` for visual style guides.

## Python packages

Use `src/automation/` for production workflows and `src/image_generation/` for future Gemini Nano Banana integration. The Google Gen AI SDK is installed. No generation code runs or credentials are needed.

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
