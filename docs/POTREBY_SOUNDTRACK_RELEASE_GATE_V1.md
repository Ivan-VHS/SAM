# Potreby soundtrack release gate v1

The Potreby source branch may reference the local soundtrack import contract,
but a public release must not silently redistribute user-supplied MP3 files.

## Required evidence

1. Six normalized files are present in the local import layout.
2. Every file matches the byte size and SHA-256 recorded in the soundtrack manifest.
3. The duplicate Terminal Knockout 2 upload is represented exactly once.
4. Music director tests prove that all non-gameplay screens (title, selection, planning, results and gallery) are silent; all nine active-match arenas and Training gameplay are routed; and all six tracks are reachable.
5. Process tests cover launch, pause/resume, volume bounds, stop/reap on leaving gameplay, missing assets and user mute.
6. Combat/replay tests remain independent of external audio availability.
7. Redistribution rights have an explicit review outcome before any public release archive includes the MP3 payload.

## Playback scope

The soundtrack is active only while the Fight screen is running an actual match. It stops on match exit and does not play on any menu, transition or result screen. The Training lobby is silent; the training match uses the SAMBO theme.

## Playback scope

The soundtrack is active only while the Fight screen is running an actual match. It stops on match exit and does not play on any menu, transition or result screen. The Training lobby is silent; the training match uses the SAMBO theme.

## Release decisions

- **Source-only public build:** allowed when MP3 files are absent and the game degrades to silence.
- **Local user import:** allowed with the supplied manifest and hash checks.
- **Public soundtrack distribution:** blocked until the rights/provenance gate is satisfied.
- **Audio mastering claims:** require VentuSample loudness and true-peak reports; filenames alone are not evidence.

Never bypass repository branch protection, required checks or merge policy to
ship the soundtrack.