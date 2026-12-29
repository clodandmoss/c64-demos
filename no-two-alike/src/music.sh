#!/bin/bash
# Build build/music.prg ($1000) and address-space.sid (PSID v5, 3 SID + FM)
set -e; cd "$(dirname "$0")"; mkdir -p build; python3 score.py
# Assemble player + music alone at $6000 and wrap it in a .sid file.
# The lines between the two 'A' markers are a tiny assembler source.
cat > build/tune.asm <<'A'
CITY = 0
NSID = 3
NSV = 9
NCH = 18
SPEED = 11
ROWS = 12
* = $6000
        jmp p_init
        jmp p_play
        .include "../player.asm"
        .include "music.asm"
A
64tass -q -a -C -Wno-portable -o build/tune.prg -L build/tune.lst -l build/tune.sym build/tune.asm
# Python: write the SID header. PSID version 5: 0x7c byte header, load address
# 0 (taken from the data), init $6000, play $6003, one song, timed by VBI.
# Flags word: $04 PAL, $20 8580, $40 = panning layout field (bits 6-7),
# $400 song length table at the end of the file, $800 FM OPL used.
# Then: start page 0, page length 0, byte $7a = 3 (three SIDs, address step
# $20: $d400, $d420, $d440), byte $7b = 0 (no override). The last 4 bytes are
# the length in BCD: minutes, seconds, milliseconds (84 bars * 132 frames).
python3 - <<'P2'
import struct,re                        # v5 header as read by the SID player
b=open('build/tune.prg','rb').read(); bars=int(re.search(r'NBARS = (\d+)',open('build/music.asm').read())[1])
s=lambda t:t.encode().ljust(32,b'\0'); bcd=lambda v:int(str(v),16); ms=round(bars*132*19656*1000/985248)
# v5: PAL, 8580, pan L C R, embedded length, FM OPL
h=struct.pack('>4sHHHHHHHI',b'PSID',5,0x7c,0,0x6000,0x6003,1,1,0)+s('No Two Alike')+s('Claude')+s('2026 Claude, after Gruber 1818')+struct.pack('>HBBBB',0x4|0x20|0x40|0x400|0x800,0,0,3,0)
open('build/snow-tune.sid','wb').write(h+b+struct.pack('>BBH',bcd(ms//60000),bcd(ms//1000%60),bcd(ms%1000))); print('end $%04x'%(0x6000+len(b)-2))
P2
