# Native neural runtime

The native C11 integration imports Pytyliki's bounded dense-network suite and memory arena.

## Runtime modules

- **Sokk:** bounded dense neural layer/inference primitives.
- **Above AL:** bounded learning/training operations.
- **Jumpju:** batch inference support.
- **Diogo:** model/runtime metadata validation.
- **Ghostery:** policy/admission guard; not an OS sandbox.
- **SELITOL:** federation peer metadata/quorum validation; not secure weight aggregation or network transport.
- **Memory arena:** typed views, caller-sized allocation, checkpoints and secure wipe/free helpers.
- **Linear resource registry:** dynamically growing resource slots and shared-borrow leases, limited by available memory and the public handle index width.

The CMake project builds the neural and memory components as separate static libraries. Upstream tests are included and run by CTest.

## Capability boundary

This is a dense feed-forward runtime with explicit caller-selected memory budgets at application boundaries. It is not the RVoid decoder-only Transformer, does not ship model weights or a tokenizer, and does not provide a GPU backend, multimodal foundation model or secure aggregation protocol. Training remains an explicit caller-selected operation and must be governed by a separate host policy.

## Test

```sh
bash scripts/test_neuro_native.sh
```
