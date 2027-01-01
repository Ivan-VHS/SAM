# Ecosystem Foundation v1

Portable standard-library project and multimedia foundation, specialized by this repository's `foundation.json` profile.

- Media core: bounded probing, packet/timebase contracts, codec registry, real PCM WAV decode/encode, resampling and bounded playback transport.
- Cross-platform host capability inventory; native device APIs remain explicit adapters.
- Bounded project inventory for languages, build systems, tests, CI, documentation, media assets and subsystem paths.
- Stable subsystem/function registry, domain consolidation proposals and non-destructive unification.
- Safe improver: preview-first JSON/text normalization; explicit apply creates backups. No speculative source-code rewrites.
- Local-only, opt-in event ledger, disabled by default, with no network telemetry or source uploads.

Commands: `python ecosystem-foundation/ecosystem_foundation.py --root . analyze`, `consolidate`, `capabilities`, `improve`; tests: `python -m unittest discover -s ecosystem-foundation/tests -v`.

Only PCM WAV has a built-in decoder/encoder. All other codecs/containers, muxing, GPU processing and physical I/O require explicitly installed and conformance-tested adapters. This project never claims that header probing is decoding or a playback transport is a working device sink.
