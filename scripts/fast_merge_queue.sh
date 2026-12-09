#!/usr/bin/env bash
set -euo pipefail

BASE_REF="${1:-HEAD~1}"
HEAD_REF="${2:-HEAD}"

if git rev-parse --verify "${BASE_REF}" >/dev/null 2>&1 && git rev-parse --verify "${HEAD_REF}" >/dev/null 2>&1; then
  CHANGED=$(git diff --name-only "${BASE_REF}" "${HEAD_REF}" || true)
else
  CHANGED=$(git status --porcelain | awk '{print $NF}' || true)
fi

printf '%s\n' "${CHANGED}" | sed '/^$/d' | sort -u
