# SAM — engineering and release core

**Status:** the former cross-repository 200-item checklist is superseded.  
**Canonical architecture:** `.architecture/system-core.v1.json`  
**Human entrypoint:** `SYSTEM_CORE.md`  
**Validation:** `python tools/validate_system_core.py`

The previous document required two universal sets of 100 actions from every product. That made a generic checklist act as a substitute for architecture and pushed unrelated platform, database, networking and release features onto projects that do not own them. This repository no longer treats that list as a mandatory backlog.

SAM's responsibilities are expressed by its five owned core modules:

- **Change intake:** classify changes and determine required evidence.
- **Merge admission:** make fail-closed decisions from fresh, SHA-bound state, reviews, branch protection and CI evidence.
- **Actuator:** perform authorized GitHub mutations only through the production Go worker.
- **Delivery evidence:** record the exact commit, checks, receipts and resulting release state.
- **Composition:** expose one Gatehouse workflow without duplicating policy or the execution boundary.

The same quality goals still apply when they are relevant to SAM, but each capability belongs in its owning module and must be verified by tests and runtime evidence. A checkbox, workflow file, policy declaration or architecture document alone does not mean a feature is implemented.

Project-specific implementation and verification are defined by `.architecture/system-core.v1.json`, its referenced source/test files and the owning CI gates. The former 200-item list remains available through Git history and is not an independent standard or completion score.
