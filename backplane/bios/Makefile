# The backplane BIOS: a full 512 KB ROM A image (bios.rom) with the BIOS
# and Woz Monitor in its top 16 KB, the font (font/) in block 30 and the
# video demo (demo.s, demo/) in block 29. Needs oocc's ca65 and ld65: OOCC
# names a built oocc, or tools/oocc.sh builds oocc at tools/oocc.pin the first
# time and says where (Python 3 too). The demo's graphics are made by demo/make_assets.py, and committed. The boot
# splash's sound is the sound card's (revision 3 plays it from its own flash,
# on one record); `make splash` remakes the video card's splash ROM, the
# sound's samples and tables for the card's flash, and the preview
# (splash/README.md).
#
#   make            # bios.rom and bios.rom.lbl (labels for --symbols), bios-even.rom and bios-odd.rom
#   make BUILD=dir  # the same, objects and images in dir (made if it isn't there), for a build out of the tree
#   make check      # the images match ../../release/1.0/SHA256SUMS (the ROM as released at 1.0), the labels SHA256SUMS.oocc
#   make OOCC=dir   # with the oocc built in dir (its bin/ca65 and bin/ld65)
#
# The emulator (ooe-6502) runs it: emulator --machine ../../machine/backplane.machine bios.rom

# oocc's own variables would send its tools to another oocc's files; clean and splash need no oocc.
unexport OOCC_HOME OOCC_INC OOCC_ASMINC OOCC_LIB OOCC_OBJ OOCC_CFG
ifneq ($(filter-out clean splash,$(or $(MAKECMDGOALS),all)),)
OOCC   ?= $(shell sh ../../tools/oocc.sh)
OOCC   := $(OOCC)
$(if $(OOCC),,$(error no oocc: tools/oocc.sh said why))
endif
CA65    = $(OOCC)/bin/ca65
LD65    = $(OOCC)/bin/ld65
AFLAGS  = -g  # debug info, so -Ln lists every label, not just the exports
OBJS    = bios.o wozmon.o video.o input.o apple.o sd.o demo.o splash.o flash.o diag21.o diag22.o diag23.o
# The ROM's diagnostics (hw/diag.md, plan 2) take oohw's modules, built for the ROM (OOHW_ROM): each block its own
# copy of those it uses, block 23's under the plain names, block 22's and 21's with their number in each name
# (OOHW_BLK, oohw.inc), so the one link holds all three.
OOHW    = ../oohw
HWOBJS  = hw-hwmem.o hw-hwzp.o \
          hw22-hwprobe.o hw22-hwclock.o hw22-hwfmt.o hw22-hwmem.o hw22-hwport.o hw22-hwzp.o \
          hw21-hwprobe.o hw21-hwclock.o hw21-hwfmt.o hw21-hwsdid.o hw21-hwzp.o
BUILD  ?= .
B       = $(BUILD)
ROM     = $(B)/bios.rom
CHIPS   = $(B)/bios-even.rom $(B)/bios-odd.rom
SUMS    = ../../release/1.0/SHA256SUMS
LBLSUM  = ../../release/1.0/SHA256SUMS.oocc

# Linked to a temporary file, then the flash's sums written (romsum.py), then renamed: a failed step leaves no bios.rom.
# Then ROM A's two chips, a file each for a programmer: the even bytes and the odd (romsplit.py).
.DELETE_ON_ERROR:
all: $(ROM) $(CHIPS)

$(B):
	mkdir -p $@

$(ROM): $(addprefix $(B)/,$(OBJS) $(HWOBJS)) bios.cfg romsum.py
	$(LD65) -C bios.cfg $(addprefix $(B)/,$(OBJS) $(HWOBJS)) -o $(ROM).tmp -Ln $(ROM).lbl
	python3 romsum.py $(ROM).tmp $(ROM).lbl
	mv $(ROM).tmp $(ROM)

$(B)/bios-odd.rom: $(B)/bios-even.rom
$(B)/bios-even.rom: $(ROM) romsplit.py
	python3 romsplit.py $(ROM) $(B)/bios-even.rom $(B)/bios-odd.rom

$(B)/%.o: %.s backplane.inc diag.inc diagcon.inc diagtest.inc diagsnd.inc $(OOHW)/oohw.inc font/vga8x16.bin $(wildcard demo/*.bin) | $(B)
	$(CA65) $(AFLAGS) -I $(OOHW) $< -o $@

$(B)/hw-%.o: $(OOHW)/%.s $(OOHW)/oohw.inc backplane.inc | $(B)
	$(CA65) $(AFLAGS) -I . -I $(OOHW) -D OOHW_ROM $< -o $@

$(B)/hw22-%.o: $(OOHW)/%.s $(OOHW)/oohw.inc backplane.inc | $(B)
	$(CA65) $(AFLAGS) -I . -I $(OOHW) -D OOHW_ROM -D OOHW_BLK=22 $< -o $@

$(B)/hw21-%.o: $(OOHW)/%.s $(OOHW)/oohw.inc backplane.inc | $(B)
	$(CA65) $(AFLAGS) -I . -I $(OOHW) -D OOHW_ROM -D OOHW_BLK=21 $< -o $@

# The sums are of the files' names alone, so they hold for any BUILD. The three images are checked against SUMS, the
# 1.0 record, unchanged; bios.rom.lbl against LBLSUM (the owner, 2026-12-29, oo-1 issue 15): oocc's ld65 writes the
# names ca65 makes for a macro's .LOCAL symbols with _ where 1.0's ld65 wrote - (cc65's dd27ec869, label names VICE
# reads), every address and every other line the same.
check: all
	cd $(B) && { grep -v ' bios\.rom\.lbl$$' $(abspath $(SUMS)); cat $(abspath $(LBLSUM)); } | sha256sum -c -

splash:
	$(MAKE) -C splash

clean:
	rm -f $(addprefix $(B)/,$(OBJS) $(HWOBJS)) $(ROM) $(ROM).lbl $(CHIPS)

.PHONY: all check clean splash
