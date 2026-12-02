#!/usr/bin/env python3
"""The OO-1's clocks, said three times, agree.

    tools/check_clock.py      prints each check; fails, naming what differs, if any doesn't hold

The clocks are written down in three places, each for its own reader:

  - machine/oo1_clock.h, the hardware's record: OSC as OSC_NUM / OSC_DEN Hz, native mode's OSC clocks a cycle
    (NATIVE_OSC_NUM / NATIVE_OSC_DEN), and NATIVE_HZ and APPLE_HZ, whole hertz rounded down;
  - backplane/bios/backplane.inc's HZ, the ROM's (and OODOS's) native clock;
  - machine/backplane.machine's `clock` lines, the emulator's: each clock in ticks of its master, which the
    `clock master hz=` line states (`clock NAME ticks=N`; Apple II mode's `long=L/C`, every Cth cycle L ticks).

The checks: the clock lines are master, osc, cpu, apple and disk2, once each, with only their own options; the
master is OSC times the osc line's ticks; native mode's cycle is OSC x NATIVE_OSC_NUM /
NATIVE_OSC_DEN exactly, and its rate, rounded down, is NATIVE_HZ and HZ; Apple II mode's C cycles are 912 OSC
clocks (÷14, every 65th ÷16), rounded down APPLE_HZ; the Disk II's sequencer is OSC / 7; and the header's
NATIVE_HZ and APPLE_HZ are the formulas this script computes them by.
"""

import os
import re
import sys
from fractions import Fraction

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = "machine/oo1_clock.h"
INC = "backplane/bios/backplane.inc"
MACHINE = "machine/backplane.machine"
# Each clock line's name and the options it takes (the first is required).
CLOCKS = {"master": ("hz",), "osc": ("ticks",), "cpu": ("ticks",), "apple": ("ticks", "long"), "disk2": ("ticks",)}


def read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def number(text):
    return int(text.replace("'", "").replace("_", ""))


def header():
    """oo1_clock.h's constants: the literal ones, and NATIVE_HZ's and APPLE_HZ's formulas as written."""
    text = read(HEADER)
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    consts = {name: number(value) for name, value in re.findall(r"\b([A-Z_]+)\s*=\s*([0-9][0-9']*)\s*[,;]", code)}
    formulas = {name: re.sub(r"\s+", "", body)
                for name, body in re.findall(r"constexpr\s+\w+\s+(NATIVE_HZ|APPLE_HZ)\s*=\s*([^;]*);", code)}
    asserts = {name: number(value) for name, value in re.findall(r"static_assert\(\s*(APPLE_HZ)\s*==\s*([0-9']+)", code)}
    return consts, formulas, asserts


def hz_inc():
    m = re.search(r"^HZ\s*=\s*([0-9]+)\s*(?:;.*)?$", read(INC), re.M)
    return int(m.group(1)) if m else None


def clock_lines(errors):
    """The machine file's clock lines: {name: (line number, {option: value})}."""
    lines = {}
    for n, raw in enumerate(read(MACHINE).split("\n"), 1):
        words = raw.split("#", 1)[0].split()
        if not words or words[0] != "clock":
            continue
        where = f"{MACHINE}:{n}"
        if len(words) < 2:
            errors.append(f"{where}: a clock line with no name")
            continue
        name, opts = words[1], {}
        for w in words[2:]:
            key, eq, value = w.partition("=")
            if not eq or key in opts:
                errors.append(f"{where}: clock {name}: '{w}' isn't one key=value")
            opts[key] = value
        if name not in CLOCKS:
            errors.append(f"{where}: clock {name}: not one of {', '.join(CLOCKS)}")
        elif name in lines:
            errors.append(f"{where}: clock {name}: given again (line {lines[name][0]})")
        elif CLOCKS[name][0] not in opts or set(opts) - set(CLOCKS[name]):
            errors.append(f"{where}: clock {name}: takes {' and '.join(CLOCKS[name])}, has {' '.join(words[2:])}")
        else:
            lines[name] = (n, opts)
    for name in CLOCKS:
        if name not in lines:
            errors.append(f"{MACHINE}: no clock {name} line")
    return lines


def fraction(text):
    num, _, den = text.partition("/")
    return Fraction(int(num), int(den) if den else 1)


def main():
    errors, said = [], []

    def check(ok, what, why):
        (said if ok else errors).append(what if ok else f"{what}: {why}")

    consts, formulas, asserts = header()
    need = ["OSC_NUM", "OSC_DEN", "NATIVE_OSC_NUM", "NATIVE_OSC_DEN"]
    missing = [c for c in need if c not in consts] + [f for f in ("NATIVE_HZ", "APPLE_HZ") if f not in formulas]
    hz = hz_inc()
    lines = clock_lines(errors)
    if missing or hz is None or errors:
        for c in missing:
            errors.append(f"{HEADER}: no {c}")
        if hz is None:
            errors.append(f"{INC}: no HZ = <number>")
        return report(said, errors)

    osc = Fraction(consts["OSC_NUM"], consts["OSC_DEN"])
    num, den = consts["NATIVE_OSC_NUM"], consts["NATIVE_OSC_DEN"]
    native_hz = consts["OSC_NUM"] * den // (consts["OSC_DEN"] * num)
    apple_hz = consts["OSC_NUM"] * 65 // (consts["OSC_DEN"] * 912)

    check(formulas["NATIVE_HZ"] == "static_cast<uint32_t>(OSC_NUM*NATIVE_OSC_DEN/(OSC_DEN*NATIVE_OSC_NUM))",
          f"{HEADER}: NATIVE_HZ is OSC x NATIVE_OSC_DEN / NATIVE_OSC_NUM rounded down ({native_hz:,} Hz)",
          f"its formula is {formulas['NATIVE_HZ']}")
    check(formulas["APPLE_HZ"] == "static_cast<uint32_t>(OSC_NUM*65/(OSC_DEN*912))",
          f"{HEADER}: APPLE_HZ is 65 cycles in 912 OSC clocks rounded down ({apple_hz:,} Hz)",
          f"its formula is {formulas['APPLE_HZ']}")
    check(asserts.get("APPLE_HZ") == apple_hz, f"{HEADER}: its static_assert on APPLE_HZ says {apple_hz:,}",
          f"it says {asserts.get('APPLE_HZ')}")
    check(hz == native_hz, f"{INC}: HZ is NATIVE_HZ ({native_hz:,})", f"HZ is {hz:,}")

    master = fraction(lines["master"][1]["hz"])
    t = {name: int(opts["ticks"]) for name, (_, opts) in lines.items() if "ticks" in opts}
    at = {name: f"{MACHINE}:{lines[name][0]}" for name in lines}

    check(master == osc * t["osc"], f"{at['master']}: the master is OSC x {t['osc']} (the osc line's ticks)",
          f"{master} Hz isn't {osc * t['osc']} Hz")
    check(master / t["osc"] == osc, f"{at['osc']}: osc is {float(osc):,.1f} Hz (OSC_NUM / OSC_DEN)",
          f"master / {t['osc']} is {master / t['osc']} Hz")
    check(Fraction(t["cpu"], t["osc"]) == Fraction(num, den),
          f"{at['cpu']}: a native cycle is {num} / {den} OSC clocks (NATIVE_OSC_NUM / NATIVE_OSC_DEN)",
          f"{t['cpu']} ticks is {Fraction(t['cpu'], t['osc'])} OSC clocks")
    check(master // t["cpu"] == native_hz, f"{at['cpu']}: the cpu's rate rounded down is NATIVE_HZ and HZ",
          f"master / {t['cpu']} rounded down is {master // t['cpu']:,}")

    long_ticks, _, every = lines["apple"][1].get("long", "").partition("/")
    if not long_ticks.isdigit() or not every.isdigit():
        errors.append(f"{at['apple']}: clock apple: long= is L/C, the Cth cycle's ticks and C")
    else:
        long_ticks, every = int(long_ticks), int(every)
        span = (every - 1) * t["apple"] + long_ticks
        check(t["apple"] == 14 * t["osc"] and long_ticks == 16 * t["osc"] and every == 65,
              f"{at['apple']}: Apple II mode's cycle is OSC / 14, every 65th OSC / 16",
              f"{t['apple']} ticks, every {every}th {long_ticks}")
        check(span == 912 * t["osc"], f"{at['apple']}: its {every} cycles are 912 OSC clocks ({span:,} ticks)",
              f"they are {Fraction(span, t['osc'])} OSC clocks")
        check(master * every // span == apple_hz, f"{at['apple']}: its rate rounded down is APPLE_HZ",
              f"it is {master * every // span:,}")
    check(t["disk2"] == 7 * t["osc"], f"{at['disk2']}: the Disk II's sequencer is OSC / 7",
          f"{t['disk2']} ticks is OSC / {Fraction(t['disk2'], t['osc'])}")
    return report(said, errors)


def report(said, errors):
    for line in said:
        print(f"check_clock: {line}")
    for line in errors:
        print(f"check_clock: FAILED: {line}")
    if errors:
        print(f"check_clock: {len(errors)} disagreement(s) among {HEADER}, {INC}'s HZ and {MACHINE}'s clock lines")
        return 1
    print("check_clock: the header, HZ and the clock lines agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
