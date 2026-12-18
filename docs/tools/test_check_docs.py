#!/usr/bin/env python3
"""check_docs.py's own test (docs/README.md, "Checking the book").

    python3 -I -B docs/tools/test_check_docs.py

Copies what the check reads (docs/, hw/, AGENTS.md, README.md, backplane.inc
and the files the book links to and lists) into a scratch directory, checks
the copy as it is (it must pass), then breaks a fresh copy one way at a time,
one case for each kind of thing the check finds, and expects the check to fail,
saying what it found. tools/check.sh runs it only when docs/tools/ has changed:
the book's own changes need only the check. Python 3's standard library only.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CHECK = os.path.join(HERE, "check_docs.py")
TR12 = "docs/oo1-technical-reference/12-front-panel.md"
TR14 = "docs/oo1-technical-reference/14-emulator-notes.md"
BP = "backplane/bios/backplane.inc"


def links_out(root):
    """The files outside docs/ and hw/ that docs/ and AGENTS.md link to."""
    out = set()
    for dirpath, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            if f.endswith(".md"):
                out |= targets(root, os.path.join(dirpath, f))
    out |= targets(root, os.path.join(root, "AGENTS.md"))
    return {p for p in out if not p.startswith(("docs" + os.sep, "hw" + os.sep))}


def targets(root, path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    out = set()
    found = re.findall(r"\]\(([^)\s#]+)(?:#[^)]*)?\)", text)
    # A listing's file too, if it is there: docs/README.md shows the marker itself, in a code block.
    found += [t for t in re.findall(r"^<!--\s*listing:\s*(\S+?)(?::\d+-\d+)?\s*-->\s*$", text, re.M)
              if os.path.isfile(os.path.join(os.path.dirname(path), t))]
    for t in found:
        if not re.match(r"^[a-z][a-z0-9+.-]*:", t):
            p = os.path.relpath(os.path.normpath(os.path.join(os.path.dirname(path), t)), root)
            if not p.startswith(".."):
                out.add(p)
    return out


def copy_tree(dest):
    ignore = shutil.ignore_patterns("build", "__pycache__")
    for d in ("docs", "hw"):
        shutil.copytree(os.path.join(REPO, d), os.path.join(dest, d), ignore=ignore)
    for f in sorted({"AGENTS.md", "README.md", BP} | links_out(REPO)):
        src = os.path.join(REPO, f)
        if os.path.isdir(src):
            os.makedirs(os.path.join(dest, f), exist_ok=True)  # a link to a directory: it need only exist
            continue
        os.makedirs(os.path.dirname(os.path.join(dest, f)), exist_ok=True)
        shutil.copy2(src, os.path.join(dest, f))


def run(root):
    p = subprocess.run([sys.executable, "-I", "-B", CHECK, "--root", root],
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def edit(root, rel, old, new, count=1):
    path = os.path.join(root, rel)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if old not in text:
        raise AssertionError(f"the case's own text isn't in {rel}: {old!r}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new, count))


def append(root, rel, text):
    with open(os.path.join(root, rel), "a", encoding="utf-8") as f:
        f.write(text)


def edit_entry(root, rel, anchor, old, new):
    """edit(), but only within the entry whose anchor is `anchor`, up to the next entry's."""
    path = os.path.join(root, rel)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    start = text.index(f'<a id="{anchor}"></a>')
    end = text.find('<a id="', start + 1)
    end = len(text) if end < 0 else end
    if old not in text[start:end]:
        raise AssertionError(f"the case's own text isn't in {rel}'s {anchor}: {old!r}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text[:start] + text[start:end].replace(old, new, 1) + text[end:])


# (name, what breaks the copy, a message the check must give; None: the check must pass)
CASES = [
    ("the tree as it is", lambda r: None, None),
    ("an I/O equate in backplane.inc with no entry",
     lambda r: edit(r, BP, "NB_ID           = NB + $7F", "NB_ID           = NB + $7F\nNB_NEW          = NB + $27"),
     "no entry reg-c6a7 (NB_NEW)"),
    ("a register entry at an address no equate has",
     lambda r: (edit(r, TR12, '<a id="reg-c77f">', '<a id="reg-c77e">'),
                edit(r, TR12, "### $C77F CONSOLE_ID", "### $C77E CONSOLE_ID")),
     "no equate in backplane.inc is $C77E"),
    ("a register entry with the wrong module",
     lambda r: edit_entry(r, TR12, "reg-c77f", "E, the console card", "D, the north bridge"),
     "$C77F is module E's"),
    ("an entry missing a template heading",
     lambda r: edit_entry(r, TR12, "reg-c77f", "#### Reset\n\n`$E1`.\n\n", ""),
     "reg-c77f: no '#### Reset' where the register template has it"),
    ("an anchor twice in a file",
     lambda r: append(r, TR14, '\n<a id="here"></a>\n\n<a id="here"></a>\n'), "anchor here twice"),
    ("a link to an anchor that isn't there",
     lambda r: append(r, TR14, "\nSee [it](12-front-panel.md#reg-c001).\n"),
     "no anchor reg-c001 in docs/oo1-technical-reference/12-front-panel.md"),
    ("a listing that isn't its file",
     lambda r: edit(r, "backplane/bios/bios.s", "; nine of them.", "; nine of these."),
     "listing of ../../backplane/bios/bios.s differs from the file at its line 2"),
    ("a Technical Reference section with no status tag",
     lambda r: append(r, TR14, "\n## Untagged\n\nText.\n"), "section 'Untagged' doesn't start with 'Status:"),
    ("a register index edited by hand",
     lambda r: edit(r, "docs/index/registers.json", '"status": "emulated"', '"status": "proposed"'),
     "docs/index/registers.json: isn't what the entries generate"),
    ("no I/O equates in backplane.inc",
     lambda r: open(os.path.join(r, BP), "w").close(), "examined no I/O equates in backplane.inc"),
]


def main():
    failed = 0
    with tempfile.TemporaryDirectory(prefix="check_docs.") as tmp:
        for i, (name, breaks, want) in enumerate(CASES):
            root = os.path.join(tmp, str(i))
            copy_tree(root)
            breaks(root)
            code, out = run(root)
            if want is None:
                ok = code == 0 and "check_docs: OK" in out
            else:
                ok = code == 1 and want in out
            print(f"{'ok  ' if ok else 'FAIL'} {name}")
            if not ok:
                failed += 1
                wanted = "a pass" if want is None else repr(want)
                print(f"     exit {code}; wanted {wanted}; it said:")
                print("     " + out.strip().replace("\n", "\n     "))
            shutil.rmtree(root)
    print(f"test_check_docs: {len(CASES)} cases, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
