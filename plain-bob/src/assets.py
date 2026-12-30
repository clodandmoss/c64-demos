# Sprites and small graphics: 16 swinging bell frames and the bob (build/spr.bin), the title
# letters (title.bin), digits (digits.bin), the swing tables (art.inc) and a preview.

"""Bells, bobs, title and digits: build/spr.bin (32 sprites), title.bin, digits.bin, art.inc, preview art.png"""
import numpy as np
from PIL import Image
import ropes
PAL = ropes.PAL
SS = 8
# bell: draw it at 8x resolution at angle "ang" with the clapper at angle "clap", then reduce to
# 12 x 21 multicolour pixels by majority
def bell(ang, clap):
    """24 x 21 bell hung at the top. 0 none, 1 black, 2 own colour, 3 white. Returns array 21 x 12 and the shift in pixels"""
    dx = int(round(9 * np.sin(ang))); W, H = 24 * SS, 21 * SS
    y, x = np.mgrid[0:H, 0:W] / SS + .5 / SS; x = x - 12 + dx; y = y - 0.5
    u = x * np.cos(ang) - y * np.sin(ang); v = x * np.sin(ang) + y * np.cos(ang)      # along the bell
    t = (v - 2.6) / 13.4
    hw = np.interp(t, [0, .06, .16, .35, .6, .8, .92, 1], [2.2, 4.0, 5.1, 5.7, 6.4, 7.5, 9.0, 10.0])
    body = (t >= 0) & (t <= 1) & (abs(u) < hw); crown = (v < 3.2) & (v >= -.5) & (abs(u) < 1.9)
    c = np.zeros((H, W), int); c[crown] = 2; c[body] = 2
    rel = u / np.maximum(hw, 1)
    c[body & (rel > -.62) & (rel < -.3) & (t > .1) & (t < .86)] = 3
    c[body & (abs(t - .84) < .035)] = 1; c[body & (rel > .72)] = 1
    cx, cy = np.sin(clap) * 16.2, np.cos(clap) * 16.2
    c[((x - cx * 1) ** 2 + (y - cy) ** 2 < 5.5) & ~body] = 2
    o = np.zeros((21, 12), int)
    for r in range(21):
        for q in range(12):
            b = c[r * SS:r * SS + SS, q * 2 * SS:q * 2 * SS + 2 * SS].ravel(); n = np.bincount(b, minlength=4)
            if n[1:].sum() >= len(b) * .45: o[r, q] = 1 + int(np.argmax(n[1:]))
    return o, dx
# bob: a shaded ball
def bob():
    o = np.zeros((21, 12), int)
    for r in range(21):
        for q in range(12):
            x, y = q * 2 + 1 - 12, r + .5 - 16; d = np.hypot(x, y)
            if d < 4.6: o[r, q] = 3 if np.hypot(x + 1.6, y + 1.6) < 1.6 else 2
            elif d < 5.8: o[r, q] = 1
    return o
# pack: 4 pixels of 2 bits per byte, 64 bytes per sprite
def pack(o):
    b = np.zeros(64, np.uint8)
    for r in range(21):
        for k in range(3): b[r * 3 + k] = sum(int(MAP[o[r, k * 4 + i]]) << (6 - 2 * i) for i in range(4))
    return b
MAP = [0, 1, 2, 3]                                                # 01 = $d025 black, 10 = own, 11 = $d026 white
L = {'P': [[(5, 40), (5, 6), (17, 6), (23, 11), (23, 16), (17, 22), (6, 22)]], 'L': [[(6, 6), (6, 40), (23, 40)]], 'A': [[(4, 40), (14, 6), (24, 40)], [(8, 28), (20, 28)]],
     'I': [[(14, 6), (14, 40)]], 'N': [[(5, 40), (5, 6), (23, 40), (23, 6)]], 'B': [[(5, 40), (5, 6), (16, 6), (21, 10), (21, 17), (16, 22), (5, 22)], [(14, 22), (20, 24), (24, 29), (24, 34), (18, 40), (5, 40)]],
     'O': [[(14, 6), (6, 11), (5, 23), (6, 35), (14, 40), (22, 35), (23, 23), (22, 11), (14, 6)]]}
# letter: thick twisted rope along a polyline
def letter(ch):
    own = np.zeros((48, 16), int); R = 4.4
    for line in L[ch]:
        P = []
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            n = int(np.hypot(x1 - x0, y1 - y0) * 3)
            for i in range(n): P.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, (x1 - x0) / n * 3, (y1 - y0) / n * 3))
        P.append((*line[-1], *P[-1][2:])); P = np.array(P); al = np.arange(len(P)) / 3
        for y in range(48):
            for q in range(16):
                d = np.hypot(P[:, 0] + 2 - (q * 2 + 1), P[:, 1] + 1 - (y + .5)); i = int(d.argmin()); h = np.hypot(P[i, 2], P[i, 3])
                if d[i] < R:
                    s = ((q * 2 + 1 - P[i, 0] - 2) * P[i, 3] - (y + .5 - P[i, 1] - 1) * P[i, 2]) / h / R
                    tw = (al[i] + s * 4) % 7; own[y, q] = 2 if abs(s) > .74 or tw < 1.6 else 1
    return own
DIG = ['.11.|1..1|..1.|.1..|1111', '.1..|11..|.1..|.1..|111.', '11..|..1.|.1..|1...|111.', '11..|..1.|.1..|..1.|11..', '1.1.|1.1.|111.|..1.|..1.', '111.|1...|11..|..1.|11..', '.11.|1...|11..|1.1.|.1..', '111.|..1.|.1..|.1..|.1..', '.1..|1.1.|.1..|1.1.|.1..', '.1..|1.1.|.11.|..1.|11..']
DIG[0] = '.1..|1.1.|1.1.|1.1.|.1..'
if __name__ == '__main__':
    # 16 angles from -30 to +30 degrees; swing = damped sine used after each strike
    t = np.arange(16); A = np.radians(30) * (t - 7.5) / 7.5; fr = [bell(a, a * 1.25) for a in A]; spr = [pack(f[0]) for f in fr] + [pack(bob())]
    np.concatenate(spr).tofile('build/spr.bin'); s = np.arange(48); swing = np.clip(np.round(7.5 + 7.5 * np.sin(2 * np.pi * s / 24) * np.exp(-s / 26)), 0, 15).astype(int)
    T = np.zeros((6, 36, 8), np.uint8); word = 'PLAIN BOB'
    for n, c in enumerate(word):
        if c == ' ': continue
        o = letter(c)
        for r in range(6):
            for k in range(4):
                for y in range(8): T[r, n * 4 + k, y] = o[r * 8 + y, k * 4:k * 4 + 4] @ np.array([64, 16, 4, 1])
    T.tofile('build/title.bin')
    D = np.zeros((10, 8), np.uint8)
    for i, g in enumerate(DIG):
        for y, l in enumerate(g.split('|')): D[i, y + 1] = sum((1 << (6 - 2 * x)) for x, z in enumerate(l) if z == '1')
    D.tofile('build/digits.bin')
    hx = lambda v: ','.join('$%02x' % (int(x) & 255) for x in v)
    with open('build/art.inc', 'w') as f:
        f.write('belldx .byte %s\nswing .byte %s\n' % (hx([-g[1] for g in fr]), hx(swing)))
        f.write('titcol .byte %s\n' % hx([0 if c == ' ' else ropes.COL[[0, 1, 2, 3, 4, 0, 1, 2, 3][n]][0] * 16 + ropes.COL[[0, 1, 2, 3, 4, 0, 1, 2, 3][n]][1] for n, c in enumerate(word)]))
        f.write('colpair .byte %s\ncollt .byte %s\n' % (hx([a * 16 + b for a, b in ropes.COL]), hx([a for a, b in ropes.COL])))
    # preview
    im = np.zeros((100, 400, 3), np.uint8)
    for i in range(16):
        c = ropes.COL[i % 6][0]; o = fr[i][0]; x0 = 4 + i * 24
        for r in range(21):
            for q in range(12):
                if o[r, q]: im[4 + r, x0 + q * 2:x0 + q * 2 + 2] = PAL[[0, 0, c, 1][o[r, q]]] if o[r, q] != 1 else (30, 30, 30)
    b = bob()
    for r in range(21):
        for q in range(12):
            if b[r, q]: im[28 + r, 4 + q * 2:6 + q * 2] = PAL[[0, 0, 7, 1][b[r, q]]]
    for n in range(9):
        c = ropes.COL[[0, 1, 2, 3, 4, 0, 1, 2, 3][n]]
        for r in range(6):
            for k in range(4):
                for y in range(8):
                    for q in range(4): im[50 + r * 8 + y, 40 + (n * 4 + k) * 8 + q * 2:42 + (n * 4 + k) * 8 + q * 2] = PAL[[0, c[0], c[1], 11][T[r, n * 4 + k, y] >> (6 - 2 * q) & 3]]
    Image.fromarray(im).resize((1600, 400), 0).save('build/art.png'); print(swing)
