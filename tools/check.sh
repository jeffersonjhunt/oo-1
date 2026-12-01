#!/bin/sh
# oo-1's checks, run locally (there is no CI): each step says what it did, and the script fails if any failed.
#
#   tools/check.sh
#
#   1. the ROM, built afresh out of the tree, matches release/1.0/SHA256SUMS (make -C backplane/bios check);
#   2. the Technical Reference against backplane.inc and the BIOS sources it lists, then the check's own
#      tests (make -C docs check);
#   3. no clock figure written as a number in the ROM's sources (tools/clock_literals.py).
#
# Needs cc65 (ca65, ld65) and Python 3.
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
build=$(mktemp -d "${TMPDIR:-/tmp}/oo1-check.XXXXXX")
trap 'rm -rf "$build"' EXIT
failed=""

step() {
    name=$1
    shift
    echo "== $name"
    if "$@"; then
        echo "== $name: ok"
    else
        echo "== $name: FAILED"
        failed="$failed $name"
    fi
}

step rom make -s -C "$root/backplane/bios" BUILD="$build" check
step docs make -s -C "$root/docs" check
step clock python3 -I "$root/tools/clock_literals.py"

if [ -n "$failed" ]; then
    echo "check: failed:$failed"
    exit 1
fi
echo "check: all passed"
