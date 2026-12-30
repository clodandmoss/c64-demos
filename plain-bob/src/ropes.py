# Draws the braid: for each of the 7 kinds of row a tile of 6 x 24 characters (48 x 192 wide
# pixels, multicolour) plus an owner map. Writes build/ropes.bin, owner.bin, path.bin
# (x position of each strand on each of 48 lines, also used for the bells and the clock).

"""Rope tiles: 7 kinds of row, each 6 char rows x 24 columns, multicolour bitmap + owner map. Gives build/ropes.bin, a preview and the bell paths"""
import numpy as np
from PIL import Image
# lane width, row height, braid width in pixels
LW, H, W = 32, 48, 192                                     # lane, row and braid in pixels
X = lambda p: p * LW + 16.0
ST5t, ST5b = [.5, -1, 1, -1, .5, 0], [-.5, 1, -1, 1, -.5, 0]  # slopes at the top and the bottom of a "5" row
Z = [0] * 6
# swaps per kind of change
SW = {'5': [(0, 1), (2, 3)], '1': [(1, 2), (3, 4)], 'P': [(2, 3)], 'B': [(1, 2)], 'S': []}
def bot(t, sl):                                             # slope list by lane at the bottom, given the strand that ends there
    return sl
KIND = {'5': ('5', ST5t, ST5b), '1': ('1', ST5b, ST5t), 'P': ('P', ST5b, ST5t), 'B': ('B', ST5b, ST5t), 'S': ('S', Z, Z), 'A': ('5', Z, ST5b), 'E': ('B', ST5b, Z)}
ORDER = ['5', '1', 'P', 'B', 'S', 'A', 'E']
# paths: a cubic (Hermite) curve from the lane at the top to the lane at the bottom, with slopes
# chosen so that consecutive tiles join smoothly
def paths(k):
    """x of each strand (by lane at the top) for lines 0..48"""
    t, a, b = KIND[k]; to = list(range(6))
    for i, j in SW[t]: to[i], to[j] = j, i
    y = np.linspace(0, 1, H + 1); out = []
    for i in range(6):
        p0, p1 = X(i), X(to[i]); m0, m1 = a[i] * LW * .8, b[to[i]] * LW * .8
        out.append((2 * y**3 - 3 * y**2 + 1) * p0 + (y**3 - 2 * y**2 + y) * m0 + (-2 * y**3 + 3 * y**2) * p1 + (y**3 - y**2) * m1)
    return np.array(out), to
R = 7.5                                                     # half the rope
# tile: draw the strands in over/under order with a twisted rope shading
def tile(k):
    P, to = paths(k); t = KIND[k][0]
    own = np.full((H, W // 2), -1); sh = np.zeros((H, W // 2), int)
    order = [i for i in range(6) if to[i] == i]
    for i, j in SW[t]: order += [j, i] if t in '5P' else [i, j]   # over and under take turns, as in a plait
    for i in order:
        for y in range(H):
            x = (P[i][y] + P[i][y + 1]) / 2; sl = P[i][y + 1] - P[i][y]; w = R * np.sqrt(1 + sl * sl * .8)
            for q in range(W // 2):
                d = (q * 2 + 1 - x) / w
                if abs(d) < 1.28: 
                    if abs(d) >= 1: own[y, q] = -1; continue
                    tw = (y * 1.0 + d * 7 + 64) % 8            # the twist
                    v = 2 if d < -.72 or d > .62 else 3 if -.45 < d < .02 and 1.6 < tw < 6 else 1
                    if tw < 1.4 and abs(d) < .85: v = 2
                    own[y, q] = i; sh[y, q] = v
    return own, sh
# cells: cut into characters. A character has one owner (its two colours are in screen RAM);
# pixels of other strands in it become the shared grey (colour RAM)
def cells(own, sh):
    """bits: 01 light, 10 dark of the owner, 11 shared grey. A cell belongs to the strand with most of it"""
    bm = np.zeros((6, 24, 8), np.uint8); ow = np.full((6, 24), 6)
    for r in range(6):
        for c in range(24):
            o = own[r * 8:r * 8 + 8, c * 4:c * 4 + 4]; s = sh[r * 8:r * 8 + 8, c * 4:c * 4 + 4]; n = [(o == i).sum() for i in range(6)]
            if not sum(n): continue
            m = int(np.argmax(n)); ow[r, c] = m
            v = np.where(o == m, np.choose(s, [0, 1, 2, 1]), np.where(o >= 0, 3, 0))
            for y in range(8): bm[r, c, y] = v[y] @ np.array([64, 16, 4, 1])
    return bm, ow
def build():
    T = [cells(*tile(k)) for k in ORDER]
    return T
# C64 palette and the colour pairs of the six bells
PAL = [(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]
COL = [(3, 14), (7, 8), (13, 5), (10, 2), (4, 6), (1, 12)]   # light, dark of bells 1 to 6
if __name__ == '__main__':
    T = build(); rows = '0123456789'
    bm = np.concatenate([t[0].reshape(-1) for t in T]); ow = np.concatenate([t[1].reshape(-1) for t in T])
    bm.astype(np.uint8).tofile('build/ropes.bin'); ow.astype(np.uint8).tofile('build/owner.bin')
    # preview picture of one lead
    path = np.array([[np.round(paths(k)[0][i][:48]) for i in range(6)] for k in ORDER]).astype(np.uint8); path.tofile('build/path.bin')
    seq = 'SA1515151' + '5P51515151' + '5B'; cur = list(range(6)); im = np.zeros((48 * len(seq), W, 3), np.uint8)
    for n, k in enumerate(seq):
        b, o = T[ORDER.index(k)]
        for r in range(6):
            for c in range(24):
                if o[r, c] == 6: continue
                li, da = COL[cur[o[r, c]]]; pal = [0, li, da, 11]
                for y in range(8):
                    for q in range(4): im[n * 48 + r * 8 + y, c * 8 + q * 2:c * 8 + q * 2 + 2] = PAL[pal[b[r, c, y] >> (6 - 2 * q) & 3]]
        for i, j in SW[KIND[k][0]]: cur[i], cur[j] = cur[j], cur[i]
    a = Image.fromarray(im); h = im.shape[0] // 3; o = Image.new('RGB', (3 * (W + 20), h))
    for i in range(3): o.paste(a.crop((0, i * h, W, i * h + h)), (i * (W + 20), 0))
    o.resize((o.width * 2, o.height * 2), 0).save('build/ropes.png'); print(len(bm), len(ow), path.shape)
