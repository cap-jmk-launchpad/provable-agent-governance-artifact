#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if rg -n 'sorry|admit' "$ROOT/ProvableGov" --glob '*.lean' >/dev/null 2>&1; then
  echo "Found sorry/admit in Lean sources" >&2
  rg -n 'sorry|admit' "$ROOT/ProvableGov" --glob '*.lean'
  exit 1
fi
echo "No sorry/admit in ProvableGov/*.lean"