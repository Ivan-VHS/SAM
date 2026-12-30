#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="${1:-.github/federation-repos.json}"
DRY_RUN="${DRY_RUN:-0}"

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

for command_name in gh jq; do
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

METHOD="$(jq -r '.merge_method // "squash"' "$CONFIG_FILE")"
REPOS="$(jq -r '.repositories[] | select(.enabled == true) | .repo' "$CONFIG_FILE")"

[[ -n "$REPOS" ]] || {
  emit info "No enabled repositories configured."
  exit 0
}

while IFS= read -r repo; do
  [[ -n "$repo" ]] || continue
  emit section "Scanning $repo"

  allowed_bases="$(jq -c --arg repo "$repo" '.repositories[] | select(.repo == $repo) | (.base_branches // ["main"])' "$CONFIG_FILE")"
  prs_json="$(gh pr list -R "$repo" --state open --limit 100 --json number,title,isDraft,reviewDecision,labels,baseRefName)"

  while IFS= read -r pr; do
    number="$(jq -r '.number' <<<"$pr")"
    title="$(jq -r '.title' <<<"$pr")"
    draft="$(jq -r '.isDraft' <<<"$pr")"
    review="$(jq -r '.reviewDecision // "REVIEW_REQUIRED"' <<<"$pr")"
    base="$(jq -r '.baseRefName' <<<"$pr")"

    if [[ "$draft" == "true" ]]; then
      echo "  -> #$number is a draft; skipped."
      continue
    fi

    if ! jq -e --arg base "$base" 'index($base) != null' <<<"$allowed_bases" >/dev/null; then
      echo "  -> #$number targets unconfigured base '$base'; skipped."
      continue
    fi

    if [[ "$review" != "APPROVED" ]]; then
      echo "  -> #$number has no approved human review; skipped."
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
      echo "  -> #$number review-thread state is unavailable; skipped."
      continue
    fi

    if ! jq -e '
      .data.repository.pullRequest.reviewThreads as $threads
      | ($threads.pageInfo.hasNextPage == false)
        and all($threads.nodes[]; .isResolved == true)
    ' <<<"$threads_json" >/dev/null; then
      echo "  -> #$number has unresolved or incomplete review threads; skipped."
      continue
    fi

    # gh pr checks returns non-zero for failed or pending checks. Both are fail-closed.
    if ! checks_json="$(gh pr checks "$number" -R "$repo" --json state,bucket 2>/dev/null)"; then
      echo "  -> #$number checks are failed, pending, or unavailable; skipped."
      continue
    fi

    if ! jq -e 'length > 0 and all(.[]; ((.state // "") == "SUCCESS") or ((.bucket // "") == "pass"))' <<<"$checks_json" >/dev/null; then
      echo "  -> #$number has no complete all-green check set; skipped."
      continue
    fi

    # Queue the PR for GitHub auto-merge. Never use an immediate merge or bypass flag.
    if [[ "$DRY_RUN" == "1" ]]; then
      emit action "[DRY_RUN] eligible: gh pr merge $number -R $repo --auto --$METHOD"
    else
      gh pr merge "$number" -R "$repo" --auto "--$METHOD"
      emit success "PR #$number auto-merge requested; GitHub retains final policy enforcement."
    fi
  done < <(jq -c '.[]' <<<"$prs_json")
done <<<"$REPOS"
