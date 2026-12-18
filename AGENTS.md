# Working on animation in this repository

Start with the [reusable animation workflow](doc/animation.md). For a complete example see [The Inheritance production record](doc/production.md), its [shot plan](productions/the_inheritance/shots/plan.md) and [selected takes](productions/the_inheritance/shots/takes.json). The [README](README.md) covers setup and Keychain access.

## Before editing

- Identify the requested production, script, cast, reference art, delivery format and current approved take. Check Git status. Preserve user edits, original recordings, approved pictures and previous renders. Copy imports instead of moving them.
- Treat The Inheritance as a worked example. Copy the [starter](productions/_template/README.md) and run the new directory’s film.py. Legacy module commands still target the pilot. For a new story follow the [adaptation checklist](doc/animation.md#adapt-the-code-for-another-story) before running them. Keep the old project reproducible. Put story-specific shots and overrides in film.py, version selections in shots/takes.json and shared functionality under src.
- Work from the repository root with Python and uv. Keep reusable automation under src/automation and image generation under src/image_generation. Use a single numbered shot name across prompts, audio, takes and output. Keep generated media under out, with fresh version numbers.

## Making a shot

1. Confirm the script and identify the actual recorded words. Split dialogue with quiet handles. Plan picture cuts against the original voice.
2. Establish the room and cast in a wide still. Record the selected version. Derive reverse angles from the speaker's viewpoint and check posture, eyelines, costumes, background and foreground edges.
3. Test one representative line first. Use Nano Banana for stills and Gemini Omni for speaking motion. Keep the recorded actor's voice for delivery. Retiming and Sync Labs work best here when the guide already articulates the line.
4. Check motion, timing landmarks and face coordinates before lip sync. Inspect the returned mouth movement, hand shapes and identity across the whole clip. A completed API job alone does not establish quality.
5. Assemble locally. Keep the shot cadence independent of the audio clock. Check the exported file, record the chosen takes and report the exact path and any limitations.

## Boundaries and handoff

Use the user's selected providers. Confirm the current request covers external uploads and paid renders before submitting them. Documentation, dry runs and local edits do not require provider calls. Keep secrets in macOS Keychain. Never print credentials, signed URLs or raw provider responses. Keep the master recording local. No public bucket is needed.

Run the [local checks](doc/animation.md#verify-and-handoff) appropriate to the change. Update the shot plan, take data and production notes when the workflow changes. Git ignores out, so identify the media that must travel with a handoff. Do not commit, push or publish unless requested.
