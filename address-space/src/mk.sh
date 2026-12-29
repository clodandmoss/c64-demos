#!/bin/bash
# Build order:
#   tables.py : math tables (build/tables.asm) and character set (build/chars.bin)
#   music.sh  : score.py + player.asm -> build/tune.prg, tune.sym, address-space.sid
#   plan.py   : flight path, captions, colours (build/path.asm, build/story.asm)
#   64tass    : main.asm -> build/address-space.prg
# mk.sh [first bar]: build/address-space.prg
set -e; cd "$(dirname "$0")"; mkdir -p build rec
python3 tables.py; ./music.sh; python3 plan.py
64tass -q -a -C -Wno-portable -D SKIP=${1:-0} -o ${2:-build/address-space.prg} -L build/main.lst -l build/main.sym main.asm  # SKIP = start bar of the tour (even numbers only)
ls -l build/address-space.prg | cut -c1-90; grep -E '^(caps|path|patold|patnew|wsin|sh)\b' build/main.sym || true
