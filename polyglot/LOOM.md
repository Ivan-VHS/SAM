# Polyglot Loom — parallel runtime and build fabric

Polyglot Loom is the repository-level coordinator above existing language ABIs. It unifies independently implemented modules without forcing every language into one compiler or process.

## Capabilities

- Extract several language blocks from one `.loom` source into normal files.
- Build a task/dependency graph for build, run and test phases.
- Schedule independent commands concurrently up to a configurable limit.
- Start `mode=service` tasks with `up`, monitor exits and apply bounded restart policies.
- Support custom compiler/runtime commands; basic single-file defaults are provided for C, C++, Rust and common interpreted languages.
- Preserve existing C ABI boundaries for in-process native interoperability; use explicit IPC or WASM/WASI for unsuitable runtimes.

This is a coordinator, not a universal compiler, kernel scheduler or security sandbox. Every compiler/runtime must be installed and target-qualified. Unknown languages can be split but need explicit `run=` / `build=` commands or manifest tasks.

## Mixed-language source

```text
%%module id=policy language=python file=src/policy.py run="python {file}"
print("policy ready")
%%end
%%module id=ui language=javascript file=src/ui.mjs run="node {file}" depends=policy
console.log("ui started")
%%end
```

Independent blocks run concurrently. A `depends=` edge waits for the upstream task to finish successfully. For services, dependencies establish startup order; use a health check where readiness matters.

For compiled modules, set `build="compiler ... {file} -o {artifact}"` and optionally `run="{artifact}"`. Commands are argument arrays; no shell expansion is performed. Available placeholders: `{root}`, `{file}`, `{artifact}`, `{out}`. For multi-file projects call the repository's real CMake, Cargo, dotnet, Gradle or other native build system.

## Commands

```sh
python polyglot/loom.py split polyglot/examples/mixed.loom --out build/polyglot/generated
python polyglot/loom.py validate build/polyglot/generated/loom.json
python polyglot/loom.py run build/polyglot/generated/loom.json --jobs 4
python polyglot/loom.py build polyglot/loom.json --jobs 4
python polyglot/loom.py all polyglot/loom.json --jobs 4
python polyglot/loom.py up polyglot/loom.json
python -m unittest discover -s polyglot/tests -v
```

`build`, `run` and `all` select task phases and include prerequisites. `up` starts services and one-shot prerequisites, monitors service processes and stops them on Ctrl-C. Services default to a bounded `on-failure` policy (five restarts); set `restart=never` or `restart=always` explicitly. Process spawn is not application readiness.

## Manifest and boundaries

`polyglot/loom.json` is a deliberately empty workspace template: repository-specific commands are not guessed. Each task needs a unique ID and non-empty command array; `depends_on` expresses ordering; `cwd` is confined to the project root. See `loom.schema.json`.

Native in-process modules use the repository's existing versioned ABI. Keep C++ exceptions/types and allocator ownership inside their module. Managed runtimes use a supported FFI or run out-of-process. Shaders/declarative inputs are build artifacts, not long-running services.

Parallel means independent work runs concurrently; it does not mean every language burns CPU continuously while idle. Loom is not a sandbox: run untrusted modules inside an OS/container sandbox with explicit capabilities and resource limits.

Conformance tests cover mixed-file parsing, path traversal, dependency cycles and task ordering. Claim language support only after its toolchain, ABI, target and behavior are independently tested.
