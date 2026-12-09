# Kontexa deterministic cognition

This package integrates Reaper's standard-library-only Kontexa cognition, document engine and optional OpenAI-compatible provider adapter.

## Operations

- Uses a reversible Structural Shield for fenced/indented code, HTML/script/style/preformatted regions, templates, placeholders, URLs, links and Markdown tokens.
- Segments documents semantically and reconstructs the exact source; maximum input is 60,000 Unicode code points and chunk sizes are bounded.
- Builds a document context graph, heading path, entity/term context passport and rolling neighbour context.
- Enforces glossary `hard_lock`, `preferred` and `do_not_translate` rules, longest lock first, with conflict rejection.
- Checks protected token counts, numeric/unit signatures and glossary lock integrity. Ambiguity, reference and negation checks remain review signals.
- Masks fenced code, inline code and markup while retaining source newlines.
- Builds bounded document sections and a stable SHA-256 content sync anchor.
- Detects repeated lexical motifs and emits a section-to-section vector trail.
- Estimates reading rhythm, syllable groups, pause density, sentence-length variation and alliteration candidates.
- Emits possible polysemy, contrast, quoted-concept and figurative-language tension points.
- Normalizes editorial decisions only when each record explicitly carries `approved: true`.
- Parses exactly four counterfactual editorial branches: literal, idiomatic, subtext and terminological.

## Provider boundary

The optional OpenAI-compatible adapter accepts HTTPS remote URLs or loopback HTTP only, refuses URL credentials/query/fragments, blocks redirects, bounds requests/timeouts/response sizes and uses a local SQLite cache with restrictive file permissions. It is not invoked automatically by SAM, the Reaper CI fixtures or the provider-routing tests. A host must obtain an explicit `remote_allowed` admission from SAM's routing policy before calling a remote provider. The provider's cache is a separate opt-in translation cache and does not use the governed SAM memory ledger.

## Evidence boundary

All lexical/rhythm features are deterministic heuristics. Vowel groups are not phonetic scansion; motif recurrence is not semantic interpretation; tension candidates are not a determination of authorial intent. Counterfactuals are alternatives for human review, not an autonomous selection mechanism.

The module does not call a model, network endpoint, tool or external provider. It does not train weights. It is bounded to 60,000 input characters by the upstream implementation.

## Verification

```sh
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
```
