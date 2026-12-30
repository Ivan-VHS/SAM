#!/usr/bin/env bash
set -euo pipefail
trap 'printf "SAM_BASH_CONTRACT failed at line %s: %s\\n" "$LINENO" "$BASH_COMMAND" >&2' ERR

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat >"$TMP/gh" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail
case "${1:-} ${2:-}" in
  "auth"*)
    exit 0
    ;;
  "pr list")
    printf '%s\n' "${SAM_MOCK_PRS:-[]}"
    ;;
  "pr checks")
    printf '%s\n' "${SAM_MOCK_CHECKS:-[]}"
    ;;
  "api graphql")
    printf '%s\n' "${SAM_MOCK_THREADS}"
    ;;
  "pr merge")
    printf '%s\n' "$*" >>"${SAM_MOCK_LOG}"
    ;;
  *)
    echo "unexpected gh call: $*" >&2
    exit 90
    ;;
esac
MOCK
chmod +x "$TMP/gh"

export PATH="$TMP:$PATH"
export SAM_MOCK_LOG="$TMP/calls.log"
export DRY_RUN=1
export SAM_MOCK_PRS='[{"number":7,"title":"feat(queue): enable verified auto merge","isDraft":false,"reviewDecision":"APPROVED","labels":[],"baseRefName":"main"}]'
export SAM_MOCK_CHECKS='[{"state":"SUCCESS","bucket":"pass"}]'
export SAM_MOCK_THREADS='{"data":{"repository":{"pullRequest":{"reviewThreads":{"nodes":[{"isResolved":true}],"pageInfo":{"hasNextPage":false}}}}}}'

output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"
grep -q '\[DRY_RUN\] eligible' <<<"$output"
[[ ! -s "$SAM_MOCK_LOG" ]]

export SAM_MOCK_PRS='[{"number":8,"title":"feat(queue): must reject red checks","isDraft":false,"reviewDecision":"APPROVED","labels":[],"baseRefName":"main"}]'
export SAM_MOCK_CHECKS='[{"state":"FAILURE","bucket":"fail"}]'
output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"
grep -Eq 'checks are failed, pending, or unavailable|no complete all-green check set' <<<"$output"

export SAM_MOCK_PRS='[{"number":9,"title":"feat(queue): must reject missing review","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","labels":[],"baseRefName":"main"}]'
output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"
grep -q 'no approved human review' <<<"$output"

export SAM_MOCK_PRS='[{"number":10,"title":"feat(queue): must reject unresolved threads","isDraft":false,"reviewDecision":"APPROVED","labels":[],"baseRefName":"main"}]'
export SAM_MOCK_CHECKS='[{"state":"SUCCESS","bucket":"pass"}]'
export SAM_MOCK_THREADS='{"data":{"repository":{"pullRequest":{"reviewThreads":{"nodes":[{"isResolved":false}],"pageInfo":{"hasNextPage":false}}}}}}'
output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"
grep -q 'unresolved or incomplete review threads' <<<"$output"

echo "SAM_BASH_CONTRACT:PASS"
