#!/bin/bash
# build/first-light.prg and build/first-light.sid (PSID v5, 3 SID + FM)
# Steps: gen.py makes the tables, create build/wait.inc (one nop) if missing,
# assemble the demo (BRIGHT0 = start brightness for tests), assemble the tune
# alone, then add a PSID header and a song length entry.
set -e; cd "$(dirname "$0")"; mkdir -p build; python3 gen.py; [ -f build/wait.inc ] || echo '        nop' > build/wait.inc
64tass -q -a -C -Wno-portable -o build/first-light.prg -L build/main.lst -l build/main.sym -D BRIGHT0=${BRIGHT0:-0} main.asm
64tass -q -a -C -Wno-portable -o build/tune.prg -l build/tune.sym tune.asm
# Inline Python: PSID v5 header. Flags $004 PAL, $020 8580, $040 panning layout
# 1 (left, centre, right), $400 song length table, $800 (presumably FM, this is
# the FM tune). Byte $7a = 3 SIDs, $7b = 0 (steps of $20). Length =
# (6144 + $500 + $200) frames of 19656 cycles.
python3 - <<'P'
import struct
b = open('build/tune.prg', 'rb').read(); s = lambda t: t.encode().ljust(32, b'\0'); bcd = lambda v: int(str(v), 16); ms = round((6144+0x500+0x200)*19656*1000/985248)
h = struct.pack('>4sHHHHHHHI', b'PSID', 5, 0x7c, 0, 0x1000, 0x1003, 1, 1, 0)+s('First Light')+s('Claude')+s('2026 Claude')+struct.pack('>HBBBB', 0x4|0x20|0x40|0x400|0x800, 0, 0, 3, 0)
open('build/first-light.sid', 'wb').write(h+b+struct.pack('>BBH', bcd(ms//60000), bcd(ms//1000 % 60), bcd(ms % 1000))); print('tune ends at $%04x, %.1f s' % (0x1000+len(b)-2, ms/1000))
P
