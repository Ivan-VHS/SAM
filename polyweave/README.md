# PolyWeave Runtime Fabric

PolyWeave is the repository-local execution fabric for mixed-language programs. One `.pwx` source file may contain independently compiled or interpreted language modules. Independent modules run concurrently in separate OS processes; `after=` edges define explicit dependencies and make producer artifacts available to consumers.

## Run

```sh
python polyweave/runtime.py doctor
python polyweave/runtime.py validate polyweave/examples/mixed.pwx
python polyweave/runtime.py run polyweave/examples/mixed.pwx --jobs 4
python -m unittest discover -s polyweave/tests -v
```

The project manifest registers command-array adapters for C11/C17, C++17/C++20, Rust 2021/2024, Python, JavaScript, TypeScript, Go, Bash, PHP, Lua, Ruby, Java, Kotlin, Swift, C#, Zig, Odin, Dart and the repository-qualified Reaper CLI where available. `doctor` reports which toolchains are actually installed. A registered adapter is an execution route, not proof that its compiler is installed or that every project feature is qualified. The `language_surfaces` list preserves the repository's actual language roles and identifies contract-only or target-specific surfaces.

## One file, multiple languages

The example `examples/mixed.pwx` contains Python, JavaScript, C11 and Bash modules in one file. The first two occupy the same parallel layer. The C11 and Bash consumers start after Python finishes and both read its generated artifact through `POLYWEAVE_DEPENDENCY_PREPARE`.

A module header has the form `@module ID LANGUAGE [after=ID,ID] [timeout=SECONDS]`; `@end` closes its body. Prefix a source line beginning with `@` with another `@` to escape the container marker. Module IDs and language adapters must be declared; unknown languages and dependency edges are rejected.

## Interoperability model

- Process isolation is the default, so different language runtimes can coexist without sharing an unsafe address space.
- Directed dependency edges carry artifact-directory paths and a JSON dependency map in the environment.
- C/C++/C#/Rust in-process interop remains behind each repository's separately qualified, versioned C ABI. No foreign exception unwinding or allocator ownership transfer is implied.
- The scheduler runs independent tasks concurrently with a bounded worker pool, per-module timeouts, captured logs and dependency-failure propagation.
- No implicit all-to-all synchronization, live grammar mutation, runtime download or privilege escalation is performed.

## Safety and qualification

Treat `.pwx` files as executable source. Run only trusted project files. Commands are argument arrays executed without a shell, but this runner is not an OS sandbox; use an external container or OS sandbox for untrusted code. Toolchains must be installed separately. Unsupported project DSLs (for example, proof-only, shader-only or contract-only surfaces) need their own reviewed adapter before execution.
