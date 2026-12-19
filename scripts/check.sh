#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PYTHON=""
for candidate in python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    PYTHON="$candidate"
    break
  fi
done

if [ -z "$PYTHON" ]; then
  echo "check.sh: python3/python not found" >&2
  exit 1
fi

failed=()

echo "==> check_docs.py --strict"
if ! "$PYTHON" scripts/audit/check_docs.py --strict "$@"; then
  failed+=("check_docs.py --strict")
fi

if [ "${#failed[@]}" -gt 0 ]; then
  echo "" >&2
  echo "Failed checks:" >&2
  for item in "${failed[@]}"; do
    echo "  - $item" >&2
  done
  exit 1
fi

echo "All repository checks passed."
