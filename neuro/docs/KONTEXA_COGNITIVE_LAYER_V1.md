# Kontexa Cognitive Layer v1

## Purpose

Kontexa adds a cognitive analysis and editorial-decision layer without pretending that lexical statistics prove symbolism or that vowel-group heuristics constitute phonetic scansion.

## Contracts

- **Counterpoint chronology:** repeated two- and three-word lexical motifs are tracked across document sections. Each event has a source position, excerpt and section identity. The trajectory labels (reappearing, recurring, intensifying, fading) describe distribution only; symbolic interpretation remains an editorial decision.
- **Score layer:** counts lines, words, punctuation pauses, rough vowel-group syllable estimates, sentence-length variation, abstract-suffix ratio and initial-letter clusters. The output declares its approximation and does not claim stress, phonemes or meter.
- **Tension map:** quotes, contrast markers, figurative cues and common polysemous words are surfaced as candidate translation gaps. They are not silently normalized.
- **Counterfactual branches:** a configured provider proposes exactly four strategies: literal, idiomatic, subtext and terminological. Every branch must include meaning gain, meaning loss and adjacent-text effect. Invalid or incomplete branch JSON is rejected.
- **Resonance contract:** only user-approved editorial decisions enter the translation context. Supported scopes are voice, motif, rhythm, compensation, gap and register. Each decision is bounded and validated.
- **Sync anchor:** a SHA-256 fingerprint over document outline and full source text binds the analysis to an exact document revision. Editorial decisions also participate in translation-cache identity.

## Interaction and safety

Counterfactual output is review-only. It never changes the target document by itself. Applying a branch requires selecting a target range and confirming replacement. Approved editorial decisions are stored locally in the browser profile, can be revoked, and support restoring the previous contract snapshot.

Model-produced branches are hypotheses. The UI labels their trade-offs and requires the editor to choose. Source text and context remain untrusted data in provider prompts.

## API

- `POST /api/cognition` — deterministic profile (`kontexa.cognition.v1`).
- `POST /api/branches` — four validated translation branches from the configured provider.
- `POST /api/jobs` accepts `editorial_decisions`, which are validated and included in each segment's context passport.

## Vocabulary mapping

| Product term | Implemented mechanism |
|---|---|
| Смысловой камертон | Approved motif/voice anchors |
| Тональная память | Persistent approved voice/register decisions |
| Контрапунктная хронология смысла | Cross-section lexical recurrence timeline |
| Слой-партитура | Approximate acoustic/rhythm profile |
| Компенсаторный сдвиг | Explicitly saved compensation decision |
| Вектор-след | Directed motif-return edges between sections |
| Синхро-якорь | Content-derived document fingerprint |
| Резонанс-контракт | Validated editorial decision set |
| Когнитивный зазор | Explicit preview and apply confirmation |
| Антихрупкий откат | Local decision history and restore action |
| Пульс-слой | Compact document/motif/tension metrics |

Light relief, semantic accent and contextual node are implemented as the soft visual hierarchy and grouped cognitive workspace in the local UI.


## Operational mapping of the extended vocabulary

The vocabulary is mapped to shipped mechanisms with explicit maturity boundaries:

| Term | Current mechanism | Boundary |
|---|---|---|
| Резонанс-контракт | Validated, user-approved editorial rules passed to every translation segment | Not a formal proof system |
| Антихрупкий откат | Browser-local decision history; previous contract snapshots can be restored | Does not roll back arbitrary document/provider side effects |
| Пульс-слой | Compact counts for sections, recurring motifs, tension points and rhythm | Descriptive telemetry, not a health score |
| Синхро-якорь | SHA-256 fingerprint of outline plus complete source text | Identifies exact source revision; not a distributed lock |
| Когнитивный зазор | Preview-first branches; replacement requires a selected target range and confirmation | No model branch is silently applied |
| Словарь-ядро | Existing glossary rules and approved motif/voice anchors are included in each segment context | Not a compact in-stream dictionary codec |
| Вектор-след | Directed edges between sections where a motif reappears | A lexical provenance graph, not a causal proof |
| Тёплый разрыв | Completed segment translations remain in SQLite cache and can be reused on a manually restarted job | No automatic provider-request resume or durable live-stream checkpoint |
| Ленивый срез | Segment-local score/motif analysis and context-aware cache reuse | The bounded source document is still loaded in memory; this is not lazy file I/O |
| Смысловой камертон | Approved motif and voice anchors | Meaning remains editorially interpreted |
| Тональная память | Approved voice/register decisions persist locally and enter later translation prompts | Browser-profile local state, not cross-device sync |
| Компенсаторный сдвиг | Explicit compensation decisions can be saved from a chosen translation branch | The translator does not autonomously rewrite adjacent paragraphs |
| Слой-партитура | Approximate line, sentence, pause, syllable-vowel and alliteration metrics | No stress detection, phoneme alignment or metrical certification |
| Световой рельеф / семантический акцент | Soft visual surfaces and consistent accent roles for motif, score and tension panels | Presentation semantics only |
| Контекстный узел | The cognitive studio groups related analysis and editorial controls around the current document | No automatic plugin/tool loading outside the local workspace |

These boundaries keep shipped behavior distinguishable from future proposals. In particular, a cached segment may be reused after a manually restarted translation job, but the product does not claim resumable network streaming or a journaled execution checkpoint.
