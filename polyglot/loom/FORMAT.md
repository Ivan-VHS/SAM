# VHS Polyglot Loom v1

Polyglot Loom is an additive, dependency-aware runtime and build-task coordinator. A .loom file is a container of isolated source cells. Each cell keeps its native language and is dispatched to that language's installed compiler or runtime.

## Mixed-language source format

~~~text
%%loom 1
%%cell id=core language=python mode=run
print("CORE_READY")
%%end
%%cell id=ui language=typescript mode=run needs=core
console.log("UI_READY")
%%end
~~~

A cell header accepts id, language, mode, needs and timeout:

- id is unique within the file.
- language selects a registered adapter.
- mode is run, build or check (default: run).
- needs is a comma-separated list of cell IDs that must finish first.
- timeout is a per-cell process timeout in seconds (1–600; default: 60).

Unrelated cells are scheduled concurrently up to --jobs. Dependency-linked cells run in graph order. Each cell has a separate working directory and artifact directory. The runner exports VHS_LOOM_CELL, VHS_LOOM_LANGUAGE, VHS_LOOM_OUTPUT_DIR and VHS_LOOM_DEPENDENCIES to each process. The last variable is a JSON object mapping dependency IDs to their artifact directories.

## Commands

~~~sh
python polyglot/loom/runner.py --check polyglot/loom/examples/mixed-app.loom
python polyglot/loom/runner.py polyglot/loom/examples/mixed-app.loom --jobs 8 --out build/loom
python polyglot/loom/runner.py --list-languages
python -m unittest discover -s polyglot/loom/tests -v
~~~

## Adapter registry

The initial adapters are Python, JavaScript, TypeScript, C11, C++17, Rust, Go, Lua, C#/.NET, Reaper, Bash, Java, PHP, Ruby, Perl, Swift and Haskell. Every adapter is conditional on its toolchain being installed. The runner never installs compilers or silently substitutes a different language. A missing toolchain is an explicit error for an executed cell; --check validates the source container without requiring language toolchains.

## Composition and safety boundaries

- Cell processes are independent. The scheduler provides ordering, bounded concurrency, isolated working directories and dependency artifact paths, not shared-memory magic.
- For in-process native composition, use the repository's versioned C ABI and keep C++/Rust/managed types behind that boundary.
- For cross-process services, use a versioned IPC contract (for example JSON Lines over stdin/stdout or a local socket) with explicit schemas, timeouts and cancellation.
- Language recognition is not proof of compiler, runtime, target or ABI support. CI must qualify each actual adapter and target.
- Commands are argument arrays executed without a shell. Cell source is executable code and must be reviewed like any other program. Run untrusted projects in an OS/container sandbox with resource and capability limits; this runner is not itself a security sandbox.
- build creates cell artifacts; it does not claim that arbitrary artifacts can be linked into one native binary. Native linking requires a compatible target ABI. A composed application may use a supervisor plus ABI/IPC-connected components.

## Current limits

This is a first executable orchestration layer, not a universal compiler. It does not guarantee that every language is installed on every host, that all runtimes can share one address space, or that arbitrary source files can be combined without interface contracts. Unsupported languages are rejected until a tested adapter is added.
