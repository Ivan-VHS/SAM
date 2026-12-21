# SAM — knowledge map

This is the reader-facing index for the SAM living textbook. It connects the canonical merge policy, queue coordination and language-specific adapters while preserving one policy owner and explicit side-effect boundaries.

## Reading routes

- Newcomer: overview → quickstart → architecture → canonical merge policy → this map.
- Contributor: eligibility contract → adapter implementation → tests → review and release rules.
- Maintainer: policy ownership → merge queue → required CI → safe auto-merge request behavior.

The [document graph](../.knowledge/graph.json), [learning paths](../.knowledge/curriculum.yaml) and [glossary](../.knowledge/glossary.toml) make those relationships machine-readable.

## Canonical material

- [Project overview](../README.md)
- [Getting started](../GETTING_STARTED.md)
- [Architecture](../ARCHITECTURE.md)
- [Polyglot architecture](POLYGLOT_ARCHITECTURE.md)
- [Unified documentation standard](UNIFIED_DOCUMENTATION_STANDARD.md)
- [Engineering completeness profile](REPOSITORY_ENGINEERING_COMPLETENESS_V1.md)
- [Change history](../CHANGELOG.md)

## Local knowledge CLI

~~~sh
python tools/repository_knowledge.py verify
python tools/repository_knowledge.py paths
python tools/repository_knowledge.py map
python tools/repository_knowledge.py search "merge eligibility"
~~~

The verifier checks graph nodes, edges, learning paths and glossary entries. Search runs locally over Markdown. Python 3.11 or newer is required for the standard-library TOML reader.

## Safety and ownership rule

The canonical policy owns the decision; adapters may normalize and transport data. Only the GitHub adapter performs network-side effects, and it may request auto-merge rather than bypass required checks or force an immediate merge. Update this map when ownership or adapter permissions change.
