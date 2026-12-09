#!/usr/bin/env bash
set -euo pipefail

source_file="${1:-src/malbolge/sentinel_probe.mb}"
[[ -s "$source_file" ]] || { echo "Missing Malbolge source: $source_file" >&2; exit 1; }

if LC_ALL=C grep -n '[^!-~]' "$source_file"; then
  echo "Malbolge source must contain only printable non-space ASCII characters." >&2
  exit 1
fi

echo "SAM_MALBOLGE_STATIC_SENTINEL:PASS"
