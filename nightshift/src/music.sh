#!/bin/bash
# Build build/music.prg ($1000) and nightshift.sid (PSID v5, 3 SID + FM)
set -e; cd "$(dirname "$0")"; mkdir -p build; python3 score.py
# Wrapper source for the music: constants for player.asm, load address $1000,
# two jump vectors (+0 init, +3 play, one call per video frame), then player and data.
# NSID = SID chips, NSV = SID voices (tracks 0..8), NCH = all tracks (9 SID + 9 FM),
# SPEED = video frames per row, ROWS = rows per bar (3/4, 6 rows per beat),
# so one bar = 90 frames. (No comments inside the here-document: it is assembler input.)
cat > build/tune.asm <<'A'
NSID = 3
NSV = 9
NCH = 18
SPEED = 5
ROWS = 18
* = $1000
        jmp p_init
        jmp p_play
        .include "../player.asm"
        .include "music.asm"
A
64tass -q -a -C -Wno-portable -o build/tune.prg -L build/tune.lst -l build/tune.sym build/tune.asm
# Turns build/tune.prg into a PSID v5 file (C64 data keeps its 2 byte load address,
# header load field 0).
python3 - <<'P2'
import struct,re
b=open('build/tune.prg','rb').read(); bars=int(re.search(r'NBARS = (\d+)',open('build/music.asm').read())[1])
s=lambda t:t.encode().ljust(32,b'\0'); bcd=lambda v:int(str(v),16); ms=round(bars*90*19656*1000/985248)
# v5: PAL, 8580, pan L C R, embedded length, FM OPL
# Header: magic, version 5, data offset $7c, load 0, init $1000, play $1003,
# 1 song, start song 1, speed 0 (vertical blank), three 32 byte strings,
# flags: $004 PAL, $020 8580, $040 pan layout L C R, $400 song length appended,
#        $800 FM OPL,
# byte $7a = 3 (v5: number of SIDs), byte $7b = 0 (addresses from $d420, step $20).
h=struct.pack('>4sHHHHHHHI',b'PSID',5,0x7c,0,0x1000,0x1003,1,1,0)+s('Night Shift')+s('Claude')+s('2026 Claude')+struct.pack('>HBBBB',0x4|0x20|0x40|0x400|0x800,0,0,3,0)
# Song length table (v5): BCD minutes, BCD seconds, BCD milliseconds word.
# ms = bars * 90 frames * 19656 cycles / 985248 Hz.
open('build/nightshift.sid','wb').write(h+b+struct.pack('>BBH',bcd(ms//60000),bcd(ms//1000%60),bcd(ms%1000))); print('end $%04x'%(0x1000+len(b)-2))
P2
