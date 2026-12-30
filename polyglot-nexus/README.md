# Polyglot Nexus integration — SAM

This directory registers SAM with the shared Polyglot Nexus execution fabric.

## Project profile

safe GitHub auto-merge policy, eligibility evaluation, queue planning and audit reconciliation.

- **reaper** — confirmed; adapter: nexus.reaper.v1. SAM declares Reaper as the canonical owner of readable merge policy and exposes Reaper productivity actions.

The machine-readable project contract is in project.v1.json.

## What Nexus adds

A .pnx source container can hold multiple language cells in one file. The shared DAK host supervisor parses the cells, validates their dependency graph, compiles or launches cells through language-specific adapters, and starts independent cells concurrently. Dependent cells receive their predecessors' results through the versioned JSON process contract.

~~~text
%% nexus 1
%% cell id=native lang=c11 deps=-
/* native source in its original language */
%% end
%% cell id=glue lang=python3 deps=native
# host-side integration source
%% end
~~~

The list above illustrates the container syntax; each actual cell must use a language adapter registered by the host runner.

## Boundaries

- This manifest does not replace SAM's compiler, native build system, language semantics or tests.
- The project remains the owner of its domain data and source files.
- The shared runner is hosted in DAK at tools/polyglot_nexus.py and runs as an ordinary user-space process.
- Only languages with an installed and tested adapter can execute; a manifest entry alone does not install a compiler.
- No kernel, bootloader, driver, firmware or privileged code is run by the hosted Nexus runner.
- Cross-language data exchange uses declared JSON inputs/outputs by default. Native FFI requires a separate, versioned contract and explicit host policy.

## Integration state

This change adds the project manifest, integration notes and a CI check for the manifest. It deliberately leaves the existing build graph unchanged. A project-specific cell adapter or native ABI is promoted only after its own conformance tests and target evidence pass.
