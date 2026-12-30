#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="${1:-.github/federation-repos.json}"
POLICY_FILE="${SAM_POLICY_FILE:-.github/auto-merge-omega-policy.v1.json}"
DRY_RUN="${DRY_RUN:-1}"

# Color is presentation-only: it is enabled for an interactive terminal and
# automatically disabled for pipes, CI capture, TERM=dumb and the NO_COLOR standard.
COLOR_OUTPUT=0
if [[ -t 1 && -t 2 && -z "${NO_COLOR:-}" && "${TERM:-dumb}" != "dumb" ]]; then
  COLOR_OUTPUT=1
fi

emit() {
  local level="$1"
  shift
  local label color
  case "$level" in
    section) label="[FLEET-AUTOMERGE]"; color="1;33" ;;
    action)  label="[ELIGIBLE]"; color="1;33" ;;
    skip)    label="[SKIP]"; color="0;37" ;;
    success) label="[REQUESTED]"; color="1;37" ;;
    error)   label="[ERROR]"; color="1;31" ;;
    *)       label="[INFO]"; color="0;37" ;;
  esac

  if [[ "$COLOR_OUTPUT" == "1" ]]; then
    printf '\033[%sm%s\033[0m %s\n' "$color" "$label" "$*"
  else
    printf '%s %s\n' "$label" "$*"
  fi
}

fail() {
  emit error "$*" >&2
  exit 1
}

for command_name in gh jq go; do
  command -v "$command_name" >/dev/null 2>&1 || fail "'$command_name' is required."
done

[[ -f "$CONFIG_FILE" ]] || fail "Configuration file not found: $CONFIG_FILE"
[[ -f "$POLICY_FILE" ]] || fail "Policy file not found: $POLICY_FILE"

jq -e '
  .schema_version == 1
  and (.repositories | type == "array")
  and ((.merge_method // "squash") | IN("squash", "merge", "rebase"))
  and ((.automerge_label // "automerge") | type == "string" and length > 0)
  and all(.repositories[];
    (.repo | type == "string" and test("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$"))
    and ((.base_branches // ["main"]) | type == "array" and length > 0)
  )
' "$CONFIG_FILE" >/dev/null || fail "Invalid SAM federation configuration."

jq -e '
  .schema_version == 1
  and .base_branch == "main"
  and (.merge_method | IN("squash", "merge", "rebase"))
  and .require_explicit_opt_in == true
  and .require_human_approval == true
  and .require_current_head_approval == true
  and .require_resolved_review_threads == true
  and .require_all_checks_successful == true
  and (.blocking_labels | type == "array")
  and (.required_workflows | type == "array" and length > 0)
' "$POLICY_FILE" >/dev/null || fail "Invalid or unsafe SAM auto-merge policy."

gh auth status >/dev/null 2>&1 || fail "GitHub CLI is not authenticated."
PR_AUTHOR="${PR_AUTHOR:-$(gh api user --jq .login)}"
[[ -n "$PR_AUTHOR" ]] || fail "Could not resolve the authenticated GitHub login."

GATE_BUILD_DIR="$(mktemp -d)"
trap 'rm -rf "$GATE_BUILD_DIR"' EXIT
go build -o "$GATE_BUILD_DIR/sam-mq-gate" ./cmd/mq-orchestrator

METHOD="$(jq -r '.merge_method // "squash"' "$CONFIG_FILE")"
AUTOMERGE_LABEL="$(jq -r '.automerge_label // "automerge"' "$CONFIG_FILE")"
BLOCKING_LABELS="$(jq -c '.blocking_labels' "$POLICY_FILE")"
REQUIRED_CHECKS="$(jq -r '.required_workflows[]' "$POLICY_FILE")"
ALLOW_FORKS="$(jq -r '.allow_fork_prs // false' "$POLICY_FILE")"
REPOS="$(jq -r '.repositories[] | select(.enabled == true) | .repo' "$CONFIG_FILE")"

[[ -n "$REPOS" ]] || {
  emit info "No enabled repositories configured."
  exit 0
}

while IFS= read -r repo; do
  [[ -n "$repo" ]] || continue
  emit section "Scanning $repo"

  allowed_bases="$(jq -c --arg repo "$repo" '.repositories[] | select(.repo == $repo) | (.base_branches // ["main"])' "$CONFIG_FILE")"
  prs_json="$(gh pr list -R "$repo" --state open --limit 100 --json number,title,isDraft,reviewDecision,labels,baseRefName,headRefOid,author)"

  while IFS= read -r pr; do
    number="$(jq -r '.number' <<<"$pr")"
    title="$(jq -r '.title' <<<"$pr")"
    draft="$(jq -r '.isDraft' <<<"$pr")"
    review="$(jq -r '.reviewDecision // "REVIEW_REQUIRED"' <<<"$pr")"
    base="$(jq -r '.baseRefName' <<<"$pr")"
    expected_head_sha="$(jq -r '.headRefOid // ""' <<<"$pr")"
    pr_author="$(jq -r '.author.login // ""' <<<"$pr")"

    # Resolve required checks and review threads into the canonical Go policy input.
    checks_json="$(gh pr checks "$number" -R "$repo" --json state,bucket 2>/dev/null || printf '[]')"
    checks_present="$(jq -r 'type == "array" and length > 0' <<<"$checks_json" 2>/dev/null || printf 'false')"
    ci_green="$(jq -r 'type == "array" and length > 0 and all(.[]; ((.state // "") == "SUCCESS") or ((.bucket // "") == "pass"))' <<<"$checks_json" 2>/dev/null || printf 'false')"

    if ! jq -e --arg base "$base" 'index($base) != null' <<<"$allowed_bases" >/dev/null; then
      echo "  -> #$number targets unconfigured base '$base'; skipped."
      continue
    fi

    if [[ "$review" != "APPROVED" ]]; then
      echo "  -> #$number has no approved human review; skipped."
      continue
    fi

    if [[ -z "$expected_head_sha" ]]; then
      echo "  -> #$number has no current head SHA; skipped."
      continue
    fi

    if [[ -z "$pr_author" ]]; then
      echo "  -> #$number has no PR author identity; skipped."
      continue
    fi

    if ! jq -e --arg label "$AUTOMERGE_LABEL" '
      any(.labels[]?; ((.name // "") | ascii_downcase) == ($label | ascii_downcase))
    ' <<<"$pr" >/dev/null; then
      echo "  -> #$number lacks explicit '$AUTOMERGE_LABEL' opt-in label; skipped."
      continue
    fi

    if jq -e --argjson blocked "$BLOCKING_LABELS" '
      any(.labels[]?; ((.name // "") | ascii_downcase) as $name
        | any($blocked[]; ascii_downcase == $name))
    ' <<<"$pr" >/dev/null; then
      echo "  -> #$number has a blocking label; skipped."
      continue
    fi

    conventional_title_re='^(feat|fix|chore|perf|refactor|test|docs|ci|revert)(\([^)]*\))?!?:[[:space:]].+'
    if [[ ! "$title" =~ $conventional_title_re ]]; then
      echo "  -> #$number title is not Conventional Commits; skipped."
      continue
    fi

    if jq -e 'any(.labels[]?.name; IN("do-not-merge", "wip", "hold", "security-review-pending"))' <<<"$pr" >/dev/null; then
      echo "  -> #$number has a blocking label; skipped."
      continue
    fi

    # Require a complete, resolved review-thread set. More than 100 threads is ambiguous here.
    # shellcheck disable=SC2016 # GraphQL uses literal $owner/$name/$number variable names for gh api -f query.
    if ! threads_json="$(gh api graphql \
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

    if [[ "$ALLOW_FORKS" != "true" ]] && [[ "$(jq -r '.data.repository.pullRequest.headRepository.nameWithOwner // ""' <<<"$pr_gate_json")" != "$repo" ]]; then
      echo "  -> #$number is from a fork; skipped."
      continue
    fi

    if ! jq -e --arg expected "$expected_head_sha" --arg author "$pr_author" '
      .data.repository.pullRequest as $pr
      | ($pr.headRefOid == $expected)
        and ($pr.latestReviews.pageInfo.hasNextPage == false)
        and any($pr.latestReviews.nodes[];
          .state == "APPROVED"
          and .commit.oid == $expected
          and .author.__typename == "User"
          and .author.login != $author
        )
        and all($pr.latestReviews.nodes[];
          .state != "CHANGES_REQUESTED" or .author.login == $author
        )
        and ($pr.reviewThreads.pageInfo.hasNextPage == false)
        and all($pr.reviewThreads.nodes[]; .isResolved == true)
    ' <<<"$pr_gate_json" >/dev/null; then
      echo "  -> #$number has no current-head human approval, unresolved threads, or incomplete review data; skipped."
      continue
    fi
    if [[ "$(jq -r '.decision.allowed // false' <<<"$decision_json")" != "true" ]]; then
      reason="$(jq -r '.decision.reason // "blocked by policy"' <<<"$decision_json")"
      echo "  -> #$number blocked by canonical Go policy: $reason"
      continue
    fi

    missing_check=""
    while IFS= read -r required_check; do
      [[ -n "$required_check" ]] || continue
      if ! jq -e --arg required "$required_check" '
        any(.[]; .name == $required
          and (((.state // "") == "SUCCESS") or ((.bucket // "") == "pass")))
      ' <<<"$checks_json" >/dev/null; then
        missing_check="$required_check"
        break
      fi
    done <<<"$REQUIRED_CHECKS"

    if [[ -n "$missing_check" ]]; then
      emit skip "PR #$number is missing successful required check '$missing_check'; skipped."
      continue
    fi

    # Re-read the PR after review/check evaluation. Refuse a stale or changed snapshot.
    if ! final_pr="$(gh api "repos/$repo/pulls/$number" 2>/dev/null)"; then
      emit skip "PR #$number final PR snapshot is unavailable; skipped."
      continue
    fi

    final_head="$(jq -r '.head.sha // ""' <<<"$final_pr")"
    final_state="$(jq -r '.state // ""' <<<"$final_pr")"
    final_base="$(jq -r '.base.ref // ""' <<<"$final_pr")"
    final_repo="$(jq -r '.head.repo.full_name // ""' <<<"$final_pr")"
    final_draft="$(jq -r '.draft // true' <<<"$final_pr")"
    final_mergeable="$(jq -r '.mergeable // "unknown"' <<<"$final_pr")"
    final_mergeable_state="$(jq -r '.mergeable_state // "unknown"' <<<"$final_pr")"

    if [[ "$final_state" != "open" || "$final_head" != "$expected_head_sha" ||
          "$final_base" != "$base" || "$final_repo" != "$repo" ||
          "$final_draft" != "false" || "$final_mergeable" != "true" ||
          "$final_mergeable_state" == "dirty" || "$final_mergeable_state" == "behind" ||
          "$final_mergeable_state" == "blocked" || "$final_mergeable_state" == "unknown" ]]; then
      emit skip "PR #$number identity/head/mergeability changed during evaluation; skipped (state=$final_state head=$final_head expected=$expected_head_sha base=$final_base expected_base=$base repo=$final_repo expected_repo=$repo draft=$final_draft mergeable=$final_mergeable mergeable_state=$final_mergeable_state)."
      continue
    fi

    # Recheck the full green status set after re-reading the exact PR head.
    if ! final_checks="$(gh pr checks "$number" -R "$repo" --json name,state,bucket 2>/dev/null)" ||
       ! jq -e 'length > 0 and all(.[]; ((.state // "") == "SUCCESS") or ((.bucket // "") == "pass"))' <<<"$final_checks" >/dev/null; then
      emit skip "PR #$number final check snapshot is not completely green; skipped."
      continue
    fi

    missing_check=""
    while IFS= read -r required_check; do
      [[ -n "$required_check" ]] || continue
      if ! jq -e --arg required "$required_check" '
        any(.[]; .name == $required
          and (((.state // "") == "SUCCESS") or ((.bucket // "") == "pass")))
      ' <<<"$final_checks" >/dev/null; then
        missing_check="$required_check"
        break
      fi
    done <<<"$REQUIRED_CHECKS"

    if [[ -n "$missing_check" ]]; then
      emit skip "PR #$number final check snapshot lacks '$missing_check'; skipped."
      continue
    fi

    # Queue auto-merge only. GitHub re-evaluates all repository rules before merging.
    if [[ "$DRY_RUN" == "1" ]]; then
      emit action "[DRY_RUN] eligible: gh pr merge $number -R $repo --auto --$METHOD"
    else
      gh pr merge "$number" -R "$repo" --auto "--$METHOD"
      emit success "PR #$number auto-merge requested; GitHub retains final policy enforcement."
    fi
  done < <(jq -c '.[]' <<<"$prs_json")
done <<<"$REPOS"
