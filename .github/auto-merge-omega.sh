#!/usr/bin/env bash
set -euo pipefail

REPOSITORY="$GITHUB_REPOSITORY"
POLICY_FILE=".github/auto-merge-omega-policy.v1.json"
BASE_BRANCH="main"
PR_NUMBER_FILTER="${PR_NUMBER_FILTER:-}"

jq -e '
  .schema_version == 1 and
  .base_branch == "main" and
  .merge_method == "squash" and
  .require_human_approval == true and
  .require_copilot_approval == false and
  .require_branch_protection == true and
  .allow_branch_protection_bypass == false and
  .require_current_head_approval == true and
  .require_resolved_review_threads == true and
  .require_explicit_opt_in == true and
  .automerge_label == "automerge" and
  (.blocking_labels | type == "array" and length > 0) and
  (.required_workflows | type == "array" and length > 0)
' "$POLICY_FILE" >/dev/null

THREADS_QUERY='query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $cursor) {
        nodes { isResolved }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}'

block_pr() {
  local reason="$1"
  echo "::notice::PR #$PR_NUMBER is not eligible for auto-merge: $reason"
  if [[ "$AUTO_MERGE_ENABLED" == "true" ]]; then
    echo "Disabling an existing auto-merge request for PR #$PR_NUMBER."
    gh pr merge "$PR_URL" --disable-auto || echo "::warning::Could not disable the prior auto-merge request."
  fi
}

review_state() {
  local reviews_json="$1" author="$2" expected_sha="$3"
  local require_human require_copilot
  require_human="$(jq -r '.require_human_approval // false' "$POLICY_FILE")"
  require_copilot="$(jq -r '.require_copilot_approval // false' "$POLICY_FILE")"
  jq -r --arg author "$author" --arg sha "$expected_sha" --arg require_human "$require_human" --arg require_copilot "$require_copilot" '
    [ .[]
      | select(.submitted_at != null)
      | {login:(.user.login // ""), type:(.user.type // ""), state:(.state // ""), commit_id:(.commit_id // ""), submitted_at:.submitted_at}
    ]
    | sort_by(.submitted_at)
    | group_by(.login)
    | map(.[-1]) as $latest
    | if any($latest[]; .login != $author and .state == "CHANGES_REQUESTED") then "changes-requested"
      elif $require_human == "true" and any($latest[]; .login != $author and .type != "Bot" and ((.login | endswith("[bot]")) | not) and .state == "APPROVED" and .commit_id == $sha) then "approved"
      elif $require_copilot == "true" and any($latest[]; .login == "copilot-pull-request-reviewer[bot]" and .state == "APPROVED" and .commit_id == $sha) then "approved"
      elif $require_human == "false" and $require_copilot == "false" then "policy-approved"
      elif $require_human == "true" then "missing-current-head-human-approval"
      else "missing-current-head-copilot-approval" end
  ' <<< "$reviews_json"
}
get_unresolved_review_threads() {
  local cursor="" unresolved=0 page has_next page_unresolved
  while true; do
    if [[ -n "$cursor" ]]; then
      page="$(gh api graphql -f query="$THREADS_QUERY" -F owner="$REPO_OWNER" -F name="$REPO_NAME" -F number="$PR_NUMBER" -F cursor="$cursor")" || return 1
    else
      page="$(gh api graphql -f query="$THREADS_QUERY" -F owner="$REPO_OWNER" -F name="$REPO_NAME" -F number="$PR_NUMBER")" || return 1
    fi
    jq -e '.data.repository.pullRequest.reviewThreads' >/dev/null <<< "$page" || return 1
    page_unresolved="$(jq '[.data.repository.pullRequest.reviewThreads.nodes[] | select(.isResolved == false)] | length' <<< "$page")" || return 1
    unresolved=$((unresolved + page_unresolved))
    has_next="$(jq -r '.data.repository.pullRequest.reviewThreads.pageInfo.hasNextPage' <<< "$page")" || return 1
    if [[ "$has_next" != "true" ]]; then break; fi
    cursor="$(jq -r '.data.repository.pullRequest.reviewThreads.pageInfo.endCursor' <<< "$page")" || return 1
    if [[ -z "$cursor" || "$cursor" == "null" ]]; then return 1; fi
  done
  printf '%s' "$unresolved"
}

prs="$(gh api --paginate --jq '.[] | @base64' "repos/$REPOSITORY/pulls?state=open&base=$BASE_BRANCH&per_page=100")"
eligible_count=0
blocked_count=0

while IFS= read -r encoded_pr; do
  [[ -z "$encoded_pr" ]] && continue
  pr="$(printf '%s' "$encoded_pr" | base64 --decode)"
  PR_NUMBER="$(jq -r '.number' <<< "$pr")"
  PR_URL="$(jq -r '.html_url' <<< "$pr")"
  PR_AUTHOR="$(jq -r '.user.login // ""' <<< "$pr")"
  HEAD_SHA="$(jq -r '.head.sha // ""' <<< "$pr")"
  HEAD_REPO="$(jq -r '.head.repo.full_name // ""' <<< "$pr")"
  BASE_REF="$(jq -r '.base.ref // ""' <<< "$pr")"
  IS_DRAFT="$(jq -r '.draft // true' <<< "$pr")"
  AUTO_MERGE_ENABLED="$(jq -r 'if .auto_merge == null then "false" else "true" end' <<< "$pr")"

  if [[ -n "$PR_NUMBER_FILTER" && "$PR_NUMBER" != "$PR_NUMBER_FILTER" ]]; then continue; fi
  if [[ "$BASE_REF" != "$BASE_BRANCH" ]]; then continue; fi
  blocked_labels="$(jq -r --argjson blocked "$(jq -c '.blocking_labels // []' "$POLICY_FILE")" '[.labels[]?.name as $label | select(($blocked | index($label)) != null) | $label] | join(", ")' <<< "$pr")"
  if [[ -n "$blocked_labels" ]]; then
    block_pr "PR has blocking label(s): $blocked_labels"
    blocked_count=$((blocked_count + 1))
    continue
  fi

  if [[ "$IS_DRAFT" != "false" ]]; then
    block_pr "draft PRs are never eligible for auto-merge"
    blocked_count=$((blocked_count + 1))
    continue
  fi
  if [[ "$HEAD_REPO" != "$REPOSITORY" || -z "$HEAD_SHA" ]]; then
    block_pr "fork-origin PRs are excluded from privileged automation"
    blocked_count=$((blocked_count + 1))
    continue
  fi

  echo "::group::Evaluate PR #$PR_NUMBER at $HEAD_SHA"
  current_pr="$(gh api "repos/$REPOSITORY/pulls/$PR_NUMBER")"
  current_head="$(jq -r '.head.sha // ""' <<< "$current_pr")"
  current_state="$(jq -r '.state // ""' <<< "$current_pr")"
  current_merged="$(jq -r '.merged // false' <<< "$current_pr")"
  current_base="$(jq -r '.base.ref // ""' <<< "$current_pr")"
  current_repo="$(jq -r '.head.repo.full_name // ""' <<< "$current_pr")"
  current_draft="$(jq -r '.draft // true' <<< "$current_pr")"
  mergeable="$(jq -r '.mergeable // "unknown"' <<< "$current_pr")"
  mergeable_state="$(jq -r '.mergeable_state // "unknown"' <<< "$current_pr")"
  AUTO_MERGE_ENABLED="$(jq -r 'if .auto_merge == null then "false" else "true" end' <<< "$current_pr")"

  if [[ "$current_state" != "open" || "$current_merged" == "true" ]]; then
    echo "PR is no longer open."
    echo "::endgroup::"
    continue
  fi
  if [[ "$current_head" != "$HEAD_SHA" || "$current_base" != "$BASE_BRANCH" || "$current_repo" != "$REPOSITORY" || "$current_draft" != "false" ]]; then
    block_pr "PR identity, base, draft state or head SHA changed during evaluation"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  branch_protected="$(gh api "repos/$REPOSITORY/branches/$BASE_BRANCH" --jq '.protected // false')" || {
    block_pr "branch protection state could not be read; refusing automatic merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }
  if [[ "$branch_protected" != "true" ]]; then
    block_pr "base branch is not protected; automatic merge is disabled"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }

  labels_json="$(jq -c '[.labels[]?.name]' <<< "$current_pr")"
  required_label="$(jq -r '.automerge_label // ""' "$POLICY_FILE")"
  if [[ -z "$required_label" ]] || ! jq -e --arg label "$required_label" 'index($label) != null' <<< "$labels_json" >/dev/null; then
    block_pr "explicit opt-in label '$required_label' is missing"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  if jq -e --argjson labels "$labels_json" 'any(.blocking_labels[]?; . as $label | ($labels | index($label)) != null)' "$POLICY_FILE" >/dev/null; then
    block_pr "a blocking policy label is present"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  if [[ "$mergeable" != "true" || "$mergeable_state" == "dirty" || "$mergeable_state" == "behind" || "$mergeable_state" == "unknown" || "$mergeable_state" == "blocked" ]]; then
    block_pr "GitHub has not confirmed a clean conflict-free merge state (mergeable=$mergeable, state=$mergeable_state)"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  branch_protected="$(gh api "repos/$REPOSITORY/branches/$BASE_BRANCH" --jq '.protected // false')" || {
    block_pr "base branch protection state could not be read; refusing auto-merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }
  if [[ "$branch_protected" != "true" ]]; then
    block_pr "base branch is not protected; automatic merge is disabled"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  runs="$(gh api --paginate --jq '.workflow_runs[]' "repos/$REPOSITORY/actions/runs?head_sha=$HEAD_SHA&per_page=100" | jq -s --arg sha "$HEAD_SHA" '
    [ .[] | select(.head_sha == $sha) | select(.event != "schedule") | select(.name != "Verified Mainline Auto-Merge" and .name != ".github/workflows/verified-auto-merge.yml" and .name != "Merge Conveyor") ]
    | sort_by([.name, .event, .updated_at])
    | group_by([.name, .event])
    | map(.[-1])
  ')"
  if [[ "$(jq 'length' <<< "$runs")" -eq 0 ]]; then
    block_pr "no workflow validation runs were found for the exact current head"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  bad_runs="$(jq -r '[.[] | select(.status != "completed" or (.conclusion != "success" and .conclusion != "neutral" and .conclusion != "skipped")) | (.name + " [" + .event + "]: " + .status + "/" + (.conclusion // "-"))] | join("; ")' <<< "$runs")"
  if [[ -n "$bad_runs" ]]; then
    block_pr "an Actions workflow is pending or unsuccessful: $bad_runs"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  missing_workflows=""
  while IFS= read -r required_workflow; do
    [[ -z "$required_workflow" ]] && continue
    success_count="$(jq -r --arg name "$required_workflow" '[.[] | select(.name == $name and (.event == "pull_request" or .event == "push" or .event == "workflow_dispatch") and .status == "completed" and .conclusion == "success")] | length' <<< "$runs")"
    if [[ "$success_count" -eq 0 ]]; then
      if [[ -n "$missing_workflows" ]]; then missing_workflows="$missing_workflows, "; fi
      missing_workflows="$missing_workflows$required_workflow"
    fi
  done < <(jq -r '.required_workflows[]' "$POLICY_FILE")
  if [[ -n "$missing_workflows" ]]; then
    block_pr "required PR workflows are missing or not successful: $missing_workflows"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  checks="$(gh api --paginate --jq '.check_runs[]' "repos/$REPOSITORY/commits/$HEAD_SHA/check-runs?per_page=100" | jq -s '
    [ .[] | select(((.name // "") | ascii_downcase | contains("auto-merge")) | not) ]
    | sort_by([.name, (.app.id // 0), (.completed_at // .started_at // "")])
    | group_by([.name, (.app.id // 0)])
    | map(.[-1])
  ')"
  if [[ "$(jq 'length' <<< "$checks")" -eq 0 ]]; then
    block_pr "no commit check-runs were found for the exact current head"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  bad_checks="$(jq -r '[.[] | select(.status != "completed" or (.conclusion != "success" and .conclusion != "neutral" and .conclusion != "skipped")) | (.name + ": " + .status + "/" + (.conclusion // "-"))] | join("; ")' <<< "$checks")"
  if [[ -n "$bad_checks" ]]; then
    block_pr "commit checks are pending or unsuccessful: $bad_checks"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  statuses="$(gh api --paginate "repos/$REPOSITORY/commits/$HEAD_SHA/statuses?per_page=100" --jq '.[]' | jq -s 'sort_by([.context, .updated_at]) | group_by(.context) | map(.[-1])')"
  bad_statuses="$(jq -r '[.[] | select(.state != "success") | (.context + ": " + .state)] | join("; ")' <<< "$statuses")"
  if [[ -n "$bad_statuses" ]]; then
    block_pr "commit statuses are pending or unsuccessful: $bad_statuses"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  reviews="$(gh api --paginate "repos/$REPOSITORY/pulls/$PR_NUMBER/reviews?per_page=100" --jq '.[]' | jq -s '.')"
  current_review_state="$(review_state "$reviews" "$PR_AUTHOR" "$HEAD_SHA")"
  if [[ "$current_review_state" != "approved" && "$current_review_state" != "policy-approved" ]]; then
    block_pr "automated review policy is not satisfied on the exact current head; state=$current_review_state"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  REPO_OWNER="$(printf '%s' "$REPOSITORY" | cut -d/ -f1)"
  REPO_NAME="$(printf '%s' "$REPOSITORY" | cut -d/ -f2)"
  if ! unresolved="$(get_unresolved_review_threads)"; then
    block_pr "review-thread state could not be read; refusing to merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  if [[ "$unresolved" -gt 0 ]]; then
    block_pr "$unresolved unresolved review thread(s) remain"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_pr="$(gh api "repos/$REPOSITORY/pulls/$PR_NUMBER")"
  final_head="$(jq -r '.head.sha // ""' <<< "$final_pr")"
  final_mergeable="$(jq -r '.mergeable // "unknown"' <<< "$final_pr")"
  final_mergeable_state="$(jq -r '.mergeable_state // "unknown"' <<< "$final_pr")"
  final_merged="$(jq -r '.merged // false' <<< "$final_pr")"
  final_state="$(jq -r '.state // ""' <<< "$final_pr")"
  final_base="$(jq -r '.base.ref // ""' <<< "$final_pr")"
  final_repo="$(jq -r '.head.repo.full_name // ""' <<< "$final_pr")"
  final_draft="$(jq -r '.draft // true' <<< "$final_pr")"
  if [[ "$final_merged" == "true" ]]; then
    echo "PR was merged while verification was running."
    echo "::endgroup::"
    continue
  fi
  if [[ "$final_state" != "open" || "$final_base" != "$BASE_BRANCH" || "$final_repo" != "$REPOSITORY" || "$final_draft" != "false" || "$final_head" != "$HEAD_SHA" || "$final_mergeable" != "true" || "$final_mergeable_state" == "dirty" || "$final_mergeable_state" == "behind" || "$final_mergeable_state" == "unknown" || "$final_mergeable_state" == "blocked" ]]; then
    block_pr "the final head-SHA or mergeability recheck failed"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_branch_protected="$(gh api "repos/$REPOSITORY/branches/$BASE_BRANCH" --jq '.protected // false')" || {
    block_pr "final branch protection state could not be read; refusing automatic merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }
  if [[ "$final_branch_protected" != "true" ]]; then
    block_pr "base branch protection is not active at the final merge gate"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }

  final_labels_json="$(jq -c '[.labels[]?.name]' <<< "$final_pr")"
  if ! jq -e --arg label "$required_label" 'index($label) != null' <<< "$final_labels_json" >/dev/null ||
     jq -e --argjson labels "$final_labels_json" 'any(.blocking_labels[]?; . as $label | ($labels | index($label)) != null)' "$POLICY_FILE" >/dev/null; then
    block_pr "final explicit opt-in or blocking-label recheck failed"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  final_reviews="$(gh api --paginate "repos/$REPOSITORY/pulls/$PR_NUMBER/reviews?per_page=100" --jq '.[]' | jq -s '.')"
  final_review_state="$(review_state "$final_reviews" "$PR_AUTHOR" "$HEAD_SHA")"
  if [[ "$final_review_state" != "approved" && "$final_review_state" != "policy-approved" ]]; then
    block_pr "the final automated review-policy recheck failed: $final_review_state"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  if ! final_unresolved="$(get_unresolved_review_threads)"; then
    block_pr "final review-thread state could not be read; refusing to merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi
  if [[ "$final_unresolved" -gt 0 ]]; then
    block_pr "$final_unresolved unresolved review thread(s) remain at final recheck"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  # Recheck every machine assurance result immediately before requesting merge.
  final_runs="$(gh api --paginate --jq '.workflow_runs[]' "repos/$REPOSITORY/actions/runs?head_sha=$HEAD_SHA&per_page=100" | jq -s --arg sha "$HEAD_SHA" '
    [ .[] | select(.head_sha == $sha) | select(.event != "schedule") | select(.name != "Verified Mainline Auto-Merge" and .name != ".github/workflows/verified-auto-merge.yml" and .name != "Merge Conveyor") ]
    | sort_by([.name, .event, .updated_at])
    | group_by([.name, .event])
    | map(.[-1])
  ')"
  final_bad_runs="$(jq -r '[.[] | select(.status != "completed" or (.conclusion != "success" and .conclusion != "neutral" and .conclusion != "skipped")) | (.name + " [" + .event + "]: " + .status + "/" + (.conclusion // "-"))] | join("; ")' <<< "$final_runs")"
  if [[ -n "$final_bad_runs" ]]; then
    block_pr "final Actions recheck found pending or unsuccessful workflows: $final_bad_runs"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_missing_workflows=""
  while IFS= read -r required_workflow; do
    [[ -z "$required_workflow" ]] && continue
    success_count="$(jq -r --arg name "$required_workflow" '[.[] | select(.name == $name and (.event == "pull_request" or .event == "push" or .event == "workflow_dispatch") and .status == "completed" and .conclusion == "success")] | length' <<< "$final_runs")"
    if [[ "$success_count" -eq 0 ]]; then
      if [[ -n "$final_missing_workflows" ]]; then final_missing_workflows="$final_missing_workflows, "; fi
      final_missing_workflows="$final_missing_workflows$required_workflow"
    fi
  done < <(jq -r '.required_workflows[]' "$POLICY_FILE")
  if [[ -n "$final_missing_workflows" ]]; then
    block_pr "final required-workflow recheck is incomplete: $final_missing_workflows"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_checks="$(gh api --paginate --jq '.check_runs[]' "repos/$REPOSITORY/commits/$HEAD_SHA/check-runs?per_page=100" | jq -s '
    [ .[] | select(((.name // "") | ascii_downcase | contains("auto-merge")) | not) ]
    | sort_by([.name, (.app.id // 0), (.completed_at // .started_at // "")])
    | group_by([.name, (.app.id // 0)])
    | map(.[-1])
  ')"
  final_bad_checks="$(jq -r '[.[] | select(.status != "completed" or (.conclusion != "success" and .conclusion != "neutral" and .conclusion != "skipped")) | (.name + ": " + .status + "/" + (.conclusion // "-"))] | join("; ")' <<< "$final_checks")"
  if [[ -n "$final_bad_checks" ]]; then
    block_pr "final commit-check recheck found pending or unsuccessful checks: $final_bad_checks"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_statuses="$(gh api --paginate "repos/$REPOSITORY/commits/$HEAD_SHA/statuses?per_page=100" --jq '.[]' | jq -s 'sort_by([.context, .updated_at]) | group_by(.context) | map(.[-1])')"
  final_bad_statuses="$(jq -r '[.[] | select(.state != "success") | (.context + ": " + .state)] | join("; ")' <<< "$final_statuses")"
  if [[ -n "$final_bad_statuses" ]]; then
    block_pr "final commit-status recheck found pending or unsuccessful statuses: $final_bad_statuses"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  final_branch_protected="$(gh api "repos/$REPOSITORY/branches/$BASE_BRANCH" --jq '.protected // false')" || {
    block_pr "final branch protection state could not be read; refusing automatic merge"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  }
  if [[ "$final_branch_protected" != "true" ]]; then
    block_pr "base branch is no longer protected; automatic merge is disabled"
    blocked_count=$((blocked_count + 1))
    echo "::endgroup::"
    continue
  fi

  echo "All current-head gates passed; requesting an exact-head squash merge."
  if merge_output="$(gh pr merge "$PR_URL" --squash --match-head-commit "$HEAD_SHA" 2>&1)"; then
    printf '%s\n' "$merge_output"
  else
    merge_status=$?
    final_after_merge="$(gh api "repos/$REPOSITORY/pulls/$PR_NUMBER")"
    if [[ "$(jq -r '.merged // false' <<< "$final_after_merge")" != "true" ]]; then
      printf 'ERROR: exact-head squash merge failed for PR #%s (exit %s): %s\n' "$PR_NUMBER" "$merge_status" "$merge_output" >&2
      return "$merge_status"
    fi
  fi
  verified_merge="$(gh api "repos/$REPOSITORY/pulls/$PR_NUMBER")"
  if [[ "$(jq -r '.merged // false' <<< "$verified_merge")" != "true" ]]; then
    echo "::error::GitHub did not confirm PR #$PR_NUMBER as merged."
    return 1
  fi
  merge_sha="$(jq -r '.merge_commit_sha // ""' <<< "$verified_merge")"
  echo "VERIFIED MERGE: PR #$PR_NUMBER at $HEAD_SHA -> $merge_sha"
  eligible_count=$((eligible_count + 1))
  echo "::endgroup::"
done <<< "$prs"

echo "Verified auto-merge scan complete: $eligible_count eligible PR(s), $blocked_count blocked PR(s)."
