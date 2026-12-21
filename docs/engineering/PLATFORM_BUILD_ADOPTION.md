# Platform build adoption: SAM

The Go orchestration module in `cmd/mq-orchestrator` already has a cross-target release workflow. This gate adds native Go tests and builds on Linux, Windows and macOS, so OS-specific compile/runtime problems are caught before release.

- Shared workflow: [reusable-cross-platform-build.yml](https://github.com/Ivan-VHS/SAM/blob/main/.github/workflows/reusable-cross-platform-build.yml)
- Canonical quality/release checklist: [200-point standard](https://github.com/Ivan-VHS/SAM/blob/main/docs/standards/ENGINEERING_AND_RELEASE_200.md)
- Release publisher: existing `.github/workflows/release.yml`; remains authoritative for Linux/Windows/macOS binaries and checksums.
- Initial native matrix: Ubuntu 24.04, Windows Server 2022 and macOS 14.
- ARM64/mobile/signing/notarization are not claimed by this initial gate.
