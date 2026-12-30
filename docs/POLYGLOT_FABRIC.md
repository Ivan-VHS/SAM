# Polyglot Fabric v1

Polyglot Fabric runs the repository's declared language/toolchain lanes concurrently while preserving each toolchain's own compiler, runtime, package manager, test runner and build outputs.

## Run

From the repository root:

```sh
python tools/polyglot_fabric.py --dry-run --json
python tools/polyglot_fabric.py --jobs 4
```

The first command validates the manifest and prints the execution plan without starting project commands. The second executes the plan with at most four concurrent lanes. Use `--jobs 1` for serial execution or `--timeout 2400` to raise the per-lane timeout cap.

## Execution model

- Independent language lanes run at the same time; `depends_on` forms a DAG for ordered steps such as configure → build → test.
- Every command is an explicit argument array and runs with `shell=False`. No shell pipelines, command substitution or string evaluation are supported.
- `optional: true` lanes are reported as skipped when their native toolchain or declared local prerequisite is absent. Failed prerequisites block dependent lanes.
- Commands run inside this repository. Build directories are isolated under `build/polyglot-fabric/`.
- The runner does not install packages, update lockfiles, provision runtimes, mutate system settings or start automatically on import. Invoke it explicitly.
- The JSON report records each lane's language, command, status, exit code, duration and bounded output.

Polyglot Fabric is an orchestrator, not a universal interpreter: a language lane runs only when its native implementation and required local toolchain are actually present. Specification-only or incomplete language tracks are not promoted to executable status by being listed here.
