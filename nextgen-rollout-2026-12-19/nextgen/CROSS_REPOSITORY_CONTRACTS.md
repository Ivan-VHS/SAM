# Межрепозиторные контракты Ivan-VHS

Envelope vhs-exchange-envelope/1.0 carries immutable schema/contract IDs, artifact ID/type, timezone-aware timestamp, trace ID, producer, typed payload, SHA-256 integrity and provenance. It transfers evidence, never executable authority.

| Repo | Provides | Consumes | Boundary |
|---|---|---|---|
| Pytyliki | processor profile, measurement receipt, processor control | processor control | read-only, bounded |
| Reaper | compiler diagnostics, app manifest, processor control | app manifest, processor control | explicit effects |
| OPlague | device inventory, package inspection | processor profile | no driver mutation |
| VentuSample | audio render, sample pack | app manifest | DSP/audio stays here |
| DAK | application manifest, Duck capability | reviewed manifests and diagnostics | host preview != kernel |
| Kaskad | proof evidence | none | mathematics-only; finite computation != proof |
| Ynifed | decision record, federation manifest | app manifest, merge decision, proof evidence | snapshot imports only |
| MEMENTO | RIFT record | decision record | local-first |
| SAM | merge decision, repo evidence | app manifest, diagnostics, measurements | GitHub rules authoritative |
| Kungen | curriculum unit | none | authored learning reference |

Contract IDs are immutable; incompatible semantics require a new major version. Consumers validate schema and hashes. Integrations are opt-in and least-privilege. No shared runtime dependency is introduced.
