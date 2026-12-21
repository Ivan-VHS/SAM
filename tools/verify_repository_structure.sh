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

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  printf '::error::Repository tree metrics require a Git worktree\n'
  failures=1
else
  tracked_file_count="$(git ls-files | wc -l | tr -d '[:space:]')"
  root_entry_count="$(git ls-files | awk -F/ '!seen[$1]++ { count++ } END { print count+0 }')"
  max_path_depth="$(git ls-files | awk -F/ 'NF > max { max=NF } END { print max+0 }')"
  printf '::notice::Tree metrics: %s tracked files, %s root entries, maximum path depth %s\n' "$tracked_file_count" "$root_entry_count" "$max_path_depth"

  case_collisions="$(git ls-files | LC_ALL=C awk '
    {
      folded = tolower($0)
      if (folded in seen && seen[folded] != $0) {
        print seen[folded] " <-> " $0
      } else {
        seen[folded] = $0
      }
    }
  ')"
  if [[ -n "$case_collisions" ]]; then
    printf '::error::Case-insensitive path collision detected:\n%s\n' "$case_collisions"
    failures=1
  fi

  if ((root_entry_count > 40)); then
    printf '::warning::The root contains %s distinct entries; review ownership and document the top-level domains\n' "$root_entry_count"
  fi
  if ((max_path_depth > 8)); then
    printf '::warning::Maximum tracked path depth is %s; review unusually deep paths\n' "$max_path_depth"
  fi
fi

if ((failures)); then
  printf 'Repository structure validation failed for %s.\n' "$repo"
  exit 1
fi
printf 'Repository structure validation passed for %s.\n' "$repo"
