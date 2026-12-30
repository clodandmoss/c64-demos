# Design sketch, not part of the build: preview pictures used while choosing how the views look.

"""Lead being rung = line, other leads = pearls; three amounts of pearls, two moments"""
import look3 as L, numpy as np
from PIL import Image, ImageDraw
def pic(n, al, be, th, row, rings, thick):
    X, Y = (np.floor(v).astype(int) for v in L.proj(al, be, th)); im = Image.new('1', (160, 164)); d = ImageDraw.Draw(im); l = row // 10
    for r in range(120):
        d.point((X[r], Y[r]), 1)
        if r <= row: d.point([(X[r] + 1, Y[r])], 1)
    for k in rings:
        for r in range(10):
            a, b = k * 10 + r, k * 10 + (r + 1) % 10
            if k == l:
                d.line((X[a], Y[a], X[b], Y[b]), fill=1)
                if thick: d.line((X[a] + 1, Y[a], X[b] + 1, Y[b]), fill=1)
            else:
                for i in range(1, n): d.point((X[a] + (X[b] - X[a]) * i // n, Y[a] + (Y[b] - Y[a]) * i // n), 1)
    o = Image.new('RGB', (160, 164)); q = o.load(); s = im.load()
    for y in range(164):
        for x in range(160):
            if s[x, y]: q[x, y] = L.glow(x // 8 * 8 + 4, y // 8 * 8 + 4)
    return o
S = Image.new('RGB', (1360, 680))
for c, (n, rings, th) in enumerate([(4, range(12), 0), (4, range(12), 1), (8, range(12), 1), (4, range(6), 1)]):
    for t in range(2): S.paste(pic(n, .6 + t * .9, 2.1 - t * 1.3, .5 + t * .8, 53, rings, th).resize((320, 328), 0), (c * 340, t * 340))
S.save('build/w4.png')
