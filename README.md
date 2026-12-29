The One Off One (OO-1)
======================

The OO-1 is a backplane computer: a W65C02S at 8.18 MHz on a CPU card with its north bridge and ROM, 1 MB of RAM,
and cards for video, sound, storage, USB, serial, DMA, a Disk II and the front panel, with an Apple II mode. This
repository holds its hardware design, its ROM BIOS and its Technical Reference. No card is built yet; the machine
runs in the emulator.

Writing code for it? Read [AGENTS.md](AGENTS.md) first; the book is in [docs/](docs/README.md).

## What's here

| Path | What |
|---|---|
| [`backplane/bios/`](backplane/bios/) | the ROM BIOS: boot, the Woz Monitor, the video demo, the SD card boot, Apple II mode, the diagnostics, the boot splash; `backplane.inc` names every register |
| [`backplane/oohw/`](backplane/oohw/) | the hardware library the ROM's diagnostics (and OODOS's SYSINFO) share |
| [`machine/backplane.machine`](machine/backplane.machine) | the machine definition the emulator loads: the clocks, the device map and the ROM |
| [`machine/oo1_clock.h`](machine/oo1_clock.h) | the hardware's record of the clocks: OSC, native mode's ratio, `NATIVE_HZ`, `APPLE_HZ` |
| [`hw/`](hw/) | the design record: [design.md](hw/design.md) (the bus, the north bridge, every card), the clock, the console, the modules, the video card's KiCad and pin map, the diagnostics, the OO-AP expansion |
| [`docs/`](docs/README.md) | the [OO-1 Technical Reference](docs/oo1-technical-reference/README.md) and its check |
| [`release/1.0/`](release/1.0/SHA256SUMS) | the sha256 of each ROM file as released at 1.0 |

## Building the ROM

Needs oocc, the OOCS fork of cc65: its ca65 and ld65 (the 1.0 images were built with cc65's ca65 V2.18, and oocc's
build them byte for byte). `OOCC` names a built oocc; without it, [tools/oocc.sh](tools/oocc.sh) fetches oocc at the
commit [tools/oocc.pin](tools/oocc.pin) names, from the forge this checkout came from, and builds it once into a
cache. And Python 3.

```sh
make -C backplane/bios            # bios.rom (all 512 KB of ROM A), bios.rom.lbl, bios-even.rom, bios-odd.rom
make -C backplane/bios BUILD=out  # the same, into out/ (made if it isn't there)
```

`bios.rom` is ROM A, ready for a programmer, with the BIOS in its top 16 KB, the font in block 30 and the video
demo in block 29; `bios-even.rom` and `bios-odd.rom` are its two chips. `make -C backplane/bios splash` remakes
the boot splash's assets ([backplane/bios/splash/README.md](backplane/bios/splash/README.md)).

## Checking it

```sh
tools/check.sh
```

runs the four checks, and fails if any fails:

- the ROM, built afresh, matches [`release/1.0/SHA256SUMS`](release/1.0/SHA256SUMS), and its labels
  [`SHA256SUMS.oocc`](release/1.0/SHA256SUMS.oocc) (oocc's ld65 writes a macro's local names with `_` for 1.0's `-`;
  every address is the same);
- `make -C docs check`: the Technical Reference against `backplane.inc` and the BIOS sources it lists (and the
  check's own tests, `make -C docs test`, when the check has changed);
- [`tools/check_clock.py`](tools/check_clock.py): `machine/oo1_clock.h`, `backplane.inc`'s `HZ` and the machine
  file's `clock` lines agree.

## Status: 1.0

This is OO-1 1.0.1, tagged `v1.0.1`: 1.0's hardware and ROM BIOS 0.26 as frozen when OODOS 1.0 shipped (tag `v1.0`,
2026-12-01), unchanged, with the machine file's clock lines and the clock record (`machine/oo1_clock.h`) added.
The ROM's entry points as released at 1.0 change only through the owner. New machines are the OO-2's, in their
own repository.

## Where the rest lives

Until 2026-12-01 the OO-1 project was one repository, [6502](https://github.com/jeffersonjhunt/6502), now an
archive. It was split four ways, each with the history of its own files:

- **oo-1** (here): the computer, its ROM BIOS and the Technical Reference.
- **[oodos](https://github.com/jeffersonjhunt/oodos)**: One Off DOS, the OO-1's operating system: OODOS, OOLIB,
  OOUI, GW-BASIC, and the Programmer's and User's Guides.
- **[ooe-6502](https://github.com/jeffersonjhunt/ooe-6502)**: the One Off Emulator for 6502: the emulator that runs
  the OO-1, its WebAssembly build and the web app. It carries this repository's 1.0 ROM and machine file as a
  pinned kit.
- **[oo-2](https://github.com/jeffersonjhunt/oo-2)**: the One Off Two, the next machine.

A 6502 commit cited in a message here resolves in the archive; [split/6502-commit-map.txt](split/6502-commit-map.txt)
maps each 6502 commit to its counterpart here (or its nearest kept ancestor).

## Licence

MIT ([LICENSE](LICENSE)). The ROM's font, `backplane/bios/font/vga8x16.bin`, is under CC BY-SA 4.0
([its licence](backplane/bios/font/LICENSE-CC-BY-SA-4.0.txt), [its notes](backplane/bios/font/README.md)). The One Off Endeavors
logo and the splash image made from it are not MIT: all rights reserved ([TRADEMARKS.md](TRADEMARKS.md)).

[THIRD-PARTY.md](THIRD-PARTY.md) lists the third-party material here: what, from where, under which licence, in which
folder.

The One Off names and logos (OO-1 and the rest) are trademarks of One Off Endeavors, LLC, not under the
licence: [TRADEMARKS.md](TRADEMARKS.md).
