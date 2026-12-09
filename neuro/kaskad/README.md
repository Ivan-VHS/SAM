# Kaskad computational research assets

This directory preserves the K3-ETM-25 25-model research catalogue, its JSON Schema, K3 reference vectors and finite conformance corpus. These sources are imported from Kaskad and retain their original epistemic status.

## Catalogue invariants

- Five model categories and 25 research entries.
- Registry role: `research_model_catalogue_not_theorem_registry`.
- Every current entry remains `not_proved`, `not_implemented` and `not_reviewed`.
- Finite reference vectors are labeled `reference_expected_not_execution_pass`.
- K3 radix/coefficient invariants are preserved; the canonical core is not mutated.

The K3-ETM-25 catalog records formal contracts, explicit assumptions, finite checks, boundaries and open proof obligations. It is research material, not an executable neural network or theorem registry.

## Additional model

`hc-crg-resilience-model.v1.json` is a finite facility service-availability model. SAM validates its stated probability equation and checks that the evidence boundary excludes biological viability, human survival, identity or memory.

## Verification

```sh
python scripts/validate_neuro_contracts.py
```

The validator checks both K3 schemas, model maturity states, reference-vector maturity markers and the finite infrastructure availability calculation. It does not promote any research statement to a theorem.
