#!/bin/bash
# Top level build. Order matters:
#   music.sh : score.py + player.asm -> build/tune.prg, tune.sym, nightshift.sid, lights.asm
#   gfx.py   : draws the canal picture (imported again by data.py; run here as preview)
#   data.py  : build/data.asm, data2.asm, bitmap.bin, sprites.bin
#   64tass   : main.asm -> build/nightshift.prg
# Build everything: build/nightshift.sid and build/nightshift.prg. mk.sh 1 = debug border
set -e; cd "$(dirname "$0")"; mkdir -p build; ./music.sh; python3 gfx.py; python3 data.py
# main.asm reads the player's variables directly. This line pulls the addresses of
# bar, row, trig and frame from the tune's symbol file into build/tune.inc as
# pbar, prow, ptrig, pframe.
python3 -c "import re; t=open('build/tune.sym').read(); print('\\n'.join('p%s = %s'%m for m in re.findall(r'^(bar|row|trig|frame)\\s*= (\\S+)',t,re.M)))" > build/tune.inc
64tass -q -a -C -D DEBUG=${1:-0} -Wno-portable -o build/nightshift.prg -L build/main.lst -l build/main.sym main.asm  # -D DEBUG=1 adds the late-frame and raster-overrun checks
grep -E 'codeend' build/main.sym; ls -l build/nightshift.prg | cut -c1-90  # codeend must stay below $a000 (the bitmap load address)
