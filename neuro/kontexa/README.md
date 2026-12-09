# Kontexa deterministic cognition

This package integrates Reaper's standard-library-only `kontexa/cognition.py` analysis module.

## Operations

- Masks fenced code, inline code and markup while retaining source newlines.
- Builds bounded document sections and a stable SHA-256 content sync anchor.
- Detects repeated lexical motifs and emits a section-to-section vector trail.
- Estimates reading rhythm, syllable groups, pause density, sentence-length variation and alliteration candidates.
- Emits possible polysemy, contrast, quoted-concept and figurative-language tension points.
- Normalizes editorial decisions only when each record explicitly carries `approved: true`.
- Parses exactly four counterfactual editorial branches: literal, idiomatic, subtext and terminological.

## Evidence boundary

All lexical/rhythm features are deterministic heuristics. Vowel groups are not phonetic scansion; motif recurrence is not semantic interpretation; tension candidates are not a determination of authorial intent. Counterfactuals are alternatives for human review, not an autonomous selection mechanism.

The module does not call a model, network endpoint, tool or external provider. It does not train weights. It is bounded to 60,000 input characters by the upstream implementation.

## Verification

```sh
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa_cognition.py' -v
```
