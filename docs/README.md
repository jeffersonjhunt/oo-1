# The OO-1's book

One book here, the [OO-1 Technical Reference](oo1-technical-reference/README.md): the machine without OODOS, for
BIOS, driver and OOLIB writers and for bare-metal and ROM programs. [hw/](../hw/) is the design record: the why,
the decisions, the options turned down. The book is the reference: the what, written from hw/'s as-built sections
and the code, linking back to hw/ for the reasons. For the registers, the ROM's entries, the emulator and cycle
timing, the code is right and the book is a bug.

OODOS's two books, the Programmer's Guide and the User's Guide, are in the
[oodos repository](https://github.com/jeffersonjhunt/oodos/blob/v1.0/docs/README.md), with the rules for programs
under OODOS. A link from this book to them, or to the emulator
([ooe-6502](https://github.com/jeffersonjhunt/ooe-6502/tree/v1.0)), is an absolute URL pinned to `v1.0`.

The books were written in phases G0-G4 in the 6502 repository, before the split (2026-12-01); G2 wrote the
Technical Reference, an entry for every register backplane.inc names. The history is kept here.

## Status tags

Every section of the Technical Reference, and every entry, says how far what it describes has got:

- **built:** on a real card.
- **emulated:** in the emulator, not built yet.
- **proposed:** designed, not built or emulated.

A section's tag is the line `Status: **tag**` straight after its heading; an entry's is its `#### Status`.

## Conventions

- **Numbers.** Hex with a `$`, in a code span: `$C680`, `$FF`. Decimal plain: 128 bytes. Binary with a `%`:
  `%1010`. Bits are numbered from 0, the least significant; "bit 7" is the top of a byte.
- **Registers.** The CPU's are A, X, Y, S, P and its flags (C, Z, I, D, V, N). A word in registers is "A (low)
  and X (high)", written A/X. A hardware register is called by its equate (`NB_WIN0`) and address (`$C680`), as
  [`backplane.inc`](../backplane/bios/backplane.inc) names it.
- **Anchors.** Every entry has an explicit HTML anchor on the line before its heading: `reg-` and the address in
  lower-case hex (`reg-c680`). Link to an entry as `11-north-bridge-and-rtc.md#reg-c680`; to a section by
  GitHub's heading anchor.
- **Prose.** Plain, short sentences, no selling.

## Entries

Registers are written as entries from [templates/register.md](templates/register.md), with fixed headings in a
fixed order (Equates, Module, Access, Bits, Reset, Status; Notes optional). The fields are `####` headings. A field
may have its own `#####` headings; they are part of that field.

**To add an entry:**

1. Copy the template's block into the right chapter, in order of address.
2. Fill in every heading. Take the facts from the code and its tests, and the reasons from hw/.
3. Take its anchor off [tools/unwritten.txt](tools/unwritten.txt), by hand or with `make -C docs prune`.
4. `make -C docs index`, then `make -C docs check`.

Every register the emulator decodes has an equate in `backplane.inc`, so its entry has the one source of truth the
check reads. A register that is designed but not emulated gets no equate until the emulator has it; its chapter
describes it in a proposed section.

## Index

[index/registers.json](index/registers.json) lists every I/O register equate, with its anchor, file and status
once its entry is written (`"documented": false` until then). It is **generated**, by `make -C docs index`
(`check_docs.py --write-index`), from the entries and backplane.inc, and committed; `make check` fails when the
committed index isn't what the entries generate.

## Listings

The book shows a source file with a listing marker, then a fenced block:

````
<!-- listing: ../../backplane/bios/bios.s:10-20 -->
```
...the file's lines, exactly...
```
````

`<!-- listing: path -->` shows the whole file. The check fails a listing that differs from its file, a marker that
isn't one of these two, and a code block under an entry's `#### Example` with no marker before it.

## Checking the book

```sh
make -C docs check      # the check, then its own negative cases
make -C docs coverage   # what is written, and what isn't yet
make -C docs index      # regenerate index/registers.json
make -C docs prune      # take what is written now off tools/unwritten.txt, then check
```

[tools/check_docs.py](tools/check_docs.py) (Python 3's standard library, run as `python3 -I -B`) checks:

- every I/O register equate in `backplane/bios/backplane.inc` (an address in `$C000-$C7FF`) has an entry, and
  every register entry's address and equates are backplane.inc's, and its Module the right module's ID and name;
- entries follow the template's headings, in order, with a known status;
- every anchor the index names exists, no anchor is there twice, and every relative link in docs/ and AGENTS.md,
  and every one in hw/*.md and README.md into docs/, resolves, to its file and its anchor (reference-style links
  and absolute URLs aren't followed);
- listings are their files, and an entry's Example, headings under it too, is a listing;
- every Technical Reference section has a status tag;
- the index is what the entries generate.

It prints how many equates, files, entries, links, listings and sections it examined, and fails if it found none of
any: a check that examined nothing hasn't passed.

**What isn't written yet** is listed in [tools/unwritten.txt](tools/unwritten.txt), one anchor a line. A missing
entry fails the check unless it's listed there; a listed one that has been written, or that names nothing in
backplane.inc, fails it too, so the list only shrinks. It is empty: G2 wrote every register. An equate added to
backplane.inc fails the check until it gets an entry or a line on the list.

[tools/test_check_docs.py](tools/test_check_docs.py) is the check's own test: it copies the tree, breaks the copy
one way at a time (an equate with no entry, an entry for one that doesn't exist, a wrong heading, a stale index, a
broken link, a listing that isn't its file, and so on) and expects each to fail with its message. `make check` runs
both, and so does [tools/check.sh](../tools/check.sh).
