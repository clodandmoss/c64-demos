# ============================================================================
# flakes.py : host preview. Grows flakes the way the C64 does (tune decides
# the airs) using ref.c built as build/ref.so, and draws them to a PNG.
# Not part of the program build. build/ref.so must be compiled by hand
# (gcc -shared). t_snow.py imports TUNE, AIR, SC from here.
# Run as a script it takes no arguments and writes build/f1.png.
# ============================================================================
"""Flakes grown by the tune: every note is a layer of air. python3 flakes.py out margin [frames per step]"""
import ctypes as C, numpy as np, sys
from PIL import Image
L = C.CDLL('build/ref.so'); ORD = (C.c_ubyte * 2 * 1024).in_dll(L, 'ORD'); tip = C.c_int.in_dll(L, 'tip')
R = 47; Y = [round(1.732 * k) for k in range(R + 1)]
AIR = [(90, 262), (108, 197), (128, 131), (154, 66), (192, 33), (230, 13), (77, 524), (141, 393)]  # (beta, gamma) of the 8 airs, same table as tabs.py
TUNE = 'G4:3 A4:1 G4:2 E4:6 G4:3 A4:1 G4:2 E4:6 D5:4 D5:2 B4:6 C5:4 C5:2 G4:6 A4:4 A4:2 C5:3 B4:1 A4:2 G4:3 A4:1 G4:2 E4:6 A4:4 A4:2 C5:3 B4:1 A4:2 G4:3 A4:1 G4:2 E4:6 D5:4 D5:2 F5:3 D5:1 B4:2 C5:6 E5:6 C5:3 G4:1 E4:2 G4:3 F4:1 D4:2 C4:12'.split()  # the melody as note:sixteenths
SC = {'C4':0,'D4':1,'E4':2,'F4':3,'G4':4,'A4':5,'B4':6,'C5':7,'D5':8,'E5':9,'F5':10}
# grow(seed): returns [(note index, air, pitch)] per frozen cell, rows, steps
def grow(seed, margin=10, fps=3, air=AIR):
    r = np.random.default_rng(seed); off = int(r.integers(8)); lay = []; n = 0; k = 0
    L.start(128, margin); fr = 0; row = 0; st = 0
    for i, w in enumerate(TUNE):
        p, d = w.split(':'); a = (SC[p] + off) & 7
        if r.integers(4) == 0: a = int(r.integers(8))
        row += int(d)
        while fr < row * 11:            # 11 frames per row
            m = L.step(*air[a], margin); lay += [(i, a, p)] * (m - len(lay)); fr += fps; st += 1
            if tip.value >= R: return lay, row, st
    return lay, row, st
# draw: 12-fold symmetric 192x168 picture, pattern by note or air
def draw(lay, mode=1):
    im = np.zeros((168, 192), np.uint8)
    for k, (i, a, p) in enumerate(lay):
        q, r = ORD[k]; pat = (1, 1, 1, 1) if mode == 0 or (i & 1 if mode == 1 else a in (0, 1, 6, 7)) else (1, 0, 0, 1)
        for x, y in ((2 * q + r, Y[r]), (q - r, Y[q + r]), (q + 2 * r, Y[q])):
            for j, (u, v) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                if pat[j]:
                    a_, b_ = x - 1 + u, y - 1 + v
                    for xx in (a_, -1 - a_):
                        for yy in (b_, -1 - b_): im[84 + yy, 96 + xx] = 255
    return im
if __name__ == '__main__':
    rows = []
    for mg in (6, 10, 16, 30):
        o = []
        for s in range(8): lay, row, st = grow(s, mg); o.append(draw(lay)); print(mg, s, 'cells', len(lay), 'row', row, 'steps', st, 'tip', tip.value)
        rows.append(np.hstack(o))
    Image.fromarray(np.vstack(rows)).save('build/f1.png')
