"""city.py OUT: night city, 160x200, black and dark towers, sky and some windows are the background colour that changes per line"""
# Part 1 picture: a random (seeded) night city in multicolour. Writes city.bin (bitmap), city.scr
# (screen colours), city.col (colour RAM). Colour BG (16) stays "background", whose real colour is
# changed on every raster line by the frame code.
import sys, random, numpy as np
from PIL import Image
random.seed(2049); W, H, HZ = 160, 200, 148; BG = 16
p = np.full((H, W), BG)
# one tower with antenna and windows
def tower(x, w, top, col, win, dens, base=HZ, holes=.0, roof=True):
    p[top:base, max(0, x):x+w] = col
    if roof:
        a = x+random.randrange(1, max(2, w-1)); p[top-random.randrange(4, 14):top, a:a+1] = col
        b = x+random.randrange(0, max(1, w-4)); p[top-3:top, b:b+4] = col
    for y in range(top+3, base-3, 4):
        for c in range(x+1, x+w-1, 2):
            if 0 <= c < W and random.random() < dens: p[y:y+2, c] = BG if random.random() < holes else random.choice(win)
x = -4
while x < W: w = random.randrange(7, 15); tower(x, w, random.randrange(72, 112), 11, [12, 6], .30); x += w-1
x = -6
while x < W: w = random.randrange(10, 20); tower(x, w, random.randrange(88, 130), 6, [14, 4, 3], .32, holes=.3); x += w+random.randrange(0, 5)
for x, w, t in ((-3, 26, 30), (20, 17, 74), (118, 17, 62), (133, 30, 18), (52, 12, 108), (92, 14, 100)): tower(x, w, t, 0, [7, 10, 3, 8], .38, holes=.55)
def glyph(x, y, c, n):
    """Sign of strokes, no real letters"""
    for k in range(n):
        r = random.Random(x*7+k*13); q = np.zeros((9, 6), bool)
        for _ in range(3):
            if r.random() < .5: q[r.randrange(9)//2*2, :] = 1
            else: q[:, r.randrange(3)*2] = 1
        p[y+k*12:y+k*12+9, x:x+6][q] = c
def sign(x, y, c, d, n): p[y-3:y+n*12, x-2:x+8] = 0; p[y-3:y+n*12, x-2] = d; p[y-3:y+n*12, x+7] = d; p[y-3, x-2:x+8] = d; p[y+n*12, x-2:x+8] = d; glyph(x, y, c, n)
sign(10, 42, 4, 4, 5); sign(124, 72, 3, 3, 4); sign(144, 34, 10, 10, 6); sign(26, 86, 13, 13, 3)
p[HZ:HZ+2, :] = 0
# the reflection in the wet street
for y in range(HZ+2, H):                       # wet street: the city upside down, half as high, broken up by the dark
    s = HZ-1-int((y-HZ-2)*2.1); r = p[max(0, s)].copy(); d = (y-HZ)/(H-HZ)
    for c in range(W):
        if r[c] in (11, 6) or (r[c] == 0): r[c] = 0 if (c+y) % 2 or r[c] == 0 else r[c]
        if r[c] != BG and random.random() < d*.35: r[c] = 0
    p[y] = r
# reduce each 4x8 cell to background + 3 colours (C64 multicolour limit)
# cells: background colour and three more
bm, sc, cr = bytearray(8000), bytearray(1000), bytearray(1000); bad = 0
near = {12: 11, 14: 6, 4: 6, 10: 4, 8: 10, 7: 8, 13: 3, 3: 14, 11: 0, 6: 0}
for cy in range(25):
    for cx in range(40):
        b = p[cy*8:cy*8+8, cx*4:cx*4+4]
        while True:
            u = [int(c) for c in np.unique(b) if c != BG]
            if len(u) <= 3: break
            c = min((c for c in u if c in near), key=lambda c: (b == c).sum()); b[b == c] = near[c]; bad += 1
        # bit pairs: 00 = $d021 (per line sky), 01 = screen high nibble, 10 = screen low, 11 = colour RAM.
        # The VIC treats 00 and 01 as background for sprite priority: far towers use 01, so the cars pass
        # in front of them and behind the near ones.
        m, slot = {BG: 0}, [2, 3]                      # pair 01 lies behind sprites: for the far towers
        for c in [c for c in u if c not in (11, 6)]: m[c] = slot.pop(0) if slot else 1
        for c in [c for c in u if c in (11, 6)]: m[c] = 1 if 1 not in m.values() else slot.pop(0)
        v = {k: c for c, k in m.items()}; i = cy*40+cx; sc[i] = v.get(1, 0) << 4 | v.get(2, 0); cr[i] = v.get(3, 0)
        for r in range(8): bm[i*8+r] = sum(m[int(b[r, k])] << (6-2*k) for k in range(4))
d = sys.argv[1]; open(d+'/city.bin', 'wb').write(bm); open(d+'/city.scr', 'wb').write(sc); open(d+'/city.col', 'wb').write(cr)
PAL = [(0,0,0),(255,255,255),(129,51,56),(117,206,200),(142,60,151),(86,172,77),(46,44,155),(237,241,113),(142,80,41),(85,56,0),(196,108,113),(74,74,74),(123,123,123),(169,255,159),(112,109,235),(178,178,178)]
im = np.array([PAL[c] if c < 16 else (150, 30, 90) for c in p.flat], 'u1').reshape(H, W, 3); Image.fromarray(im.repeat(2, 1)).save(d+'/city.png'); print('colours moved in', bad, 'cells')
