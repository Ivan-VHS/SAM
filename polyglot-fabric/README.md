# VHS Polyglot Live Fabric

A repository-local orchestration layer for applications composed from multiple programming languages. It complements the repository's existing build system and ABI contracts; it does not replace CMake, Cargo, MSBuild, Reaper, or a native module ABI.

## What it does

- Runs independent language cells concurrently in separate processes.
- Respects the needs dependency graph and skips only cells whose dependencies failed.
- Supports mixed-language PGL files: one physical file can contain Python, JavaScript, C/C++, Rust, Go, C#, Reaper, and other registered language cells.
- Passes structured results between languages through a stable JSON environment contract.
- Discovers installed runtimes with the doctor command; a missing compiler is reported as unavailable, never counted as a pass.
- Uses explicit argument arrays with shell disabled, per-cell working directories, bounded timeouts, and no automatic source rewriting.

The worker registry includes Python, JavaScript, TypeScript, Bash, Ruby, Lua, PHP, Go, Rust, C11, C++20, C#/.NET, Java, Zig, Odin, Dart, Reaper, Pytyliki, QML, GLSL, x86-64 Assembly, Ada, and SPARK. A runtime must actually be installed and qualified on the target before its cells can execute. Additional tools can be registered in manifest.v1.json.

## Commands

Run from the repository root:

~~~sh
python polyglot-fabric/fabric.py self-test
python polyglot-fabric/fabric.py doctor
python polyglot-fabric/fabric.py validate polyglot-fabric/examples/mixed-app.pgl
python polyglot-fabric/fabric.py run polyglot-fabric/examples/mixed-app.pgl --jobs 4
~~~

Use doctor with the required list python,javascript to make those runtime checks mandatory. The jobs option sets the maximum number of concurrent workers; the default is the detected CPU count, capped at 32.

## Mixed-language file format

A PGL file contains explicit cells. The source language is local to each cell:

~~~text
%%[cell id=prepare lang=python]
# Python code
%%[end]

%%[cell id=frontend lang=javascript needs=prepare]
// JavaScript code
%%[end]
~~~

The id is unique. The lang attribute selects a registered runtime. The optional needs attribute is a comma-separated dependency list. Independent cells are scheduled together; dependent cells start only after every dependency succeeds. A failed cell does not stop unrelated cells.

## Cross-language result contract

Each cell receives POLYGLOT_ROOT, POLYGLOT_WORKSPACE, POLYGLOT_CELL_ID, and POLYGLOT_LANGUAGE; POLYGLOT_DEPENDENCIES_JSON contains a JSON object keyed by dependency cell ID. Each direct dependency is also supplied as POLYGLOT_DEPENDENCY_<CELL_ID>_JSON.

A cell can write an object such as {"exports":{"artifact":"build/app"}} to POLYGLOT_RESULT_FILE. The resulting exports object is made available to dependent cells. As a fallback, a program may print a line prefixed with @@POLYGLOT_RESULT followed by a JSON object.

For in-process native modules, keep using a versioned C ABI (or another explicitly qualified ABI). Managed runtimes and scripting languages should cross process boundaries with this JSON contract or a separately versioned IPC contract; C++ exceptions, managed references, allocator ownership, or language-specific objects must not leak across a native ABI.

## Execution model

Always available means all registered language adapters are discoverable and can participate in the same execution graph. The fabric starts workers concurrently when work exists; it does not keep every interpreter/compiler burning CPU in an idle background loop. This provides parallel execution without wasting machine resources.

The runner starts ordinary local processes with the current user's permissions. It is not a security sandbox. Do not execute untrusted cells without an OS/container sandbox and a capability policy. Runtime presence is not a claim of platform qualification, and the registry does not grant kernel, driver, filesystem, network, or GPU privileges.

## Repository compatibility

This layer is additive. Existing product language ownership, polyglot ABI, language-fabric, project manifests, and native build/test pipelines remain authoritative. The standalone GitHub Actions workflow verifies the runner and a Python/JavaScript mixed-file example without forcing every optional toolchain into every product build.
