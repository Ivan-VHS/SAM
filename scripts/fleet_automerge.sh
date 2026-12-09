#!/usr/bin/env bash
set -euo pipefail

CONFIG_FILE="${1:-.github/federation-repos.json}"
DRY_RUN="${DRY_RUN:-0}"

if ! command -v gh >/dev/null 2>&1; then
  echo "[ERROR] GitHub CLI ('gh') is required to connect and auto-merge across repositories." >&2
  exit 1
fi

if ! command -v jq >/dev/null 2>&1; then
  echo "[ERROR] 'jq' is required to parse ${CONFIG_FILE}." >&2
  exit 1
fi

REPOS=$(jq -r '.repositories[] | select(.enabled == true) | .repo' "$CONFIG_FILE")
METHOD=$(jq -r '.merge_method // "squash"' "$CONFIG_FILE")
LABEL=$(jq -r '.automerge_label // "automerge"' "$CONFIG_FILE")

for repo in $REPOS; do
  echo "[FLEET-AUTOMERGE] Scanning open PRs in ${repo}..."
  prs_json=$(gh pr list -R "$repo" --state open --json number,title,isDraft,author,reviewDecision,statusCheckRollup)
  count=$(echo "$prs_json" | jq 'length')
  if [[ "$count" -eq 0 ]]; then
    echo "  -> No open PRs in ${repo}."
    continue
  fi

  echo "$prs_json" | jq -c '.[]' | while read -r pr; do
    num=$(echo "$pr" | jq -r '.number')
    title=$(echo "$pr" | jq -r '.title')
    draft=$(echo "$pr" | jq -r '.isDraft')
    author=$(echo "$pr" | jq -r '.author.login')

    if [[ "$draft" == "true" ]]; then
      echo "  -> PR #${num} (${title}) is draft; skipping."
      continue
    fi

    is_bot=0
    if [[ "$author" == "app/renovate" || "$author" == "app/dependabot" || "$author" == *"bot"* ]]; then
      is_bot=1
    fi

    is_conv=0
    if [[ "$title" =~ ^(feat|fix|chore|docs|test|ci|perf|refactor|revert)(\(.+\))?!?: ]]; then
      is_conv=1
    fi

    if [[ "$is_bot" -eq 1 || "$is_conv" -eq 1 ]]; then
      echo "  -> PR #${num} (${title}) by ${author} eligible for auto-merge (${METHOD})."
      if [[ "$DRY_RUN" == "1" ]]; then
        echo "     [DRY_RUN] gh pr edit ${num} -R ${repo} --add-label ${LABEL} && gh pr merge ${num} -R ${repo} --auto --${METHOD}"
      else
        gh pr edit "$num" -R "$repo" --add-label "$LABEL" || true
        gh pr merge "$num" -R "$repo" --auto "--${METHOD}" || true
      fi
    else
      echo "  -> PR #${num} (${title}) requires manual review; skipped."
    fi
  done
done
