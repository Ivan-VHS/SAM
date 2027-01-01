# Potreby soundtrack release gate v1

The Potreby source branch may reference the local soundtrack import contract,
but a public release must not silently redistribute user-supplied MP3 files.

## Required evidence

1. Six normalized files are present in the local import layout.
2. Every file matches the byte size and SHA-256 recorded in the soundtrack manifest.
3. The duplicate Terminal Knockout 2 upload is represented exactly once.
4. Music director tests cover all nine arenas, Training mode, the Arcade finale and Result continuity.
5. Process tests cover launch, pause/resume, volume bounds, stop/reap, missing assets and user mute.
6. Combat/replay tests remain independent of external audio availability.
7. Redistribution rights have an explicit review outcome before any public release archive includes the MP3 payload.

## Release decisions

- **Source-only public build:** allowed when MP3 files are absent and the game degrades to silence.
- **Local user import:** allowed with the supplied manifest and hash checks.
- **Public soundtrack distribution:** blocked until the rights/provenance gate is satisfied.
- **Audio mastering claims:** require VentuSample loudness and true-peak reports; filenames alone are not evidence.

Never bypass repository branch protection, required checks or merge policy to
ship the soundtrack.