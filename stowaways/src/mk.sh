#!/bin/bash
# BUILD SCRIPT. Order: export.py (living minds -> data.s, data.h, w0/w1.bin), nettab.py (math tables),
# notes.py (tone and effect tables), cc65 (main.c -> main.s), ca65 (all .s), ld65 with c64.cfg (flat memory
# image $0801 upward), pack.c (own cruncher), 64tass unpack.asm (BASIC stub + unpacker + packed image = the .prg).
# mk.sh [state.json]: build/stowaways.prg from the living island
# TOP = address just above the image end ($ff00), START = address of _main_start taken from the label file.
set -e; cd "$(dirname "$0")"; mkdir -p build rec; export PATH=/usr/bin:$PATH; export CC65_HOME=${CC65_HOME:-/usr/share/cc65}
# $DEF can carry extra cc65 flags, e.g. -DSHOW (see main.c decided()). -Cl makes C locals static (faster).
python3 export.py ${1:-minds.json} >build/export.log; python3 nettab.py; python3 notes.py
cc65 -t none -Or -Cl $DEF main.c -o build/main.s 2>build/cc.log || { cat build/cc.log; exit 1; }
for f in main data nettab; do ca65 -t none build/$f.s -o build/$f.o; done; for f in net sys bins; do ca65 -t none $f.s -o build/$f.o; done
ld65 -C c64.cfg -Ln build/main.lbl -m build/main.map -o build/image.bin build/{bins,sys,main,net,data,nettab}.o none.lib
# The awk line prints the segment ranges of the linker map as a size check.
gcc -O2 -w pack.c -o build/pack; build/pack build/image.bin build/image.pak
64tass -q -DTOP='$ff00' -DSTART=$(awk '$3=="._main_start"{print "$" substr($2,3)}' build/main.lbl) unpack.asm -o build/stowaways.prg
awk '/^Segment list/{s=1} s&&NF==5&&$2~/^00/{printf "%s %s-%s  ",$1,substr($2,3),substr($3,3)} /^Exports/{exit}' build/main.map; echo
ls -l build/stowaways.prg | awk '{print $5,$9}'
