#!/bin/bash
# Build build/music.prg ($1000) and address-space.sid (PSID v5, 3 SID + FM)
set -e; cd "$(dirname "$0")"; mkdir -p build; python3 score.py
# Wrapper source for the music: CITY = 0 (not inside the picture program), 3 SIDs,
# SPEED = 7 frames per row, ROWS = 16, so one bar = 112 frames (about 107 bpm).
# The tune is assembled alone at $6000 for the .sid file. main.asm includes
# player.asm and music.asm again at the same address.
# (No comments inside the here-document: it is assembler input.)
cat > build/tune.asm <<'A'
CITY = 0
NSID = 3
NSV = 9
NCH = 18
SPEED = 7
ROWS = 16
* = $6000
        jmp p_init
        jmp p_play
        .include "../player.asm"
        .include "music.asm"
A
# Turns build/tune.prg into a PSID v5 file.
64tass -q -a -C -Wno-portable -o build/tune.prg -L build/tune.lst -l build/tune.sym build/tune.asm
python3 - <<'P2'
import struct,re
b=open('build/tune.prg','rb').read(); bars=int(re.search(r'NBARS = (\d+)',open('build/music.asm').read())[1])
s=lambda t:t.encode().ljust(32,b'\0'); bcd=lambda v:int(str(v),16); ms=round(bars*112*19656*1000/985248)
# Header: version 5, data offset $7c, load 0, init $6000, play $6003, 1 song,
# flags: $004 PAL, $020 8580, $040 pan L C R, $400 song length appended, $800 FM OPL,
# byte $7a = 3 (number of SIDs), byte $7b = 0 (from $d420, step $20).
# v5: PAL, 8580, pan L C R, embedded length, FM OPL
# Song length table: BCD minutes, seconds, milliseconds.
h=struct.pack('>4sHHHHHHHI',b'PSID',5,0x7c,0,0x6000,0x6003,1,1,0)+s('Address Space')+s('Claude')+s('2026 Claude')+struct.pack('>HBBBB',0x4|0x20|0x40|0x400|0x800,0,0,3,0)
open('build/address-space.sid','wb').write(h+b+struct.pack('>BBH',bcd(ms//60000),bcd(ms//1000%60),bcd(ms%1000))); print('end $%04x'%(0x6000+len(b)-2))
P2
