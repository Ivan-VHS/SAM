# Copyright and source-provenance audit — SAM

**Audit date:** 2026-12-18  
**Scope:** current `main` tree at PR creation; 237 tracked paths.  
**Root license:** Apache-2.0 (root LICENSE).

## Result

The repository's `neuro/licenses/` directory holds license texts for internal sibling projects, not identified external source copies.

## Reviewed provenance
- `neuro/licenses/KASKAD-APACHE-2.0.txt`, `PYTYLIKI-MIT.txt` and `REAPER-APACHE-2.0.txt` are internal project provenance records.
- Language manifests exist for Go, C#, Kotlin, Rust and TypeScript; these describe dependency surfaces and are not themselves copied dependency sources.
- No obvious foreign `vendor/`, `third_party/` or `upstream/` source directory was identified in the recursive tree.

## Risk and limits

The direct and transitive package set across the different language ecosystems still needs a consolidated SBOM/license-policy check. This source-tree review does not certify package-level compatibility or any remote dependency's current terms.

This is a current-tree path and document review, not a legal opinion, trademark clearance, exhaustive source-similarity scan, binary/media rights review, or audit of every historical branch and commit. Where provenance is unknown, confirm it with the author/rightsholder; do not infer infringement from a filename or license difference.

## Maintainer checklist

- Keep project ownership notices intact.
- Keep internal cross-repository license records adjacent to integrated code.
- Document any external source, media, font, data or text before adding it.
- Re-run a package-level license/SBOM check when dependencies change.
