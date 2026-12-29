# ============================================================================
# sim.py : runs the finished .prg in the small 6502 simulator (sim6502.c,
# compiled to build/sim6502.so by hand) without a video chip. Each frame() is
# one raster interrupt plus main loop cycles. Used by t_see.py, t_keys.py and
# t_song.py.
# ============================================================================
"""The whole program in the simulator: frames, notes, screen, keys, stick"""
import ctypes, shutil, os
import numpy as np
from PIL import Image
class Sim:
    def __init__(s, prg='build/no-two-alike.prg', sym='build/main.sym', seed=7, tag=''):  # seed = CIA timer value, so every run grows other flakes
        so = 'build/sim%s%d.so' % (tag, seed); shutil.copy('build/sim6502.so', so)  # own copy of the library per instance (separate 64 KB of memory)
        s.L = ctypes.CDLL(os.path.abspath(so)); s.M = (ctypes.c_uint8 * 65536).in_dll(s.L, 'M'); s.K = (ctypes.c_uint8 * 8).in_dll(s.L, 'K')
        s.L.run.restype = s.L.frame.restype = ctypes.c_long; s.L.frame.argtypes = [ctypes.c_long]; s.BAD = ctypes.c_int.in_dll(s.L, 'BAD'); s.PC = ctypes.c_uint16.in_dll(s.L, 'PC'); s.IRQC = ctypes.c_long.in_dll(s.L, 'IRQC')
        b = open(prg, 'rb').read(); s.M[0x801:0x801 + len(b) - 2] = list(b[2:])
        s.Y = {}
        for l in open(sym):             # read the labels from the 64tass -l file
            p = l.split('=')
            if len(p) == 2 and '.' not in p[0] and p[1].strip()[:1] in '$0123456789': s.Y[p[0].strip()] = int(p[1].strip().replace('$', '0x'), 0)
        s.M[0xdc04] = seed; s.M[0xdc05] = seed * 7 & 255; s.M[0xd012] = 251; s.PC.value = s.Y['boot']; s.n = 0; s.worst = 0; s.r = np.random.default_rng(seed)
        s.L.run(s.Y['boot'], 1)
        s.PC.value = s.Y['boot']
    def frame(s, k=1):
        for _ in range(k):
            s.M[0xd012] = 251; s.M[0xd41b] = int(s.r.integers(256)); s.L.frame(18300 if s.n else 900000); s.n += 1  # fake raster line 251 and random $d41b; 18300 cycles left for main
            assert not s.BAD.value, 'crash %02x near %04x' % (s.BAD.value, s.PC.value)  # BAD = illegal opcode
            s.worst = max(s.worst, s.IRQC.value)
    def z(s, n): return s.M[s.Y[n]]
# pic: rebuild the screen image from bitmap, colours and sprite tables
    def pic(s):
        """Hires picture with the sprites of this frame, each flake drawn once"""
        PAL = [(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]
        b = np.unpackbits(np.frombuffer(bytes(s.M[0x2000:0x2000+8000]), np.uint8)).reshape(25, 40, 8, 8); c = np.frombuffer(bytes(s.M[0x400:0x400+1000]), np.uint8).reshape(25, 40, 1, 1)
        im = np.where(b, c >> 4, c & 15); f = b.transpose(0, 2, 1, 3).reshape(200, 320).copy(); im = im.transpose(0, 2, 1, 3).reshape(200, 320).copy()
        g = lambda n, i: s.M[s.Y[n] + i]
        for i in range(16):
            y = (g('fyh', i & 7) + (128 if i > 7 else 0) & 255) - 50; x = g('fxl', i) + 256 * g('fxh', i) - 24; a = g('fptr', i) * 64
            sp = np.unpackbits(np.frombuffer(bytes(s.M[a:a+63]), np.uint8)).reshape(21, 24)
            for u, v in zip(*np.nonzero(sp)):
                if 0 <= y + u < 200 and 0 <= x + v < 320 and not f[y + u, x + v]: im[y + u, x + v] = g('fcol', i)
        return Image.fromarray(np.array(PAL, np.uint8)[im])
