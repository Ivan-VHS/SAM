# Potreby voice-pack promotion gate

SAM's contribution is a release-evidence policy for a binary media asset that accompanies application source changes. It does not build or play audio.

## Required evidence on one revision

- The PR head SHA identifies the application adapter and its tests.
- The install archive has a recorded SHA-256 and its internal manifest is present.
- The archive contains exactly 67 low-register and 67 high-register OGG phrases.
- Every phrase reports 48 kHz and two channels.
- A trusted decode check reports zero left/right sample difference for the centred preview.
- The portfolio task record names the source paths and the external binary artifact separately.
- Linux and Windows host checks complete on the same PR head SHA.

## Promotion decision

Missing binary assets, missing checksums, stale check runs or incomplete platform evidence must keep the PR in draft or otherwise block promotion. A queued check is pending, not green. The release record must not mark a PR as merged or verified until GitHub reports that state.

This policy separates a reproducible audio asset from a successful game integration build. Both are required for release, but neither substitutes for the other.
