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
    repo=""
    while (($#)); do
      if [[ "$1" == "-R" && $# -ge 2 ]]; then
        repo="$2"
        break
      fi
      shift
    done
    if [[ "$repo" == "${SAM_MOCK_REPO:-Ivan-VHS/SAM}" ]]; then
      printf '%s\n' "${SAM_MOCK_PRS:-[]}"
    else
      printf '%s\n' '[]'
    fi
    ;;
  "pr checks")
    printf '%s\n' "$SAM_MOCK_CHECKS"
    ;;
  "api user")
    printf '%s\n' "${SAM_MOCK_LOGIN:-sam-bot}"
    ;;
  "api graphql")
    printf '%s\n' "${SAM_MOCK_THREADS}"
    ;;
  "api repos/"*)
    printf '%s\n' "$SAM_MOCK_FINAL_PR"
    ;;
  "pr merge")
    printf '%s\n' "$*" >>"$SAM_MOCK_LOG"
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
export PR_AUTHOR="chatgpt-test"
export SAM_MOCK_REPO="Ivan-VHS/SAM"
export SAM_MOCK_PRS='[{"number":7,"title":"feat(queue): enable verified auto merge","isDraft":false,"reviewDecision":"APPROVED","labels":[],"baseRefName":"main","headRefOid":"head-7","author":{"login":"contributor"}}]'
export SAM_MOCK_CHECKS='[{"name":"SAM / Workflow Contract","state":"SUCCESS","bucket":"pass"}]'
export SAM_MOCK_GRAPHQL='{"data":{"repository":{"pullRequest":{"headRefOid":"head-7","headRepository":{"nameWithOwner":"Ivan-VHS/SAM"},"latestReviews":{"nodes":[{"state":"APPROVED","commit":{"oid":"head-7"},"author":{"__typename":"User","login":"reviewer"}}],"pageInfo":{"hasNextPage":false}},"reviewThreads":{"nodes":[{"isResolved":true}],"pageInfo":{"hasNextPage":false}}}}}}'

run_fleet() {
  local output rc
  if output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"; then
    printf '%s' "$output"
  else
    rc=$?
    printf '[FAIL] fleet_automerge exited %s:\n%s\n' "$rc" "$output" >&2
    return "$rc"
  fi
}

expect_output() {
  local expected="$1" output="$2"
  if ! grep -Fq -- "$expected" <<<"$output"; then
    printf '[FAIL] expected output to contain: %s\nActual output:\n%s\n' "$expected" "$output" >&2
    exit 1
  fi
}

expect_no_merge() {
  if [[ -s "$SAM_MOCK_LOG" ]]; then
    printf '[FAIL] dry-run unexpectedly recorded a merge command:\n' >&2
    cat "$SAM_MOCK_LOG" >&2
    exit 1
  fi
}

output="$(run_fleet)"
expect_output "lacks explicit 'automerge' opt-in label" "$output"
expect_no_merge

export SAM_MOCK_PRS='[{"number":8,"title":"feat(queue): enable verified auto merge","isDraft":false,"reviewDecision":"APPROVED","labels":[{"name":"automerge"}],"baseRefName":"main","headRefOid":"head-8","author":{"login":"contributor"}}]'
export SAM_MOCK_GRAPHQL='{"data":{"repository":{"pullRequest":{"headRefOid":"head-8","headRepository":{"nameWithOwner":"Ivan-VHS/SAM"},"latestReviews":{"nodes":[{"state":"APPROVED","commit":{"oid":"head-8"},"author":{"__typename":"User","login":"reviewer"}}],"pageInfo":{"hasNextPage":false}},"reviewThreads":{"nodes":[{"isResolved":true}],"pageInfo":{"hasNextPage":false}}}}}}'
output="$(run_fleet)"
expect_output "[DRY_RUN] eligible" "$output"
expect_no_merge

export SAM_MOCK_PRS='[{"number":9,"title":"feat(queue): reject red checks","isDraft":false,"reviewDecision":"APPROVED","labels":[{"name":"automerge"}],"baseRefName":"main","headRefOid":"head-9","author":{"login":"contributor"}}]'
export SAM_MOCK_CHECKS='[{"name":"SAM / Workflow Contract","state":"FAILURE","bucket":"fail"}]'
export SAM_MOCK_GRAPHQL='{"data":{"repository":{"pullRequest":{"headRefOid":"head-9","headRepository":{"nameWithOwner":"Ivan-VHS/SAM"},"latestReviews":{"nodes":[{"state":"APPROVED","commit":{"oid":"head-9"},"author":{"__typename":"User","login":"reviewer"}}],"pageInfo":{"hasNextPage":false}},"reviewThreads":{"nodes":[{"isResolved":true}],"pageInfo":{"hasNextPage":false}}}}}}'
output="$(run_fleet)"
expect_output "no complete all-green check set" "$output"

export SAM_MOCK_PRS='[{"number":10,"title":"feat(queue): reject missing approval","isDraft":false,"reviewDecision":"REVIEW_REQUIRED","labels":[{"name":"automerge"}],"baseRefName":"main","headRefOid":"head-10","author":{"login":"contributor"}}]'
output="$(cd "$ROOT" && bash scripts/fleet_automerge.sh .github/federation-repos.json)"
grep -q 'no approved human review' <<<"$output"

export SAM_MOCK_PRS='[{"number":11,"title":"feat(queue): reject unresolved threads","isDraft":false,"reviewDecision":"APPROVED","labels":[{"name":"automerge"}],"baseRefName":"main","headRefOid":"head-11","author":{"login":"contributor"}}]'
export SAM_MOCK_CHECKS='[{"name":"SAM / Workflow Contract","state":"SUCCESS","bucket":"pass"}]'
export SAM_MOCK_GRAPHQL='{"data":{"repository":{"pullRequest":{"headRefOid":"head-11","headRepository":{"nameWithOwner":"Ivan-VHS/SAM"},"latestReviews":{"nodes":[{"state":"APPROVED","commit":{"oid":"head-11"},"author":{"__typename":"User","login":"reviewer"}}],"pageInfo":{"hasNextPage":false}},"reviewThreads":{"nodes":[{"isResolved":false}],"pageInfo":{"hasNextPage":false}}}}}}'
output="$(run_fleet)"
expect_output "no current-head human approval, unresolved threads, or incomplete review data" "$output"

export SAM_MOCK_PRS='[{"number":12,"title":"feat(queue): reject stale approval","isDraft":false,"reviewDecision":"APPROVED","labels":[{"name":"automerge"}],"baseRefName":"main","headRefOid":"head-12","author":{"login":"contributor"}}]'
export SAM_MOCK_GRAPHQL='{"data":{"repository":{"pullRequest":{"headRefOid":"head-12","headRepository":{"nameWithOwner":"Ivan-VHS/SAM"},"latestReviews":{"nodes":[{"state":"APPROVED","commit":{"oid":"old-head"},"author":{"__typename":"User","login":"reviewer"}}],"pageInfo":{"hasNextPage":false}},"reviewThreads":{"nodes":[{"isResolved":true}],"pageInfo":{"hasNextPage":false}}}}}}'
output="$(run_fleet)"
grep -q 'no current-head human approval, unresolved threads, or incomplete review data' <<<"$output"

echo "SAM_BASH_CONTRACT:PASS"
