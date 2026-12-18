#!/usr/bin/env bash
set -euo pipefail

repo="${GITHUB_REPOSITORY:-}"
repo="${repo##*/}"
repo="${repo:-$(basename "$PWD")}"
failures=0

require_file() {
  if [[ ! -f "$1" ]]; then
    printf '::error file=%s::required file is missing\n' "$1"
    failures=1
  fi
}
require_dir() {
  if [[ ! -d "$1" ]]; then
    printf '::error file=%s::required directory is missing\n' "$1"
    failures=1
  fi
}
for path in README.md LICENSE CONTRIBUTING.md SECURITY.md .gitignore .gitattributes .editorconfig docs/README.md docs/REPOSITORY_STRUCTURE_PROFILE.md tools/verify_repository_structure.sh .github/workflows/repository-structure.yml; do require_file "$path"; done
for path in .github/workflows docs tools; do require_dir "$path"; done

case "$repo" in
  SAM)
    for path in cmd contracts control-center design-system docs lua neuro policy scripts site sql src tools; do require_dir "$path"; done
    for path in Makefile policy/merge_queue_policy.rpr contracts/merge_gate.v1.json scripts/fleet_automerge.sh; do require_file "$path"; done
    ;;
  *)
    printf '::error::No repository-specific structure profile for %s\n' "$repo"
    failures=1
    ;;
esac
require_file "docs/REPOSITORY_REORGANIZATION_PLAN.md"

for required_link in "REPOSITORY_STRUCTURE_PROFILE.md" "REPOSITORY_REORGANIZATION_PLAN.md"; do
  if [[ ! -f "docs/README.md" ]] || ! grep -Fq -- "$required_link" "docs/README.md"; then
    printf '::error file=docs/README.md::documentation navigation link is missing: %s\n' "$required_link"
    failures=1
  fi
done

if ((failures)); then
  printf 'Repository structure validation failed for %s.\n' "$repo"
  exit 1
fi
printf 'Repository structure validation passed for %s.\n' "$repo"
