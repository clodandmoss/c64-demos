# Test: assembles snow.asm alone with a jump table at $1000, runs it in the
# simulator next to ref.c and compares T and U after every step. Also prints
# the cycle counts of one step. Needs build/sim6502.so and build/ref.so.
"""6502 code against ref.c: vapour, ice and order after every step. python3 t_snow.py [flakes]"""
import ctypes as C, numpy as np, subprocess, sys
from flakes import L, TUNE, SC, AIR, tip
open('build/t_snow.asm', 'w').write('U = $6000\nT = $6700\nSL = $6e00\nSH = $7500\ntgl = $7c00\ntgh = $7d00\nquq = $7e00\nqur = $7f00\nquk = $5f00\n        * = $1000\n        jmp setair\n        jmp sstart\n        jmp sstep\n        .include "../snow.asm"\n        .cerror * > $5f00\n')  # jump table: $1000 setair, $1003 sstart, $1006 sstep
subprocess.run('64tass -q -C -a build/t_snow.asm -o build/t_snow.prg', shell=True, check=True)
S = C.CDLL('build/sim6502.so'); M = (C.c_ubyte * 65536).in_dll(S, 'M'); A, X, Y = [C.c_int.in_dll(S, k) if 0 else C.c_ubyte.in_dll(S, k) for k in 'AXY']
S.run.restype = C.c_long if 0 else C.c_int
U, T, SL, SH = [(C.c_ubyte * 1664).in_dll(L, k) for k in ('U', 'T', 'SL', 'SH')]
d = open('build/t_snow.prg', 'rb').read(); M[0x1000:0x1000 + len(d) - 2] = list(d[2:]); print('code', len(d))
def call(a, x=None):
    if x: A.value, X.value, Y.value = x  # set registers A, X, Y before the call if given
    return S.run(a, 10**7)
cyc = []
for s in range(int(sys.argv[1]) if len(sys.argv) > 1 else 3):  # per flake: random air offset and margin ($25)
    r = np.random.default_rng(s); off = int(r.integers(8)); mg = 6 + s % 4; M[0x25] = mg; fr = row = n = 0
    call(0x1000, (128, 131, 0)); call(0x1003); L.start(128, mg)
    for w in TUNE:
        p, k = w.split(':'); a = AIR[(SC[p] + off) & 7]; row += int(k); call(0x1000, (a[0], a[1] & 255, a[1] >> 8))
        while fr < row * 11 and tip.value < 47:
            fr += 3; n += 1; L.step(*a, mg); cyc.append(call(0x1006))
            for nm, x, base in (('T', T, 0x6700), ('U', U, 0x6000)):  # compare the used part of every row
                x = np.frombuffer(x, np.uint8); y = np.frombuffer(M, np.uint8)[base:base + 1664]
                for rr in range(24):
                    e = max(0, 49 - 2 * rr); a0 = rr * 64 + 4
                    if (x[a0:a0 + e] != y[a0:a0 + e]).any(): print('DIFF', s, n, nm, 'row', rr, x[a0:a0 + e], y[a0:a0 + e]); sys.exit(1)
    c = np.array(cyc[-n:]); print('flake', s, 'steps', n, 'tip', tip.value, 'same. cycles: mean %d, last 50: %d, most %d' % (c.mean(), c[-50:].mean(), c.max()))
