# art.py : draws the sprites with PIL at 8x size and reduces them: bird (4
# multicolour sprites, beak shut and singing), 2 beaks (hires), 9 icons and
# the far bird. Writes build/spr.bin and rec/art.png.
"""The bird, its beak, the things it heard: build/spr.bin, picture rec/art.png"""
import numpy as np
from PIL import Image, ImageDraw
def draw(w, h, f, S=8):                 # supersample: a pixel is set if at least half of its block is
    i = Image.new('P', (w*S, h*S), 0); d = ImageDraw.Draw(i); d.fontmode = '1'; f(d, S); a = np.array(i).reshape(h, S, w, S).transpose(0, 2, 1, 3).reshape(h, w, S*S); return np.array([[np.bincount(c, minlength=4).argmax() if (c > 0).mean() >= .5 else 0 for c in r] for r in a])
# 1 black, 2 grey (own colour), 3 white; body in 24 x 42 wide points, drawn at 48 x 42
def bird(sing):                         # the bird, two poses
    def f(d, S):
        s = lambda *p: [(x*S/2, y*S) for x, y in p]; e = lambda x0, y0, x1, y1, c: d.ellipse((x0*S/2, y0*S, x1*S/2, y1*S), fill=c)
        d.polygon(s((1, 40), (12, 25), (19, 30), (6, 42)), fill=1); d.polygon(s((3, 39), (13, 26), (17, 30)), fill=2)         # tail
        e(9, 13, 37, 36, 2); e(17, 19, 38, 36, 3)                                                                                # body, belly
        u = 1 if sing else 0; e(24, 2-u, 42, 19-u, 2); e(30, 11-u, 41, 20-u, 3); d.polygon(s((26, 14), (38, 14), (37, 25), (22, 24)), fill=2); e(27, 15, 39, 28, 3)
        d.polygon(s((8, 24), (15, 15), (27, 18), (24, 27), (12, 31)), fill=1); d.line(s((13, 27), (24, 23)), fill=3, width=S)   # wing
        e(34, 6-u, 38, 10-u, 1)
        for x in (22, 28): d.line(s((x, 35), (x+1, 41)), fill=1, width=S)
    return draw(24, 42, f)
def mc(a): v = {0: 0, 1: 1, 2: 2, 3: 3}; return bytes(sum(v[int(a[y, x+i])] << (6-2*i) for i in range(4)) for y in range(21) for x in range(0, 12, 4))+b'\0'  # 2 bit multicolour sprite bytes (64)
def hi(rows): return bytes(sum((rows[y][x+i] != '.') << (7-i) for i in range(8)) for y in range(21) for x in (0, 8, 16))+b'\0'  # 1 bit hires sprite bytes (64)
def pic(f): a = draw(24, 21, f); return [''.join('.#'[int(v > 0)] for v in r) for r in a]
S_ = lambda S, *p: [(x*S, y*S) for x, y in p]
beak0 = pic(lambda d, S: d.polygon(S_(S, (0, 8), (10, 10.5), (0, 13)), fill=1)); beak1 = pic(lambda d, S: (d.polygon(S_(S, (0, 7), (11, 3), (2, 11)), fill=1), d.polygon(S_(S, (0, 11), (10, 15), (0, 14.5)), fill=1)))
def phone(d, S): d.rectangle((3*S, 9*S, 21*S, 19*S), fill=1); d.ellipse((8*S, 10*S, 16*S, 18*S), fill=0); d.ellipse((10.5*S, 12.5*S, 13.5*S, 15.5*S), fill=1); d.rectangle((1*S, 3*S, 23*S, 6*S), fill=1); d.rectangle((1*S, 3*S, 6*S, 9*S), fill=1); d.rectangle((18*S, 3*S, 23*S, 9*S), fill=1)
def camera(d, S): d.rectangle((1*S, 6*S, 23*S, 19*S), fill=1); d.rectangle((7*S, 3*S, 14*S, 7*S), fill=1); d.ellipse((7*S, 7.5*S, 17*S, 17.5*S), fill=0); d.ellipse((9*S, 9.5*S, 15*S, 15.5*S), fill=1); d.rectangle((19*S, 8*S, 21*S, 10*S), fill=0)
def clock(d, S): d.ellipse((1*S, 1*S, 9*S, 8*S), fill=1); d.ellipse((15*S, 1*S, 23*S, 8*S), fill=1); d.ellipse((3*S, 3*S, 21*S, 20*S), fill=1); d.ellipse((5*S, 5*S, 19*S, 18*S), fill=0); d.line(S_(S, (12, 12), (12, 7)), fill=1, width=int(1.5*S)); d.line(S_(S, (12, 12), (16, 13)), fill=1, width=int(1.5*S)); d.line(S_(S, (5, 21), (7, 18)), fill=1, width=2*S); d.line(S_(S, (19, 21), (17, 18)), fill=1, width=2*S)
def bell(d, S): d.pieslice((5*S, 2*S, 19*S, 20*S), 180, 360, fill=1); d.rectangle((5*S, 11*S, 19*S, 15*S), fill=1); d.polygon(S_(S, (5, 14), (2, 18), (22, 18), (19, 14)), fill=1); d.ellipse((10*S, 17*S, 14*S, 21*S), fill=1); d.ellipse((10.5*S, 0, 13.5*S, 3*S), fill=1)
def paper(d, S): d.polygon(S_(S, (4, 3), (10, 1), (14, 4), (20, 3), (22, 9), (19, 13), (21, 18), (13, 20), (8, 18), (3, 19), (1, 12), (4, 9)), fill=1); [d.line(S_(S, *l), fill=0, width=S) for l in (((6, 6), (11, 9), (9, 14)), ((11, 9), (17, 7)), ((14, 12), (17, 17)), ((5, 14), (9, 14)))]
def chime(d, S): d.rectangle((2*S, 2*S, 22*S, 4*S), fill=1); [d.rectangle(((3+5*i)*S, 5*S, (5+5*i)*S, (19-3*i)*S), fill=1) for i in range(4)]
def speak(d, S): d.polygon(S_(S, (1, 7), (6, 7), (12, 2), (12, 19), (6, 14), (1, 14)), fill=1); [d.arc((c*S, (10.5-r)*S, (c+r)*S, (10.5+r)*S), -60, 60, fill=1, width=int(1.6*S)) for c, r in ((11, 5), (12, 9))]
def drop(d, S): d.ellipse((6*S, 9*S, 18*S, 21*S), fill=1); d.polygon(S_(S, (12, 0), (17.5, 13), (6.5, 13)), fill=1); d.ellipse((8*S, 13*S, 11*S, 17*S), fill=0)
def note(d, S): d.ellipse((2*S, 14*S, 9*S, 20*S), fill=1); d.ellipse((13*S, 12*S, 20*S, 18*S), fill=1); d.rectangle((7.2*S, 4*S, 9*S, 17*S), fill=1); d.rectangle((18.2*S, 2*S, 20*S, 15*S), fill=1); d.polygon(S_(S, (7.2, 3), (20, 1), (20, 5), (7.2, 7)), fill=1)
def far_(d, S): d.ellipse((6*S, 6*S, 18*S, 13.5*S), fill=1); d.ellipse((3*S, 3*S, 10*S, 10*S), fill=1); d.polygon(S_(S, (0, 6.5), (4, 5), (4, 8)), fill=1); d.polygon(S_(S, (14, 7), (23, 12), (21, 14), (13, 13)), fill=1)
ICON = [speak, phone, camera, clock, bell, drop, paper, chime, note]  # order = icon numbers used in song.py
B = [bird(0), bird(1)]; o = b''.join(mc(b[y:y+21, x:x+12]) for b in B for y in (0, 21) for x in (0, 12))+hi(beak0)+hi(beak1)+b''.join(hi(pic(f)) for f in ICON+[far_])
if __name__ == '__main__':
    open('build/spr.bin', 'wb').write(o); print(len(o)//64, 'sprites'); p = Image.new('RGB', (900, 300), (40, 40, 90)); c = {1: (0, 0, 0), 2: (120, 120, 120), 3: (240, 240, 240)}
    for i, b in enumerate(B):
        for y in range(42):
            for x in range(24):
                if b[y, x]: p.paste(c[int(b[y, x])], (i*220+x*8, 20+y*4, i*220+x*8+8, 24+y*4))
        for y, r in enumerate((beak0, beak1)[i]):
            for x, v in enumerate(r):
                if v != '.': p.paste((230, 170, 60), (i*220+(41+x)*4, 20+y*4, i*220+(41+x)*4+4, 24+y*4))
    for i, f in enumerate(ICON+[far_]):
        for y, r in enumerate(pic(f)):
            for x, v in enumerate(r):
                if v != '.': p.paste((250, 240, 150), (450+i % 5*85+x*3, 20+i//5*90+y*3, 453+i % 5*85+x*3, 23+i//5*90+y*3))
    p.save('rec/art.png')
