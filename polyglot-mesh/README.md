# OmniLang Mesh

OmniLang Mesh is a repository-local polyglot task runner. It adds one task graph for parallel execution and mixed-language builds without replacing the repository's native language, build system, ABI, or runtime.

## What it does

- Runs independent language tasks concurrently, with a configurable worker limit.
- Parses mixed-source files (.poly / .vpoly) into separate language blocks.
- Orders dependent tasks with after= edges; a failed prerequisite skips its dependants while unrelated branches continue.
- Discovers locally installed toolchains read-only and reports missing runtimes explicitly.
- Accepts custom build commands as argv arrays (no shell-string evaluation), with a shared artifacts directory for products passed between stages.
- Emits results in stable source/manifest order, regardless of completion order.

Every language still uses its own compiler or runtime. "Available" means a command is discoverable on the current machine, not that every language runtime is installed, licensed, ABI-compatible, or certified.

## Quick start

~~~sh
python polyglot-mesh/runner.py doctor
python polyglot-mesh/runner.py self-test
python polyglot-mesh/runner.py check polyglot-mesh/project.v1.json
python polyglot-mesh/runner.py check polyglot-mesh/examples/parallel.poly
python polyglot-mesh/runner.py run polyglot-mesh/examples/parallel.poly --execute --consent
~~~

The final command executes project code. Only run trusted source and commands. The runner is NOT a sandbox: child processes run as the current user and may access files or network resources allowed by the operating system. Use a disposable container, VM, or OS sandbox for untrusted code.

## One file, several languages

A mixed source file starts each section with %% language. Blocks run concurrently unless a dependency is explicitly declared:

~~~text
%% python id=prepare
print("prepare")

%% javascript id=ui
console.log("ui")

%% cpp id=native after=prepare
#include <iostream>
int main() { std::cout << "native"; }
~~~

Each block is a separate process with its own language state. Output is presented in source order. Use after=task-a,task-b to declare dependencies. Cross-language function calls and shared data structures still need an explicit contract, such as the repository's versioned C ABI, Reaper Language Fabric contracts, or versioned RPC. The scheduler does not merge language semantics.

## Multi-language applications and build graphs

Declare build steps in project.v1.json. A task may use a built-in language profile with a source file, or an explicit argv array for CMake, Cargo, MSBuild, Gradle, npm, or another project-native build tool. Do not encode shell pipelines in argv; use a dedicated script file where a shell is truly required.

Supported argv placeholders: {root}, {source}, {workdir}, {output}, {project}, {artifacts}. The artifacts directory is shared by tasks in the same run, so a later stage can link or package products emitted by prerequisite stages. Add dependency edges with after.

~~~json
{
  "id": "native-core",
  "language_id": "cpp",
  "source": "src/native.cpp",
  "after": [],
  "timeout_seconds": 120
}
~~~

For a project-specific build command:
~~~json
{
  "id": "wasm-package",
  "language_id": "custom-wasm",
  "argv": ["cmake", "--build", "{root}/build-wasm", "--config", "Release"],
  "after": ["native-core"],
  "timeout_seconds": 300
}
~~~

The runner orchestrates stages; it does not infer link flags, generate foreign-language bindings, translate arbitrary source semantics, or promise a single portable binary. Use explicit ABI/RPC contracts and the owning project's build system to compose the final application.

## Project profile

project.v1.json records language surfaces observed in this repository. Its task list is deliberately empty until real build/test commands are mapped from the existing project. This avoids inventing build commands or silently changing the product's canonical language.

## CLI

- doctor — read-only executable discovery.
- self-test — scheduler, dependency, ordering, mixed-source parser, and cycle checks.
- check PATH — validate a manifest or mixed-source file without executing it.
- run PATH --execute --consent — run a manifest or mixed-source file.
- --parallelism N — set 1–64 workers; 0 means automatic.

The built-in adapters cover Python, JavaScript, TypeScript, C, C++, Rust, Go, Java, C#, Swift, Kotlin, Lua, Ruby, PHP, Perl, Bash, PowerShell, Fortran, Haskell, OCaml, Erlang, Elixir, Dart, Scala, Julia, Nim, Zig, D, Reaper, and Pytyliki. Additional languages can use a custom adapter command in a manifest.

## Compatibility and scope

OmniLang Mesh is additive. It does not alter existing C ABI contracts, Reaper vhs.module-call.v1 / Language Fabric contracts, OS ABI, product entry points, or native build definitions. A new language is not production-ready merely because its ID appears here: it needs a matching toolchain, a reviewed adapter, tests, and target-specific evidence.

## Verification

The local self-test is Python-only. CI validates the runner and project manifest; it does not execute application sources or claim that all toolchains are available.
