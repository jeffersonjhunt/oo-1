#!/bin/sh
# oo-1's checks, run locally (there is no CI): each step says what it did, and the script fails if any failed.
#
#   tools/check.sh
#
#   1. the ROM, built afresh out of the tree, matches release/1.0/SHA256SUMS, its labels SHA256SUMS.oocc (make -C backplane/bios check);
#   2. the Technical Reference against backplane.inc and the BIOS sources it lists (make -C docs check);
#   3. the check's own tests (make -C docs test), only when docs/tools/ differs from origin/main;
#   4. machine/oo1_clock.h, backplane.inc's HZ and the machine file's clock lines agree (tools/check_clock.py).
#
# Needs oocc (its ca65 and ld65: OOCC, or built at tools/oocc.pin by tools/oocc.sh) and Python 3.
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
if base=$(git -C "$root" merge-base HEAD origin/main 2>/dev/null) &&
    git -C "$root" diff --quiet "$base" -- docs/tools/ &&
    [ -z "$(git -C "$root" ls-files --others --exclude-standard -- docs/tools/)" ]; then
    echo "== docs_tests: skipped (docs/tools/ is origin/main's)"
else
    step docs_tests make -s -C "$root/docs" test
fi
step check_clock python3 -I "$root/tools/check_clock.py"

if [ -n "$failed" ]; then
    echo "check: failed:$failed"
    exit 1
fi
echo "check: all passed"
