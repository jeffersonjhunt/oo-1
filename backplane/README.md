Backplane computer software
===========================

Software for the backplane computer designed in `../hw/design.md`. Until the
hardware exists it runs in the emulator ([ooe-6502](https://github.com/jeffersonjhunt/ooe-6502)), on
`../machine/backplane.machine`.

## bios/ ##

A minimal BIOS, built with oocc's ca65 and ld65 (`make -C bios`). `bios.rom` is the whole
512 KB of ROM A, ready for a programmer, with the BIOS in its top 16 KB.

At reset the north bridge maps that block read-only at `$C000-$FFFF`
(`$C000-$C7FF` is the I/O hole). The BIOS copies itself into RAM block 63,
the top of bank F, points W3 and VEC at the read-only copy, puts W2 back on
RAM block 2 and starts the Woz Monitor on the terminal. The same image boots
when the bus spy has loaded it into RAM and held /BOOTSEL.

The terminal is the serial card's COM1 at `$C300`, the TL16C552A's first UART;
the addresses are in `bios/backplane.inc`. NMI re-enters the monitor.

```
make -C bios                 # BUILD=dir for a build out of the tree; make -C bios check for the 1.0 sums
emulator --machine ../machine/backplane.machine bios/bios.rom    # ooe-6502's terminal app
```

## oohw/ ##

The hardware library the system tools share ([`../hw/diag.md`](../hw/diag.md), "The library: oohw.lib"): card
discovery by ID byte, the CPU's clock against the DS3231 and the video frame, the clock chip's status, the SD
card's identity, and number output. `oohw.inc` is its interface. OODOS's Makefile builds it into `build/oohw.lib`
for SYSINFO; the ROM's diagnostics (flash blocks 21-23, `bios/diag2*.s`) assemble the same sources into the
flash, a copy in each block that uses them (`OOHW_ROM`, `OOHW_BLK`).
