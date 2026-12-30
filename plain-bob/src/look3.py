# Design sketch, not part of the build: preview pictures used while choosing how the views look.

"""The solid with corners = places of the bells; columns: ring, ring + opposite, ring + neighbours, all rings"""
import numpy as np, method
from PIL import Image, ImageDraw
q, _ = method.ring('PPPB' * 3); P = np.array([[o.index(b) - 2. for b in (1, 2, 3, 4, 5)] for o in q[:-1]]); at = {tuple(p): i for i, p in enumerate(P)}; H = [0, 2, 4, 3, 1]; j = np.arange(5)
def proj(al, be, th):
    c, s = np.cos(th), np.sin(th); a = c * np.cos(2 * np.pi * j / 5 + al) + s * np.cos(4 * np.pi * j / 5 + be); b = c * np.sin(2 * np.pi * j / 5 + al) + s * np.sin(4 * np.pi * j / 5 + be)
    return 80 + P[:, H] @ a * 15.75, 82 + P[:, H] @ b * 15.75
def glow(x, y):
    d = np.hypot(x - 80, y - 82); return (255, 255, 255) if d < 20 else (170, 255, 102) if d < 38 else (119, 238, 204) if d < 62 else (60, 110, 255)
def swap(r, k):
    p = P[r]; w = np.where(p == k - 2, k - 1, np.where(p == k - 1, k - 2, p)); return at[tuple(w)]
def pic(v, al, be, th, row):
    X, Y = proj(al, be, th); im = Image.new('1', (160, 164)); d = ImageDraw.Draw(im); l = row // 10
    e = lambda a, b: d.line((X[a], Y[a], X[b], Y[b]), fill=1)
    def ring(k):
        for r in range(10): e(k * 10 + r, k * 10 + (r + 1) % 10)
    for r in range(120):
        d.point((X[r], Y[r]), 1)
        if r <= row: d.point([(X[r] + 1, Y[r]), (X[r], Y[r] + 1), (X[r] + 1, Y[r] + 1)], 1)
    ring(l)
    if v == 1: ring(at[tuple(-P[l * 10])] // 10)
    if v == 2:
        for r in range(120):
            for k in range(4):
                if swap(r, k) > r: e(r, swap(r, k))
    if v == 3: [ring(k) for k in range(12)]
    o = Image.new('RGB', (160, 164)); q = o.load(); s = im.load()
    for y in range(164):
        for x in range(160):
            if s[x, y]: q[x, y] = glow(x // 8 * 8 + 4, y // 8 * 8 + 4)
    X2 = [np.hypot(X[r] - X[r + 1], Y[r] - Y[r + 1]) for r in range(119) if r % 10 != 9]
    if v == 0: print('edge mean %.1f max %.1f' % (np.mean(X2), max(X2)), 'visible 0-159', X.min(), X.max())
    return o
S = Image.new('RGB', (1360, 680))
for v in range(4):
    for t in range(2): S.paste(pic(v, .6 + t * .9, 2.1 - t * 1.3, .5 + t * .8, 43 + t * 21).resize((320, 328), 0), (v * 340, t * 340))
S.save('build/w.png')
