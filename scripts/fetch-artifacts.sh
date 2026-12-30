#!/usr/bin/env bash
set -euo pipefail

ROOT="$(CDPATH= cd -- "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

command -v curl >/dev/null 2>&1 || {
  echo "error: curl is required" >&2
  exit 1
}

fetch() (
  local url="$1"
  local output="$2"
  local parent
  parent="$(dirname "$output")"
  mkdir -p "$parent"
  if [[ -f "$output" ]]; then
    echo "exists: $output"
    return
  fi
  local staging
  staging="$(mktemp -d "${output}.part.XXXXXX")"
  local staged="$staging/${output##*/}"
  trap 'rm -f -- "$staged"; rmdir -- "$staging"' EXIT
  echo "fetch:  $url"
  curl --fail --location --proto '=https' --tlsv1.2 \
    --output "$staged" "$url"
  # Move by basename so a directory at the archive path fails the rename.
  mv -- "$staged" "$parent/"
)

# OBL-NOV08 - November 15, 2008 pre-release source witness
fetch "https://cdn.nakamotoinstitute.org/code/bitcoin-nov08.rar" \
      "artifacts/nov08/bitcoin-nov08.rar"
fetch "https://cdn.nakamotoinstitute.org/code/bitcoin-nov08.tgz" \
      "artifacts/nov08/bitcoin-nov08.tgz"

echo
echo "Artifacts acquired. Verify with python3 scripts/verify-artifacts.py"
