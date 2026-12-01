#!/usr/bin/env python3
"""check_docs.py's own test (docs/README.md, "Checking the book").

    python3 -I -B docs/tools/test_check_docs.py

Copies what the check reads (docs/, hw/, AGENTS.md, README.md, backplane.inc
and the files the book links to and lists) into a scratch directory, checks
the copy as it is (it must pass), then breaks a fresh copy one way at a time
and expects the check to fail, saying what it found. Python 3's standard
library only.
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
TR3 = "docs/oo1-technical-reference/03-boot.md"
TR10 = "docs/oo1-technical-reference/10-storage.md"
TR12 = "docs/oo1-technical-reference/12-front-panel.md"
TR14 = "docs/oo1-technical-reference/14-emulator-notes.md"
BP = "backplane/bios/backplane.inc"
UNWRITTEN = "docs/tools/unwritten.txt"
LISTING = "<!-- listing: ../../backplane/bios/bios.s:78-89 -->"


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


def run(root, *args):
    p = subprocess.run([sys.executable, "-I", "-B", CHECK, "--root", root, *args],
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


def edit_re(root, rel, pattern, new):
    """The first match of `pattern` in `rel` replaced by `new` (re.sub's), so a case needn't name text, such as
    a version, that the books change."""
    path = os.path.join(root, rel)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if not re.search(pattern, text):
        raise AssertionError(f"the case's own pattern isn't in {rel}: {pattern!r}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(re.sub(pattern, new, text, count=1))


def append(root, rel, text):
    with open(os.path.join(root, rel), "a", encoding="utf-8") as f:
        f.write(text)


def write(root, rel, text):
    with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
        f.write(text)


def drop_line(root, rel, pattern):
    path = os.path.join(root, rel)
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines(keepends=True)
    kept = [l for l in lines if not re.match(pattern, l)]
    if len(kept) == len(lines):
        raise AssertionError(f"no line {pattern!r} in {rel}")
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(kept)


def drop_listings(root):
    """Every listing marker in the books gone, wherever the books have them."""
    for dirpath, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            if f.endswith(".md"):
                path = os.path.join(dirpath, f)
                with open(path, encoding="utf-8") as fh:
                    text = fh.read()
                cut = re.sub(r"^<!--\s*listing:[^\n]*-->\n", "", text, flags=re.M)
                if cut != text:
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(cut)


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


def drop_entry(root, rel, anchor):
    """An entry taken out of its chapter: from its anchor to the next anchor, or the end."""
    path = os.path.join(root, rel)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    start = text.index(f'<a id="{anchor}"></a>')
    end = text.find('<a id="', start + 1)
    end = len(text) if end < 0 else end
    with open(path, "w", encoding="utf-8") as f:
        f.write(text[:start] + text[end:])


def pruned(root, out):
    """--prune took the written reg-c77f off unwritten.txt, and only that line: what it took off"""
    with open(os.path.join(root, UNWRITTEN), encoding="utf-8") as f:
        lines = f.read().splitlines()
    return "reg-c77f" not in lines and "pruned 1 written entries" in out and len(lines) == 5


# (name, what breaks the copy, a message the check must give; None: the check must pass)
CASES = [
    ("the tree as it is", lambda r: None, None),
    ("an I/O equate in backplane.inc with no entry",
     lambda r: edit(r, BP, "NB_ID           = NB + $7F", "NB_ID           = NB + $7F\nNB_NEW          = NB + $27"),
     "no entry reg-c6a7 (NB_NEW)"),
    ("an I/O equate in backplane.inc the check can't read",
     lambda r: edit(r, BP, "NB_ID           = NB + $7F", "NB_ID           = NB + $7F\nNB_NEW          = NB * 2"),
     "can't evaluate NB_NEW = NB * 2"),
    ("a register with no entry, on the unwritten list",
     lambda r: (drop_entry(r, TR12, "reg-c77f"), append(r, UNWRITTEN, "reg-c77f\n"), run(r, "--write-index")), None),
    ("a written register put back on unwritten.txt",
     lambda r: append(r, UNWRITTEN, "reg-c77f\n"), "reg-c77f is written now: take it off the list"),
    ("an unwritten register that names nothing",
     lambda r: append(r, UNWRITTEN, "reg-c001\n"), "reg-c001 names nothing in the sources"),
    ("a line on the unwritten list that isn't a register's anchor",
     lambda r: append(r, UNWRITTEN, "bdos-9\n"), "bdos-9 isn't a register entry's anchor"),
    ("a register listed twice",
     lambda r: (drop_entry(r, TR12, "reg-c77f"), append(r, UNWRITTEN, "reg-c77f\nreg-c77f\n"),
                run(r, "--write-index")), "reg-c77f twice"),
    ("a register entry at an address no equate has",
     lambda r: (edit(r, TR12, '<a id="reg-c77f">', '<a id="reg-c77e">'),
                edit(r, TR12, "### $C77F CONSOLE_ID", "### $C77E CONSOLE_ID")),
     "no equate in backplane.inc is $C77E"),
    ("a register entry whose heading has another address",
     lambda r: edit(r, TR12, "### $C77F CONSOLE_ID", "### $C77E CONSOLE_ID"), "reg-c77f: the heading says $C77E"),
    ("a register entry whose heading isn't '### $ADDR NAME: what'",
     lambda r: edit(r, TR12, "### $C77F CONSOLE_ID:", "### C77F CONSOLE_ID:"),
     "reg-c77f: the heading isn't '### $ADDR NAME: what'"),
    ("a register entry naming an equate of another address",
     lambda r: edit_entry(r, TR12, "reg-c77f", "`CONSOLE_ID`", "`CONSOLE_ID`, `CONSOLE_IEN`"),
     "CONSOLE_IEN is $C718 in backplane.inc, not $C77F"),
    ("a register entry leaving out an equate of its address",
     lambda r: edit(r, BP, "CONSOLE_ID      = $C77F", "CONSOLE_ID      = $C77F\nCONSOLE_TWO     = $C77F"),
     "CONSOLE_TWO is $C77F too, and its Equates don't name it"),
    ("a register entry with the wrong module",
     lambda r: edit_entry(r, TR12, "reg-c77f", "E, the console card", "D, the north bridge"),
     "$C77F is module E's"),
    ("a register entry with the wrong module name",
     lambda r: edit_entry(r, TR12, "reg-c77f", "E, the console card", "E, the north bridge"),
     "module E is the console card"),
    ("a Disk II register entry with the wrong module name",
     lambda r: edit_entry(r, TR10, "reg-c67f", "C, the Disk II card", "C, the video card"),
     "module C is the Disk II card"),
    ("an entry missing a template heading",
     lambda r: edit_entry(r, TR12, "reg-c77f", "#### Reset\n\n`$E1`.\n\n", ""),
     "reg-c77f: no '#### Reset' where the register template has it"),
    ("an entry's headings out of order",
     lambda r: edit_entry(r, TR12, "reg-c77f", "#### Reset\n\n`$E1`.\n\n#### Status\n\n**emulated**",
                          "#### Status\n\n**emulated**\n\n#### Reset\n\n`$E1`."),
     "reg-c77f: no '#### Reset' where the register template has it"),
    ("an entry with a heading the template hasn't",
     lambda r: edit_entry(r, TR12, "reg-c77f", "#### Notes\n", "#### Extra\n\nSome.\n\n#### Notes\n"),
     "reg-c77f: '#### Extra' isn't the register template's"),
    ("an entry with an empty field",
     lambda r: edit_entry(r, TR12, "reg-c77f", "R. Writes are ignored.\n", ""), "reg-c77f: '#### Access' is empty"),
    ("an entry with an unknown status",
     lambda r: edit_entry(r, TR12, "reg-c77f", "**emulated**", "**done**"), "reg-c77f: its Status is"),
    ("a heading under an entry's field is part of that field",
     lambda r: edit_entry(r, TR12, "reg-c77f", "#### Notes\n", "#### Notes\n\n##### In more detail\n\nThe same.\n"),
     None),
    ("the same entry twice",
     lambda r: append(r, TR14, "\n<a id=\"reg-c77f\"></a>\n### $C77F CONSOLE_ID: again\n"), "entry reg-c77f twice"),
    ("an anchor twice in a file",
     lambda r: append(r, TR14, '\n<a id="here"></a>\n\n<a id="here"></a>\n'), "anchor here twice"),
    ("a link to a file that isn't there",
     lambda r: append(r, TR14, "\nSee [nothing](no-such-file.md).\n"),
     "link to no-such-file.md: no docs/oo1-technical-reference/no-such-file.md"),
    ("a link to an anchor that isn't there",
     lambda r: append(r, TR14, "\nSee [it](12-front-panel.md#reg-c001).\n"),
     "no anchor reg-c001 in docs/oo1-technical-reference/12-front-panel.md"),
    ("a link to a heading of hw/ that isn't there",
     lambda r: append(r, TR14, "\nSee [it](../../hw/design.md#no-such-heading).\n"),
     "no anchor no-such-heading in hw/design.md"),
    ("a link out of the repository, now that the Guides are elsewhere",
     lambda r: append(r, TR14, "\nSee [it](../oodos-programmers-guide/README.md).\n"),
     "no docs/oodos-programmers-guide/README.md"),
    ("an absolute URL isn't followed",
     lambda r: append(r, TR14, "\nSee [it](https://github.com/jeffersonjhunt/oodos/blob/v1.0/docs/README.md#nowhere).\n"),
     None),
    ("a link from hw/ into docs/ to a file that isn't there",
     lambda r: append(r, "hw/design.md", "\nSee [nothing](../docs/no-such-file.md).\n"),
     "link to ../docs/no-such-file.md: no docs/no-such-file.md"),
    ("a link from README.md into docs/ to an anchor that isn't there",
     lambda r: edit(r, "README.md", "](docs/README.md)", "](docs/README.md#no-such-heading)"),
     "no anchor no-such-heading in docs/README.md"),
    ("a link from AGENTS.md to a file that isn't there",
     lambda r: append(r, "AGENTS.md", "\nSee [nothing](no-such-file.md).\n"), "link to no-such-file.md: no no-such-file.md"),
    ("a listing that isn't its file",
     lambda r: edit(r, "backplane/bios/bios.s", "; nine of them.", "; nine of these."),
     "listing of ../../backplane/bios/bios.s differs from the file at its line 2"),
    ("a listing past its file's end",
     lambda r: edit(r, TR3, LISTING, LISTING.replace("78-89", "78-99999")), "lines 78-99999 aren't in its"),
    ("a listing of a file that isn't there",
     lambda r: edit(r, TR3, LISTING, LISTING.replace("bios.s", "nosuch.s")), "no such file"),
    ("a listing marker that isn't one",
     lambda r: edit(r, TR3, LISTING, LISTING.replace("listing:", "listing")), "a listing marker that isn't"),
    ("no listings", drop_listings, "examined no listings"),
    ("a Technical Reference section with no status tag",
     lambda r: append(r, TR14, "\n## Untagged\n\nText.\n"), "section 'Untagged' doesn't start with 'Status:"),
    ("no Technical Reference sections",
     lambda r: [os.remove(os.path.join(r, "docs/oo1-technical-reference", f))
                for f in os.listdir(os.path.join(r, "docs/oo1-technical-reference")) if f != "README.md"],
     "examined no Technical Reference sections"),
    ("a register index edited by hand",
     lambda r: edit(r, "docs/index/registers.json", '"status": "emulated"', '"status": "proposed"'),
     "docs/index/registers.json: isn't what the entries generate"),
    ("an index naming an anchor that isn't there",
     lambda r: edit(r, "docs/index/registers.json", '"anchor": "reg-c77f"', '"anchor": "reg-c001"'),
     "anchor reg-c001 isn't in oo1-technical-reference/12-front-panel.md"),
    ("no index", lambda r: os.remove(os.path.join(r, "docs/index/registers.json")),
     "docs/index/registers.json: missing"),
    ("--prune takes what is written now off the list",
     lambda r: append(r, UNWRITTEN, "reg-c77f\n"), pruned, ("--prune",)),
    ("--prune leaves a listed register that names nothing, which fails",
     lambda r: append(r, UNWRITTEN, "reg-c001\n"), "reg-c001 names nothing", ("--prune",)),
    ("no I/O equates in backplane.inc",
     lambda r: open(os.path.join(r, BP), "w").close(), "examined no I/O equates in backplane.inc"),
]


def main():
    failed = 0
    with tempfile.TemporaryDirectory(prefix="check_docs.") as tmp:
        for i, (name, breaks, want, *args) in enumerate(CASES):
            root = os.path.join(tmp, str(i))
            copy_tree(root)
            breaks(root)
            code, out = run(root, *(args[0] if args else ()))
            if callable(want):  # a check of what it printed, the copy as it is
                ok = code == 0 and want(root, out)
            elif want is None:
                ok = code == 0 and "check_docs: OK" in out
            else:
                ok = code == 1 and want in out
            print(f"{'ok  ' if ok else 'FAIL'} {name}")
            if not ok:
                failed += 1
                wanted = ("a pass" if want is None else want.__doc__.split(":")[0].strip() if callable(want)
                          else repr(want))
                print(f"     exit {code}; wanted {wanted}; it said:")
                print("     " + out.strip().replace("\n", "\n     "))
            shutil.rmtree(root)
    print(f"test_check_docs: {len(CASES)} cases, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
