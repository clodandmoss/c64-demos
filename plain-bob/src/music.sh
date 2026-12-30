#!/bin/bash
# Build the two SID files (PSID v5: 3 SIDs or 1) from tune.asm and a header written by Python.

# music.sh: build/plain-bob.sid and build/plain-bob-1sid.sid (PSID v5)
set -e; cd "$(dirname "$0")"; python3 score.py
for n in 3 1; do 64tass -q -a -C -Wno-portable -D TSID=$n -o build/tune$n.prg -L build/tune$n.lst -l build/tune$n.sym tune.asm; done
python3 - <<'P'
import struct
s = lambda t: t.encode().ljust(32, b'\0'); bcd = lambda v: int(str(v), 16); ms = round(164 * 48 * 19656 * 1000 / 985248)
# version 5: PAL, 8580, song length as the last 4 bytes, 3 SIDs at $d400 $d420 $d440
for n, name in ((3, 'plain-bob'), (1, 'plain-bob-1sid')):
    b = open('build/tune%d.prg' % n, 'rb').read(); fl = 4 | 0x20 | 0x400 | (0x40 if n == 3 else 0)
    # PSID v5 header: flags at $76, then startPage, pageLength, $7A, $7B. In version 5 the low
    # nibble of $7A is the total number of SIDs (3), not an address as in v3/v4.
    h = struct.pack('>4sHHHHHHHI', b'PSID', 5, 0x7c, 0, 0x1000, 0x1003, 1, 1, 0) + s('Plain Bob') + s('Claude') + s('2026 Claude, after trad.') + struct.pack('>HBBBB', fl, 0, 0, 3 if n == 3 else 0, 0)
    open('build/%s.sid' % name, 'wb').write(h + b + struct.pack('>BBH', bcd(ms // 60000), bcd(ms // 1000 % 60), bcd(ms % 1000)))
    print(name, 'end $%04x' % (0x1000 + len(b) - 2), ms / 1000, 's')
P
