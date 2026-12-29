#!/bin/sh
# oocc.sh: oocc, the OOCS fork of cc65, at the commit tools/oocc.pin names (a commit on oocc's main), built the first
# time and cached per pin; its directory is printed, holding bin/ca65 and bin/ld65, which assemble and link the ROM
# (the owner, 2026-12-29: every OO-1 assembly build is oocc's). oocc's tools keep cc65's names, so they are called by
# the full path this prints, never from PATH. OOCC, naming a built oocc, comes first: then nothing is built.
#
#   tools/oocc.sh
#
# The source, the first that is there:
#   OOCC_REPO            a clone of oocc, read by `git archive` only, never changed
#   origin's address     with oo-1 replaced by oocc: the same forge, with the login this checkout uses
# No address is written in this repository. The build is ${XDG_CACHE_HOME:-~/.cache}/oo-1/oocc-PIN (`make bin`).
set -eu
if [ -n "${OOCC:-}" ]; then
    echo "$OOCC"
    exit 0
fi
# (oocc's own variables would send its tools to another oocc's headers and configurations)
unset OOCC_HOME OOCC_INC OOCC_ASMINC OOCC_LIB OOCC_OBJ OOCC_CFG
root=$(cd "$(dirname "$0")/.." && pwd)
pin=${OOCC_PIN:-$(sed -n '1s/^\([0-9a-f]\{40\}\)$/\1/p' "$root/tools/oocc.pin")}
[ -n "$pin" ] || { echo "oocc.sh: no commit in tools/oocc.pin" >&2; exit 1; }
cache=${XDG_CACHE_HOME:-$HOME/.cache}/oo-1
dir=$cache/oocc-$pin

if [ ! -f "$dir/.built" ]; then
    mkdir -p "$cache"
    # built beside the cache's directory, then moved into place: two builds at once never share a half-built tree
    work=$(mktemp -d "$cache/oocc-$pin.XXXXXX")
    bare=
    trap 'rm -rf ${work:+"$work"} ${bare:+"$bare"}' EXIT
    if [ -n "${OOCC_REPO:-}" ]; then
        repo=$OOCC_REPO
    else
        url=$(git -c safe.directory='*' -C "$root" remote get-url origin) ||
            { echo "oocc.sh: no origin to fetch oocc from: set OOCC_REPO or OOCC" >&2; exit 1; }
        url=$(echo "$url" | sed 's#/oo-1\(\.git\)*$#/oocc.git#')
        bare=$work.git
        repo=$bare
        echo "oocc.sh: oocc $pin from $url" >&2
        { git init -q --bare "$repo" && GIT_TERMINAL_PROMPT=0 git -C "$repo" fetch -q --depth 1 "$url" "$pin"; } >&2 ||
            { echo "oocc.sh: no oocc $pin from $url" >&2; exit 1; }
    fi
    git -c safe.directory='*' -C "$repo" archive --format=tar "$pin" | tar xf - -C "$work" ||
        { echo "oocc.sh: no oocc $pin in $repo" >&2; exit 1; }
    echo "oocc.sh: building oocc $pin" >&2
    if ! make -C "$work" -j"$(nproc 2>/dev/null || echo 4)" bin > "$work/build.log" 2>&1; then
        tail -30 "$work/build.log" >&2
        echo "oocc.sh: oocc $pin didn't build" >&2
        exit 1
    fi
    [ -x "$work/bin/ca65" ] && [ -x "$work/bin/ld65" ] || { echo "oocc.sh: oocc $pin built no ca65 or ld65" >&2; exit 1; }
    echo "$pin" > "$work/.built"
    if mv -T "$work" "$dir" 2>/dev/null; then
        work=
    else
        [ -f "$dir/.built" ] || { echo "oocc.sh: can't put oocc at $dir" >&2; exit 1; }
    fi                                  # (else another build put it there first, and this one is removed)
fi
echo "$dir"
