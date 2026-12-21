#!/usr/bin/env bash
set -euo pipefail
if ! git rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "ERROR: run from inside a Git repository" >&2
  exit 2
fi
cd "$(git rev-parse --show-toplevel)"
warnings=0
warn() {
  warnings=$((warnings + 1))
  printf 'WARN: %s\n' "$1"
  printf '::warning title=Repository layout audit::%s\n' "$1"
}
for required in README.md LICENSE .gitignore docs/REPOSITORY_STRUCTURE_PROFILE.md .github/workflows; do
  [ -e "$required" ] || warn "Missing repository baseline: $required"
done
while IFS= read -r -d '' path; do
  case "$path" in
    */node_modules/*|node_modules|*/__pycache__/*|__pycache__|*/.venv/*|.venv|*/.pytest_cache/*|.pytest_cache|*/.idea/*|.idea/*|*/.vs/*|.vs/*)
      warn "Tracked generated/developer path candidate: $path" ;;
    build/*|dist/*|out/*|target/*|coverage/*|.cache/*|*/build/*|*/dist/*|*/out/*|*/target/*|*/coverage/*|*/.cache/*)
      warn "Tracked build/cache path candidate: $path" ;;
    */misc/*|misc/*|*/stuff/*|stuff/*|*/temp/*|temp/*|*/tmp/*|tmp/*|*/backup/*|backup/*|*/old/*|old/*|*/final/*|final/*)
      warn "Ambiguous directory name requires review: $path" ;;
  esac
done < <(git ls-files -z)
tracked=$(git ls-files | wc -l | tr -d ' ')
printf 'INFO: tracked files: %s\n' "$tracked"
printf 'INFO: read-only advisory audit; no files modified.\n'
printf 'SUMMARY: %s warning(s).\n' "$warnings"
exit 0
