# Working on the OO-1

Read this before changing the ROM BIOS, `oohw`, the machine file, the hardware design or the Technical Reference.
It is short on purpose: the [Technical Reference](docs/oo1-technical-reference/README.md) is the reference, and
[hw/](hw/) is the design record behind it.

This repository is **OO-1 1.0**: the hardware and ROM BIOS 0.26 as frozen when OODOS 1.0 shipped (tag `v1.0`,
split from the 6502 repository on 2026-12-01), and from 1.0.1 (tag `v1.0.1`) the machine file's clock lines and the
clock record, with no ROM change. New machines are the OO-2's, in the oo-2 repository; ideas from here
are ported there, never linked.

## How work is run

- This repository follows the rules across the OOCS repositories in the oocs repository's `AGENTS.md`, and the
  **sdlc skill** (code-monkeys, 1.6.0 or later) with these settings:

  <!-- sdlc:begin -->
  tracker: gitea
  release.model: train
  roles.coordinator: claude-coord
  roles.builder: claude-builder
  skill.min_version: 1.6.0
  setup.roles: coordinated
  setup.hub: oocs
  setup.model: none
  setup.accepted: 2026-12-25
  <!-- sdlc:end -->

  `setup.hub: oocs`: what OOCS is, how its work reaches the owner and what it uses of the machine are in the
  oocs repository's `AGENTS.md`, and are not repeated here.

- **Work is tracked on the OOCS project board in Gitea:** each piece of work is an issue in the repository whose
  code it changes, a long design is a page in the oocs wiki, and the owner's decisions are quoted on the issue.
  `main` is protected: the owner merges pull requests.
- **This repository keeps what belongs with the code:** the code and its tests, the README and CHANGELOG, the
  guides and references, the specs and frozen interfaces, and this file.
- New issues use the templates in `.gitea/ISSUE_TEMPLATE/`.

## Which book

- **The BIOS, a driver, or code on the bare machine or in ROM:** the
  [OO-1 Technical Reference](docs/oo1-technical-reference/README.md). Every register that an equate in
  [`backplane.inc`](backplane/bios/backplane.inc) names has an entry there, and
  [docs/index/registers.json](docs/index/registers.json) lists them all with their anchors.
- **Why something is the way it is:** [hw/design.md](hw/design.md) (the bus, the north bridge, every card),
  [hw/clock-8mhz.md](hw/clock-8mhz.md), [hw/console.md](hw/console.md), [hw/modules.md](hw/modules.md),
  [hw/diag.md](hw/diag.md) (the ROM's diagnostics and `oohw`).
- **A program under OODOS** (a `.COM` or `.PRL`): not here. OODOS, its Guides and the rules for its programs (the
  BDOS call, what OODOS owns, SYSINFO's exception, the 1.0 freeze of the interfaces programs use) are in the
  [oodos repository's AGENTS.md](https://github.com/jeffersonjhunt/oodos/blob/v1.0/AGENTS.md).
- **The emulator** that runs this machine is ooe-6502's
  ([its repository](https://github.com/jeffersonjhunt/ooe-6502/tree/v1.0)). It carries this repository's 1.0 ROM
  and machine file as a pinned kit.

For the Technical Reference's registers, the ROM's entries and cycle timing, the code is right and the book is a
bug: where they differ, fix the book.

## The rules

- **The registers are `backplane.inc`'s.** Every I/O register has its equate there and its entry in the Technical
  Reference, and `make -C docs check` holds the two together. Use the equates, not bare addresses. A register that
  is designed but not emulated gets no equate until the emulator has it.
- **The clock is one constant.** The ROM's CPU clock is `HZ` in `backplane.inc` (8,181,818 Hz); everything the ROM
  times derives from it. The hardware's record of all the clocks is
  [`machine/oo1_clock.h`](machine/oo1_clock.h), and the emulator's is the machine file's `clock` lines (in master
  ticks); `tools/check_clock.py` holds those two and `HZ` together.
- **The ROM's entry points as released at 1.0 change only through the owner** (the 1.0 freeze, applied to the ROM).
  The jump table at `$C800` (nine entries, the ninth the dispatching entry `$C818`), what each takes and returns,
  and the flash blocks' layout stay as `release/1.0/SHA256SUMS` records them. A change that would move or remove
  one, or change what it does, goes to the owner first, named, with why.
- **The sound card is revision 3 (`$A3`)**: the ROM drives no other. (The rule "no support or tests for a revision
  that has been replaced", the owner's of 2026-11-24, ended at 1.0, the owner, 2026-11-30: a later revision is
  supported as an addition, never by changing what revision 3 does.)
- **No Digital Research text or code,** in code, tests or books. Write from the meaning, in our own words.
- **The splash's stamp font** (`backplane/bios/splash/fonts/`) is freeware but not ours to redistribute: it stays
  untracked.

## Building and checking

- **The ROM:** `make -C backplane/bios` (oocc, at `tools/oocc.pin` or `OOCC`, and Python 3) gives `bios.rom`, `bios.rom.lbl`, `bios-even.rom` and
  `bios-odd.rom`; `BUILD=dir` builds out of the tree, and `make -C backplane/bios check` compares them with
  [release/1.0/SHA256SUMS](release/1.0/SHA256SUMS). A change to the ROM changes those sums: that is a new
  release, the owner's to name.
- **The book:** `make -C docs check` ([docs/README.md](docs/README.md#checking-the-book)). An equate added to
  `backplane.inc` fails it until its entry is written. A link out of this repository is an absolute URL to the
  GitHub mirror, pinned to a tag (`https://github.com/jeffersonjhunt/<repo>/blob/v1.0/...`).
- **Everything:** `tools/check.sh` runs the ROM's sums, the book's check (and its own tests, when it has changed)
  and the clock check, and fails if any fails. Run it before a commit lands.

## Testing: in proportion to the change

The owner's rule: the testing effort is what limits how fast work moves, so size it to what the change can break.

- **A branch, once, at its end, the gate:** `tools/check.sh`, which is quick. Its time has not been measured: write
  it here at the next run. The machine is frozen at 1.0, so there is little else to run; the emulator's tests of it
  are ooe-6502's.
- **Content** (a doc line, a page's text, a plan): read your own diff, run the one check that reads it or none, push.
- **New tests** guard behaviour someone could plausibly break in real use. Nothing pins incidental figures (sizes,
  counts, timings).
- **No mutants, and no breaking the code on purpose to watch a test fail,** but where a test guards something that
  matters and it isn't plain from reading it that it can fail.
- **One heavy check on the host at a time.** No check on main after a merge, if the branch's ran on that main.
