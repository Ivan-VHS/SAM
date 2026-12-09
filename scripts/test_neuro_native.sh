#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${SAM_NEURO_BUILD_DIR:-${TMPDIR:-/tmp}/sam-neuro-build}"

command -v cc >/dev/null 2>&1 || {
  echo "A C11 compiler (cc) is required." >&2
  exit 1
}
command -v cmake >/dev/null 2>&1 || {
  echo "CMake is required." >&2
  exit 1
}
command -v ctest >/dev/null 2>&1 || {
  echo "CTest is required." >&2
  exit 1
}

cmake -S "$ROOT/neuro" -B "$BUILD_DIR" -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD_DIR" --parallel
ctest --test-dir "$BUILD_DIR" --output-on-failure
