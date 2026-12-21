# Rollout: cross-platform engineering gates

The shared reusable gate is \`.github/workflows/reusable-cross-platform-build.yml\` in this repository. Product repositories call it with their real build system and working directory. It is a **build/test gate**, not a substitute for each product's packaging/publishing workflow.

| Repository | Observed stack / current evidence | Shared gate profile | Existing release / build ownership |
|---|---|---|---|
| Pytyliki | C11/CMake; CMake build + CTest already in \`ci.yml\` | CMake, root, BUILD_TESTING=ON | Preserve Desktop Build and publish-delivery workflows |
| Reaper | Reaper language toolchain, Python host/package tests, C17 bootstrap, Node validators | Python verification plus current native C17/Node checks | Preserve Desktop Build and publish-delivery workflows |
| OPlague | Rust workspace; rustfmt, tests, Clippy and desktop crate build | Cargo workspace | Preserve Desktop Build and publish-delivery workflows |
| VentuSample | Native C++20/CMake, Qt 6 desktop; Python is currently used by repository verification tools only | Qt/CMake desktop build with native tests | Preserve existing release.yml and desktop CI; extend the OS matrix |
| DAK | C/C++/CMake, Reaper integration, host tools and multi-platform build workflows | CMake host/native contract build | Preserve OS image and application delivery workflows |
| Kaskad | Python reference package/tests and research corpus; CMake support is present in the repository | Python package and test suite | Preserve kaskad-full-release.yml |
| Ynifed | Python distribution, native YNI build/test and desktop workbench | Python package/test suite | Preserve release.yml; native compiler checks remain owned by ci.yml |
| MEMENTO | Native CMake/Qt desktop and RIFT components | Qt/CMake desktop build | Preserve desktop-build.yml and its release publisher |
| SAM | Go orchestrator plus Lua/SQL and automation assets | Go module under cmd/mq-orchestrator | Preserve existing Go multi-OS release.yml |
| Kungen | MkDocs/Python handbook and offline handbook build | Strict docs build | Preserve publish-handbook.yml |

## Platform acceptance

The shared workflow starts with native Linux x86_64, Windows x86_64 and macOS runners. It does not claim ARM64 coverage. ARM64 must be added as a separate runner/native build or proven cross-build, with its own artifact smoke test. No signing identity, Apple notarization secret, Windows signing certificate, Android keystore, or publish token is fabricated; protected release environments must provide those credentials.

## Rollout sequence

1. Merge this reusable workflow to SAM first.
2. Merge the project wrappers after the reusable workflow is available by immutable commit SHA.
3. Inspect each matrix run; fix platform-specific source/build problems in the owning repository.
4. Connect the passing matrix artifacts to the repository's existing release publisher.
5. Add signing/notarization only after the repository's protected environment contains credentials.
6. Track every A001–A100 and B001–B100 item in the project backlog with test/evidence links.
