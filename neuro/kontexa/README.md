# Kontexa deterministic cognition

This package integrates Reaper's standard-library-only Kontexa cognition, document engine and loopback-only local model adapter.

## Operations

- Uses a reversible Structural Shield for fenced/indented code, HTML/script/style/preformatted regions, templates, placeholders, URLs, links and Markdown tokens.
- Segments documents semantically and reconstructs the exact source; maximum input is 60,000 Unicode code points and chunk sizes are bounded.
- Builds a document context graph, heading path, entity/term context passport and rolling neighbour context.
- Enforces glossary hard_lock, preferred and do_not_translate rules, longest lock first, with conflict rejection.
- Checks protected token counts, numeric/unit signatures and glossary lock integrity. Ambiguity, reference and negation checks remain review signals.
- Masks fenced code, inline code and markup while retaining source newlines.
- Builds bounded document sections and a stable SHA-256 content sync anchor.
- Detects repeated lexical motifs and emits a section-to-section vector trail.
- Estimates reading rhythm, syllable groups, pause density, sentence-length variation and alliteration candidates.
- Emits possible polysemy, contrast, quoted-concept and figurative-language tension points.
- Normalizes editorial decisions only when each record explicitly carries approved=true.
- Parses exactly four counterfactual editorial branches: literal, idiomatic, subtext and terminological.

## Offline model boundary

The backward-compatible OpenAICompatibleProvider name now denotes a local-only transport. It accepts only http://127.0.0.1 and the /v1 Chat Completions route. It rejects HTTPS/remote hosts, DNS names, loopback lookalikes, API keys, redirects and proxy-environment routing. It sends no credential headers. Use the DAK Offline AI host as the local endpoint.

No hosted provider is available through this adapter. An offline model and its weights must already be installed locally. Model quality depends on the exact model, tokenizer, runtime and hardware.

## Evidence boundary

All lexical/rhythm features are deterministic heuristics. Vowel groups are not phonetic scansion; motif recurrence is not semantic interpretation; tension candidates are not a determination of authorial intent. Counterfactuals are alternatives for human review, not an autonomous selection mechanism.

The module does not train foundation-model weights. It uses a separately installed local model for generation and a local SQLite translation cache.

## Verification

~~~sh
PYTHONPATH=neuro python -m unittest discover -s neuro/tests -p 'test_kontexa*.py' -v
~~~
