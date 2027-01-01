# DAK executable integration — SAM

**Role:** `artifact-release-evidence-gate`  
**Format:** DAKEXE 1.0 · `wasm32-wasip1` · `dak-wasi-v1`

## Contribution

- Input: Build artifact path and expected DAK format version
- Input: Verifier exit status and artifact SHA-256
- Output: Fail-closed release evidence record
- Output: No auto-approval from a digest alone

## Conformance rules

- Use checked uint64 arithmetic for offsets, file lengths and alignment.
- Verify the payload digest before accepting an artifact.
- Reject unknown format versions and native PE/ELF/Mach-O payloads.
- Treat SHA-256 as integrity evidence only, not publisher authentication.
- Keep host permissions explicit and least-privilege.

The canonical executable format and packer/verifier are maintained in [DAK](https://github.com/Ivan-VHS/DAK/tree/main/formats/dak-exec). This file records this repository's concrete integration responsibility; it does not claim a completed native runtime port.
