# RVoid Transformer Architecture v1

**Canonical source:** `domains/rvoid/stdlib/rvoid_model.rpr`  
**Fixture:** `domains/rvoid/examples/rvoid_model.rpr`  
**Status:** Reaper-native architecture contract and parameter estimator; no tensor runtime or trained RVoid weights are included.

## Architecture profile

RVoid v1 targets a decoder-only Transformer with a narrow, explicit architectural profile:

- token embedding table;
- pre-normalization with RMSNorm;
- rotary positional embeddings (RoPE);
- grouped-query self-attention (GQA);
- SwiGLU feed-forward blocks;
- residual paths;
- tied or untied token output projection;
- explicit model precision and weight quantization;
- a tokenizer identity bound to the model artifact.

The first profile deliberately fixes RMSNorm, RoPE and SwiGLU rather than silently accepting configuration combinations that have not been implemented and tested.

## Reaper model descriptor

The 20-field descriptor is versioned as `rvoid.transformer.v1`:

| Index | Field | Contract |
|---:|---|---|
| 0 | schema | `rvoid.transformer.v1` |
| 1 | model_id | Stable model identity |
| 2 | vocab_size | 1,024–262,144 |
| 3 | context_tokens | 128–262,144 |
| 4 | hidden_size | 128–8,192 |
| 5 | layer_count | 1–128 |
| 6 | query_heads | 1–128; divides hidden size |
| 7 | kv_heads | 1–128; divides query heads |
| 8 | ffn_width | hidden size to 8× hidden size |
| 9 | dtype | f16, bf16 or f32 |
| 10–12 | normalization / position / MLP | rmsnorm / rope / swiglu in v1 |
| 13 | tokenizer_id | Stable tokenizer identity |
| 14 | tied_embeddings | Boolean |
| 15 | quantization | none, int8 or int4 |
| 16 | lifecycle | contract_only, validated, bound or disabled |
| 17 | artifact_ref | Opaque trusted model-store reference |
| 18 | artifact_sha256 | SHA-256 digest supplied by trusted artifact process |
| 19 | tokenizer_sha256 | SHA-256 digest supplied by trusted artifact process |

A `contract_only` model has no artifact binding. A `validated` or `bound` model must include an artifact reference and both digests. Reaper checks digest shape only; the trusted loader must perform the actual cryptographic verification and format validation.

## Parameter estimate

For hidden width (H), query-head count (A), KV-head count (K), head width (D=H/A), vocabulary (V), intermediate width (F), and layer count (L):

[
P_{attn}=2H^2+2H(KD)
]

[
P_{mlp}=3HF,qquad P_{norm}=2H
]

[
P_{total}=VH+P_{output}+H+L(P_{attn}+P_{mlp}+P_{norm})
]

`P_output` is zero for tied embeddings and (VH) otherwise. The estimator is metadata arithmetic, not a proof of checkpoint tensor shapes or binary size. The loader must compare the actual tensor inventory against the descriptor before binding the model.

## Execution boundary

`validate_transformer` checks descriptor shape, architecture constraints, lifecycle and provenance fields. `estimate_parameters` calculates a deterministic count. `model_admit` admits only a `bound` descriptor whose input plus requested output fits the declared context.

None of these functions allocates tensors, runs attention, generates tokens, performs gradient updates or verifies file hashes. The current Reaper Neural Systems v1 dense-network implementation is not a Transformer. The RVoid tensor runtime, tokenizer implementation, checkpoint loader and accelerator backend are separate engineering milestones.

## Fixture verification

```sh
python -m reaper --check domains/rvoid/examples/rvoid_model.rpr
python -m reaper domains/rvoid/examples/rvoid_model.rpr
python -m reaper --engine vm domains/rvoid/examples/rvoid_model.rpr
```

Expected marker: `REAPER_RVOID_TRANSFORMER:PASS`.
