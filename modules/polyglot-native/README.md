# Polyglot Native — IVHS ABI v1

A C11 native module host for combining independently implemented language components in one process.

## Scope in this repository

SAM: мост может связывать существующие языковые policy adapters, но не создаёт второй merge-controller. Сетевые побочные эффекты остаются только у явно разрешённого GitHub adapter; Malbolge не становится production policy runtime.

## Included

- Versioned C ABI and fixed-layout values: null, bool, i64, u64, f64, byte views and opaque handles.
- Static module registration and runtime loading of native libraries (`.dll`, `.so`, `.dylib`).
- Function registry, argument-count validation and structured error codes.
- Stable plugin entry point: `ivhs_polyglot_plugin_v1`.
- CMake target and smoke test for registration, loading, dispatch, arity validation and unload.

This is an interop substrate, **not a universal compiler**. A language participates directly when it can emit the documented C ABI or provide a native shim. Languages that normally depend on an interpreter or managed VM keep that runtime unless a separately qualified AOT toolchain removes the dependency.

## Build

```sh
cmake -S modules/polyglot-native -B build/polyglot-native
cmake --build build/polyglot-native --config Release
ctest --test-dir build/polyglot-native --output-on-failure
```

A plugin exports `IVHS_PLUGIN_EXPORT const ivhs_module *ivhs_polyglot_plugin_v1(void)`. Its descriptor and function table must remain valid while loaded. Set the magic, ABI version and struct size from the header. Module and function names must be unique.

C/C++ can use the ABI directly (`extern "C"` for C++). Rust, Zig and Fortran can expose a C ABI. Swift and Objective-C use a C-callable shim. Go typically uses cgo and retains the Go runtime. Python uses a CPython extension/ctypes/CFFI; Java/Kotlin use JNI; JavaScript/TypeScript use Node-API; C# uses P/Invoke or a separately qualified NativeAOT export; Lua, PHP, Ruby, Haskell and Erlang use their extension/FFI mechanisms and retain their normal runtime where applicable. D, Nim, Crystal, Odin, Pascal and Ada require compiler/target qualification. Shell and esoteric languages default to a process boundary.

A language listed here is an integration route, not a claim that its adapter is already implemented or certified. Qualification requires a build, load, invocation, ABI rejection and lifetime/error tests on each claimed target.

## Safety and lifetime

- Byte values are borrowed pointer/length views. Inputs live through the call; returned bytes must remain valid until the next call into that module or unload.
- Opaque handles require an agreed type ID and ownership contract.
- ABI v1 requires `flags == 0`.
- A context is not thread-safe: serialize access or use one context per thread.
- Native plugins run with host-process privileges. Load only trusted libraries. This is not a sandbox.

The module does not compile languages, marshal arbitrary object graphs, sandbox native code, provide distributed RPC or promise zero-runtime support for every language.
