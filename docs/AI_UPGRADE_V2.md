# SAM Neural Runtime Upgrade v2

**Role:** native C11 neural primitives, bounded inference/training and model conformance. SAM remains a merge-control product outside the `neuro/` runtime; do not confuse repository auto-merge automation with neural autonomy.

## Current baseline

The `neuro/` C11 library has an executable dense feed-forward model representation, model/contract validation, deterministic Sokk inference, one-example Jumpju SGD, Diogo batch inference, Ghostery privacy validation and SELITOL peer-manifest/quorum validation. These are real native algorithms and validators. There is no model artifact loader, production serving process, automatic dataset pipeline or distributed network transport implied by the current peer validation API.

## V2 native capabilities

- Numerically stable softmax and temperature scaling for classification logits.
- Explicit loss functions and metrics with documented reduction semantics.
- Mini-batch training with deterministic shuffling and bounded workspace.
- Optional Adam optimizer state with bias correction, gradient clipping and finite-value preflight.
- Model snapshot/restore through a versioned, digest-verified artifact format owned by a host adapter.
- Quantized inference path only after parity and error-bound tests.
- Cancellation and caller-owned workspace contracts for long workloads.
- Conformance corpus shared with Reaper, Pytyliki and DAK.

## Core invariants

- C11 core remains allocation-free in inference/training calls; caller owns buffers.
- Invalid input, NaN/Inf, overflow, wrong framework or insufficient workspace fails without partial model/output mutation.
- Model loading, filesystem access, network, telemetry and process isolation belong to the host layer.
- Training is opt-in in the contract and never occurs implicitly during inference.
- Privacy defaults deny external transfer, persistence of input data, telemetry, remote updates and dynamic code.
- Federation structs validate descriptors only; they do not prove peer identity or establish authenticated network trust.

## Evaluation and release

Add golden vectors for every activation, loss and optimizer; finite-difference gradient checks; training determinism; convergence fixtures; overflow/underflow and NaN/Inf cases; adversarial dimensions/strides; workspace boundary checks; sanitizer builds; and cross-compiler parity. Publish benchmark inputs, compiler flags, runtime version and model digest.

## Delivery

**P1:** robust numerical primitives and tests.

**P2:** deterministic mini-batch and optimizer state.

**P3:** versioned model artifact host adapter with signature/hash verification.

**P4:** CPU SIMD and optional GPU backend behind the same conformance vectors.

**P5:** local serving lifecycle and evaluation harness with resource budgets, health checks, cancellation and rollback.

A library function is not a production AI service until its host, model artifacts, isolation, tests and operations are separately verified.