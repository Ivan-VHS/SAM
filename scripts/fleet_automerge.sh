#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="${1:-.github/federation-repos.json}"
DRY_RUN="${DRY_RUN:-0}"

fail() {
  printf '[ERROR] %s\n' "$*" >&2
  exit 1
}

for command_name in gh jq go; do
  command -v "$command_name" >/dev/null 2>&1 || fail "'$command_name' is required."
done

[[ -f "$CONFIG_FILE" ]] || fail "Configuration file not found: $CONFIG_FILE"
jq -e '
  (.schema_version == 1)
  and (.repositories | type == "array")
  and ((.merge_method // "squash") | IN("squash", "merge", "rebase"))
  and all(.repositories[]; (.repo | type == "string" and test("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")))
' "$CONFIG_FILE" >/dev/null || fail "Invalid SAM federation configuration."

gh auth status >/dev/null 2>&1 || fail "GitHub CLI is not authenticated."

GATE_BUILD_DIR="$(mktemp -d)"
trap 'rm -rf "$GATE_BUILD_DIR"' EXIT
go build -o "$GATE_BUILD_DIR/sam-mq-gate" ./cmd/mq-orchestrator

METHOD="$(jq -r '.merge_method // "squash"' "$CONFIG_FILE")"
REPOS="$(jq -r '.repositories[] | select(.enabled == true) | .repo' "$CONFIG_FILE")"

[[ -n "$REPOS" ]] || {
  echo "[FLEET-AUTOMERGE] No enabled repositories configured."
  exit 0
}

while IFS= read -r repo; do
  [[ -n "$repo" ]] || continue
  echo "[FLEET-AUTOMERGE] Scanning $repo"

  allowed_bases="$(jq -c --arg repo "$repo" '.repositories[] | select(.repo == $repo) | (.base_branches // ["main"])' "$CONFIG_FILE")"
  prs_json="$(gh pr list -R "$repo" --state open --limit 100 --json number,title,isDraft,reviewDecision,labels,baseRefName)"

  while IFS= read -r pr; do
    number="$(jq -r '.number' <<<"$pr")"
    title="$(jq -r '.title' <<<"$pr")"
    draft="$(jq -r '.isDraft' <<<"$pr")"
    review="$(jq -r '.reviewDecision // "REVIEW_REQUIRED"' <<<"$pr")"
    base="$(jq -r '.baseRefName' <<<"$pr")"

    # Resolve required checks and review threads into the canonical Go policy input.
    checks_json="$(gh pr checks "$number" -R "$repo" --json state,bucket 2>/dev/null || printf '[]')"
    checks_present="$(jq -r 'type == "array" and length > 0' <<<"$checks_json" 2>/dev/null || printf 'false')"
    ci_green="$(jq -r 'type == "array" and length > 0 and all(.[]; ((.state // "") == "SUCCESS") or ((.bucket // "") == "pass"))' <<<"$checks_json" 2>/dev/null || printf 'false')"

    threads_resolved="false"
    if threads_json="$(gh api graphql \
      -f query='query($owner:String!, $name:String!, $number:Int!) { repository(owner:$owner, name:$name) { pullRequest(number:$number) { reviewThreads(first:100) { nodes { isResolved } pageInfo { hasNextPage } } } } }' \
      -F owner="${repo%/*}" -F name="${repo#*/}" -F number="$number" 2>/dev/null)"; then
      threads_resolved="$(jq -r '
        .data.repository.pullRequest.reviewThreads as $threads
        | ($threads.pageInfo.hasNextPage == false)
          and all($threads.nodes[]; .isResolved == true)
      ' <<<"$threads_json" 2>/dev/null || printf 'false')"
    fi

    approvals=0
    [[ "$review" == "APPROVED" ]] && approvals=1
    labels_json="$(jq -c '[.labels[]?.name]' <<<"$pr")"
    auto_merge_intent="$(jq -r 'any(.[]; ascii_downcase == "auto-merge" or ascii_downcase == "automerge")' <<<"$labels_json")"

    decision_input="$(jq -cn \
      --arg repo "$repo" \
      --arg id "$number" \
      --arg title "$title" \
      --argjson draft "$draft" \
      --argjson checks_present "$checks_present" \
      --argjson ci_green "$ci_green" \
      --argjson approvals "$approvals" \
      --argjson threads_resolved "$threads_resolved" \
      --argjson auto_merge_intent "$auto_merge_intent" \
      --argjson labels "$labels_json" \
      '{
        repo: $repo, id: $id, title: $title, draft: $draft, open: true,
        checks_present: $checks_present, ci_green: $ci_green,
        approvals: $approvals, required_approvals: 1,
        threads_resolved: $threads_resolved,
        auto_merge_intent: $auto_merge_intent, labels: $labels
      }')"

    decision_status=0
    if ! decision_json="$(printf '%s\\n' "$decision_input" | "$GATE_BUILD_DIR/sam-mq-gate" evaluate)"; then
      decision_status=$?
    fi
    if [[ -z "${decision_json:-}" ]]; then
      echo "  -> #$number Go merge gate returned no result; skipped."
      continue
    fi
    if [[ "$(jq -r '.ok // false' <<<"$decision_json")" != "true" ]]; then
      reason="$(jq -r '.error.message // "invalid gate result"' <<<"$decision_json")"
      echo "  -> #$number policy evaluation failed: $reason; skipped."
      continue
    fi
    if [[ "$(jq -r '.decision.allowed // false' <<<"$decision_json")" != "true" ]]; then
      reason="$(jq -r '.decision.reason // "blocked by policy"' <<<"$decision_json")"
      echo "  -> #$number blocked by canonical Go policy: $reason"
      continue
    fi

    # Queue the PR for GitHub auto-merge. Never use an immediate merge or bypass flag.
    if [[ "$DRY_RUN" == "1" ]]; then
      echo "  -> [DRY_RUN] eligible: gh pr merge $number -R $repo --auto --$METHOD"
    else
      gh pr merge "$number" -R "$repo" --auto "--$METHOD"
      echo "  -> #$number auto-merge requested; GitHub retains final policy enforcement."
    fi
  done < <(jq -c '.[]' <<<"$prs_json")
done <<<"$REPOS"
