# Polyglot Fabric 1.0 bootstrap

Polyglot Fabric is the shared mixed-language build and execution contract for this repository. It has two cooperating backends:

- **Native:** host-native compiler/runtime adapters, with explicit C ABI/FFI boundaries.
- **WASM:** WASI-targeted components with a versioned WIT interface contract.

The scheduler models work as a dependency DAG. Independent component tasks can compile concurrently; dependent tasks wait for prerequisites. A source section can select `mode=native` or `mode=wasm`.

## Mixed-language source format

A `.poly` file contains explicit language sections. Language names must be present in the repository's `.github/language-engineering.v1.json` registry or be a supported alias. Repositories without that registry use source-extension discovery.

```text
%%[language=Python id=prepare mode=native]
print("prepare component")
%%[end]

%%[language=JavaScript id=interface depends=prepare mode=native]
export function mount() { return "ready"; }
%%[end]
```

Each section is extracted to an isolated source file while retaining component identity and declared dependencies. Duplicate IDs, unknown languages, malformed headers, missing dependencies and dependency cycles are rejected before compilation.

## Commands

Run from the repository root:

```sh
python .polyglot/fabric.py doctor
python .polyglot/fabric.py self-test
python .polyglot/fabric.py inspect path/to/app.poly
python .polyglot/fabric.py build path/to/app.poly --mode auto --jobs 4
python .polyglot/fabric.py build path/to/app.poly --mode wasm --strict
```

`doctor` reports registered adapters and whether their command entrypoints are on PATH. `build` compiles components with configured and available compiler commands, and packages every extracted source plus `artifact-manifest.v1.json`. `--strict` rejects source-only components. A compiler command being present does not prove its SDK, sysroot or target libraries are installed; a real compile remains the qualification test.

## Adapter contract

Register a language adapter in `.polyglot/fabric.v1.json` as an argv array (never a shell command string). Supported placeholders are `{source}`, `{output}`, `{root}` and `{module}`. Native and WASM commands are independent. The WIT contract is in `.polyglot/interfaces/component.wit`.

The bootstrap deliberately does not claim that an unconfigured language has been compiled, or that separate modules have been linked into one executable. Add a project-qualified linker adapter when a target application needs a single executable. Keep external side effects, credentials and device access out of compiler adapters.

## Runtime boundary

This is an executable first runtime layer: mixed-source parser, dependency validator, parallel adapter scheduler, toolchain doctor and component-bundle packager. It is not a universal VM. Compiler/runtime adapters, ABI shims, WIT bindings, platform targets and final linkers must be qualified individually in each repository.