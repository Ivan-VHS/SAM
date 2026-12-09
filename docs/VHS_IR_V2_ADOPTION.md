# VHS-IR v2 adoption — SAM polyglot catalog

**Role:** language-pack catalog, per-language frontend adapters and semantic conformance fixtures.  
**Current status:** source-bearing language areas exist; this does not mean their VHS-IR adapters are complete.

## Canonical contract

All executable cross-language modules target **VHS-IR v2**. Reaper owns its semantic contract; the machine schema is [v2 IR schema](https://github.com/Ivan-VHS/Reaper/blob/main/language-fabric/v2/ir.schema.json), and the normative design is [VHS-IR v2 — Unified Executable IR](https://github.com/Ivan-VHS/Reaper/blob/main/docs/VHS_IR_V2_UNIFIED_EXECUTION.md). The shared opcode and repository/language registries are maintained in the Reaper repository under `language-fabric/v2/`.

A repository adapter must preserve the source language's observable behavior, source-byte spans, type identity, evaluation order, errors, ownership/lifetime, effects, ABI and resource limits. An adapter is not complete because a parser accepts a file or because a source-language name appears in a manifest.

## Required adapter lifecycle

1. Identify the exact language, version, dialect, compiler/toolchain and source digest.
2. Parse using the language's authoritative frontend and retain UTF-8 byte source maps.
3. Build a typed semantic model; preserve the source language's runtime profile.
4. Lower only supported constructs into registered VHS-IR v2 operations.
5. Run structural, CFG/dominance, type, effects, ownership, exception, concurrency and target-ABI verification.
6. Execute through a qualified VHS VM or backend and compare against the authoritative language runtime.
7. Publish conformance evidence and the exact implemented feature matrix.

Unverified constructs must fail closed or stay outside the executable module. They must not be silently replaced with a similar-looking operation.

## Language ownership inventory

| Language | Existing source area | Frontend route | Key semantics to preserve |
|---|---|---|---|
| C# | `src/csharp/` | Roslyn | CLR value/reference types, exceptions, delegates, GC, async |
| TypeScript | `src/ts/` | TypeScript compiler API plus ECMAScript bridge | JS runtime coercions, prototypes, promises, exceptions |
| Erlang | `src/erlang/` | BEAM abstract code/SSA | isolated processes, mailbox order, links/monitors, supervision |
| Haskell | `src/haskell/` | GHC Core/STG | lazy evaluation, type classes, thunks, explicit IO |
| Kotlin | `src/kotlin/` | Kotlin compiler IR | nullability, coroutines, JVM/Native layouts, exceptions |
| Malbolge | `src/malbolge/` | strict source decoder and bounded VM bridge | exact opcode, self-modifying memory and execution budget |
| PHP | `src/php/` | PHP AST / VM opcode bridge | dynamic values, references, arrays, generators, exceptions |
| Rust | `src/rust/` | rustc HIR/MIR adapter | ownership, lifetimes, moves, drop order, unsafe boundaries |
| Swift | `src/swift/` | Swift SIL | ARC, exclusivity, value semantics, async/throws |
| Zig | `src/zig/` | Zig compiler semantic/IR adapter | allocator parameters, error unions, comptime, ABI |
| Lua | `lua/` | Lua parser/bytecode adapter | tables, metatables, closures, coroutines, GC |
| SQL | `sql/` | dialect-aware SQL parser and query planner | NULL/three-valued logic, collation, parameters, transactions |
| Bash | `scripts/` (classify individual files before adapter intake) | Bash parser/AST plus execution contract | expansion, quoting, redirection, subshells, pipeline status |
| Go | planned source/adapter intake | go/types and Go compiler SSA metadata | goroutines, channels, defer/panic/recover, Go memory model |

## Required structure per language

Each language pack must contain a versioned profile, authoritative toolchain identity, source fixtures, semantic bridge, VHS-IR v2 producer, verifier fixtures, backend support matrix and differential tests. A single generic parser or transpiler is not acceptable as a substitute for language-specific semantics.

## Execution policy

SAM catalogs and validates adapters; it does not grant host capabilities. Imported source and binary artifacts are inert during intake. Execution occurs only through the common verifier and a supervisor that enforces signed adapter provenance, explicit capability grants and budgets. Malbolge and shell execution require particularly strict step, memory, process and filesystem limits.

## Completion rule

Track every frontend independently as `planned`, `specified`, `partial` or `implemented`. The final state requires proven execution for a declared subset, not complete feature parity by naming alone.
