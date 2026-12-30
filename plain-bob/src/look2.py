# Design sketch, not part of the build: preview pictures used while choosing how the views look.

import numpy as np, method, ropes
from PIL import Image, ImageDraw
q, ch = method.ring('PPPB' * 3); PAL = ropes.PAL; HUNT = [0, 2, 4, 3, 1]          # places in the order in which a hunting bell meets them, two rows a step
def rose(R0, R1, upto=120, cy=84, colour=False, wide=1):
    im = np.zeros((200, 320, 3), np.uint8); I = Image.fromarray(im); d = ImageDraw.Draw(I)
    for bell in (5, 4, 3, 2, 1):
        pts = []
        for r in range(upto):
            p, p2 = q[r].index(bell), q[r + 1].index(bell)
            prev = q[r - 1].index(bell) if r else p; nx = q[r + 2].index(bell) if r < 118 else p2
            m0, m1 = (p2 - prev) / 2, (nx - p) / 2
            for s in range(4):
                u = s / 4; v = (2 * u**3 - 3 * u**2 + 1) * p + (u**3 - 2 * u**2 + u) * m0 + (-2 * u**3 + 3 * u**2) * p2 + (u**3 - u**2) * m1
                R = R0 + (R1 - R0) * v / 4; an = 2 * np.pi * (r + u) / 120; pts.append((160 + R * np.sin(an), cy - R * np.cos(an)))
        d.line(pts, fill=PAL[ropes.COL[bell - 1][0]] if colour else PAL[1] if bell == 1 else PAL[14] if bell == 5 else PAL[6], width=2 if bell == 1 and wide else 1)
    return np.array(I)
def solid(al, be, th, vis, every=False, cy=84):
    P = np.array(q[:-1]) - 3.0; j = np.arange(5); c, s = np.cos(th), np.sin(th); P = P[:, HUNT]
    a = c * np.cos(2 * np.pi * j / 5 + al) + s * np.cos(4 * np.pi * j / 5 + be); b = c * np.sin(2 * np.pi * j / 5 + al) + s * np.sin(4 * np.pi * j / 5 + be)
    X, Y = P @ a, P @ b; k = 82 / (np.sqrt(10) * np.sqrt(2.5)); im = Image.new('RGB', (320, 200)); d = ImageDraw.Draw(im); pt = [(160 + x * k, cy + y * k) for x, y in zip(X, Y)]
    L = vis // 10
    for l in range(12):
        if every or l in (L,): d.line(pt[l * 10:l * 10 + 10] + [pt[l * 10]], fill=PAL[14] if l == L else PAL[6])
    for i, (x, y) in enumerate(pt):
        x, y = int(x), int(y)
        if i // 10 == L: d.rectangle([x, y, x + 2, y + 2], fill=PAL[1])
        elif i <= vis: d.rectangle([x, y, x + 1, y + 1], fill=PAL[3])
        else: d.point([x, y], fill=PAL[14])
    return np.array(im)
if __name__ == '__main__':
    A = [rose(20, 82), rose(30, 82, 90, colour=True), solid(0.1, 0.3, 0.0, 45), solid(0.1, .3, 0, 45, True), solid(.4, 1.0, .4, 55, True), solid(.9, 2.0, .785, 65), solid(1.4, 2.9, 1.1, 75, True), solid(1.4, 2.9, 1.57, 75, True)]
    g = np.concatenate([np.concatenate(A[i:i + 2], 1) for i in (0, 2, 4, 6)], 0); Image.fromarray(g).resize((1280, 1600), 0).save('build/look2.png')
