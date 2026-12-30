#!/usr/bin/env bash
# Reproduces the November 2008 build-reconstruction finding (docs/BUILD_RECONSTRUCTION.md):
# the preview snapshot cannot compile standalone -- it #includes a headers.h it does not
# ship, and references script/key/bignum units that are absent. NOT money.
#
# Requires a C++ compiler and source from an R0-verified archive.
set -u
HERE="$(CDPATH= cd -- "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ "$#" -gt 1 ]; then
  printf 'Usage: %s [source-directory]\n' "${0##*/}" >&2
  exit 2
fi
SRC="${1-$HERE/../extracted}"
GXX="${GXX:-g++}"

echo "== nov08 build-reconstruction =="
if ! SRC="$(CDPATH= cd -- "$SRC" 2>/dev/null && pwd)"; then
  printf '!! source directory not found or inaccessible: %s\n' "${1-$HERE/../extracted}" >&2
  exit 2
fi
if ! command -v "$GXX" >/dev/null 2>&1; then
  printf '!! C++ compiler %s was not found\n' "$GXX" >&2
  exit 2
fi

echo "snapshot files:"; ls -1 "$SRC" | grep -E '\.(cpp|h)$' | sed 's/^/   /'
echo "headers referenced by the .cpp:"; grep -hoE '#include "[a-z0-9_]+\.h"' "$SRC"/*.cpp | sort -u | sed 's/^/   /'
echo "headers actually present:"; ls -1 "$SRC" | grep -E '\.h$' | sed 's/^/   /'

echo; echo "-- attempt: compile main.cpp standalone (expect: fatal error, missing headers.h) --"
diagnostics="$(mktemp)" || exit 1
trap 'rm -f -- "$diagnostics"' EXIT
if LC_ALL=C "$GXX" -std=gnu++11 -w -I"$SRC" -fsyntax-only "$SRC/main.cpp" 2>"$diagnostics"; then
  echo "!! UNEXPECTED: main.cpp compiled -- the finding would need revisiting"; exit 1
fi
first="$(grep -m1 -E 'fatal error|error:' "$diagnostics")"
case "$first" in
  *"fatal error: headers.h: No such file or directory"*|*"fatal error: 'headers.h' file not found"*)
    echo "   compiler stopped at: $first"
    echo
    echo "RESULT: confirmed -- standalone build impossible (no headers.h; script/key/bignum units absent)."
    ;;
  *)
    cat "$diagnostics" >&2
    echo "!! compiler stopped for a different reason than the expected missing header." >&2
    exit 1
    ;;
esac
