# Design sketch, not part of the build: preview pictures used while choosing how the views look.

"""Previews: the ring of 120 rows, the 120 orders as a solid"""
import numpy as np, method, ropes
from PIL import Image, ImageDraw
q, ch = method.ring('PPPB' * 3); PAL = ropes.PAL
def wreath(R0, dR, w, cy=84, upto=120):
    im = np.zeros((200, 160), int)
    for r in range(upto):
        a, b = q[r] + (6,), q[r + 1] + (6,)
        for p in range(6):
            bell = a[p]; p2 = b.index(bell); st = 8
            for black in (1, 0):
                for s in range(st + 1):
                    u = s / st; e = u * u * (3 - 2 * u); rad = R0 + dR * (p + (p2 - p) * (0.5 * u + 0.5 * e)); an = 2 * np.pi * (r + u) / 120
                    x = 160 + rad * np.sin(an); y = cy - rad * np.cos(an); ww = w + (1.6 if black else 0)
                    if black and s in (0, st): continue
                    X, Y = np.meshgrid(np.arange(160) * 2 + 1, np.arange(200) + .5); m = (X - x) ** 2 + (Y - y) ** 2 <= ww * ww
                    im[m] = 0 if black else ropes.COL[bell - 1][0]
    return np.array(PAL, np.uint8)[im].repeat(2, 1)
def solid(al, be, th, vis):
    P = np.array(q[:-1]) - 3.0; j = np.arange(5); c, s = np.cos(th), np.sin(th)
    a = c * np.cos(2 * np.pi * j / 5 + al) + s * np.cos(4 * np.pi * j / 5 + be); b = c * np.sin(2 * np.pi * j / 5 + al) + s * np.sin(4 * np.pi * j / 5 + be)
    X, Y = P @ a, P @ b; k = 88 / (np.sqrt(10) * np.sqrt(2.5)); im = Image.new('RGB', (320, 200)); d = ImageDraw.Draw(im)
    pt = [(160 + x * k, 84 + y * k) for x, y in zip(X, Y)]
    for i in range(max(0, vis - 5), vis): d.line([pt[i], pt[i + 1]], fill=PAL[14])
    for i, (x, y) in enumerate(pt):
        x, y = int(x), int(y)
        if i <= vis: d.rectangle([x, y, x + 1, y + 1], fill=PAL[1])
        else: d.point([x, y], fill=PAL[14])
    return np.array(im)
A = [wreath(44, 7, 2.6), wreath(40, 8, 3.2), solid(0.1, 0.3, 0.0, 40), solid(.4, 1.0, .5, 60), solid(.9, 2.0, .785, 80), solid(1.4, 2.9, 1.1, 100)]
g = np.concatenate([np.concatenate(A[i:i + 2], 1) for i in (0, 2, 4)], 0); Image.fromarray(g).resize((1280, 1200), 0).save('build/look.png')
