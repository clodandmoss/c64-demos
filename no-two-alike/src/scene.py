# ============================================================================
# scene.py : paints the village with PIL and converts it to C64 hires: 8000
# bytes bitmap + 1000 colour bytes (build/scene.bin; tabs.py splits it). Also
# build/hex.inc (which columns the crystal covers per row, used by melt),
# build/win.inc (screen addresses of the lit windows) and build/scene.png.
# ============================================================================
"""The village: hires bitmap and colours. Crystal area = columns 8 to 31, rows 0 to 20, black. build/scene.bin (8000 bitmap, 1000 colours), build/scene.png"""
import numpy as np
from PIL import Image, ImageDraw
PAL = [(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]  # the 16 C64 colours as RGB
rng = np.random.default_rng(24)         # fixed seed: the same picture every build
im = Image.new('P', (320, 200), 0); d = ImageDraw.Draw(im)
im.putpalette([v for c in PAL for v in c]); W, LB, BL, DG, YE, CY, GR, BR = 1, 14, 6, 11, 7, 3, 12, 9
def ground(x): return 180 + 2.2*np.sin(x/31) + 1.6*np.sin(x/13+1)  # palette indices by name
# terrain lines
def hill(x): return 166 - 9*np.sin(x/47+.6) - 5*np.sin(x/21+2) - 14*np.exp(-((x-292)/42)**2) - 10*np.exp(-((x-20)/40)**2)
for x in range(320):
    if 100 <= x < 224: d.line((x, min(max(hill(x), 169), 174), x, 199), fill=BL)
def tree(x, y, h, w):
    """Fir: only the snow on its branches shows"""
# firs: only the snow on the branches is drawn (white dots, dithered)
    n = max(4, h//6)
    for k in range(h):
        t = k/h; s = (t*n) % 1; e = (t*.8+.25*s*(t+.2)+.05)*w
        for i in range(int(-e), int(e)+1):
            if s > .45 or (i+k) % 3 == 0:
                if not (s > .45 and (i*3+k*5) % 7 == 0) and rng.random() < (.95 if s > .45 else .4): d.point((x+i, y-h+k), fill=W)
    d.line((x, y-h-1, x, y-h+2), fill=W)  # WIN collects the window cells so they can be switched off one by one
WIN = []
def house(x, y, w, h, roof, wins, ch=None):
    d.rectangle((x, y-h, x+w-1, y+8), fill=0)
    d.polygon([(x-3, y-h), (x+w+2, y-h), (x+w-1-roof//2, y-h-roof), (x+roof//2, y-h-roof)], fill=W)  # window: a yellow 6x6 pane with a cross, aligned to a character cell
    if ch: d.rectangle((x+ch, y-h-roof-5, x+ch+3, y-h-roof+2), fill=0); d.line((x+ch-1, y-h-roof-6, x+ch+4, y-h-roof-6), fill=W)
    for cx, cy in wins:                      # windows sit in character cells of their own
        X, Yy = cx*8, cy*8; d.rectangle((X+1, Yy+1, X+6, Yy+6), fill=YE); d.line((X+3, Yy+1, X+3, Yy+6), fill=0); d.line((X+1, Yy+3, X+6, Yy+3), fill=0); WIN.append((cx, cy))
for x, h, w in ((5,30,6),(14,22,5),(262,34,7),(313,42,8),(305,24,5),(221,14,4),(103,13,4)): tree(x, ground(x)+1, h, w)
# church
# church tower, moon (white disc with a black disc on top), houses
for k in range(37):
    e = k*10/36
    for i in range(int(-e), int(e)+1):
        if i < -e+2 or (i+k) % 2 == 0: d.point((28+i, 92+k), fill=W)
d.line((28,83,28,92), fill=W); d.line((26,86,30,86), fill=W); d.line((18,129,37,129), fill=W)
d.line((20,130,20,180), fill=GR); d.polygon([(38,153),(70,153),(65,141),(38,141)], fill=W)
d.ellipse((276,14,296,34), fill=W); d.ellipse((271,11,290,30), fill=0)
def arch(cx, cy): X, Yy = cx*8, cy*8; d.rectangle((X+2,Yy+2,X+5,Yy+7), fill=YE); d.line((X+3,Yy+1,X+4,Yy+1), fill=YE); WIN.append((cx,cy))
arch(3,18); arch(5,21); arch(6,21); arch(7,21)
house(70, 180, 29, 14, 9, [(9,21),(11,21)], 5); house(230, 180, 26, 14, 9, [(29,21),(30,21)], 18); house(272, 178, 30, 19, 11, [(35,20),(36,20),(35,21)], 5)
for x in range(320): d.line((x, ground(x), x, 199), fill=W)
# stars in white-ish greys
for x, y in ((3,8),(22,30),(47,12),(58,44),(12,62),(36,70),(6,98),(54,92),(262,18),(281,40),(299,10),(316,54),(270,74),(306,86),(288,100),(312,108),(17,16),(50,60),(294,66),(268,8),(75,16),(84,12),(238,9),(80,130),(246,34),(246,140)): im.putpixel((x,y), 12 if (x*y)%3 else 15)
# convert to hires: per 8x8 cell the two most used colours; white is forced in
# if present; each pixel gets the nearer of the two
a = np.array(im).reshape(25, 8, 40, 8).transpose(0, 2, 1, 3)
bit = np.zeros((25, 40, 8), np.uint8); col = np.zeros((25, 40), np.uint8); out = np.zeros_like(a)
for r in range(25):
    for c in range(40):
        v, n = np.unique(a[r, c], return_counts=True); o = sorted(v, key=lambda k: -n[list(v).index(k)])[:2]
        if len(v) > 2 and 1 in v and 1 not in o: o[1] = 1
        if len(o) == 1: f, b = (o[0], 0) if o[0] else (12, 0)
        else: f, b = (o[0], o[1]) if o[1] == 0 or o[0] == 1 else (o[1], o[0])  # f = colour of set pixels, b = colour of clear pixels
        if len(o) == 1 and o[0]: m = np.ones((8, 8), bool)
        else:
            P = np.array(PAL, float); m = ((P[a[r,c]]-P[f])**2).sum(-1) < ((P[a[r,c]]-P[b])**2).sum(-1)
        bit[r, c] = np.packbits(m, 1)[:, 0]; col[r, c] = f << 4 | b; out[r, c] = np.where(m, f, b)
if __name__ == '__main__':
# check: mark every cell the 12-fold crystal can touch and require it to be
# black in the picture
    Y = [round(1.732*k) for k in range(48)]; hit = np.zeros((25, 40), bool)
    for q in range(48):
        for r in range(0, min(q, 47-q)+1):
            for x, y in ((2*q+r, Y[r]), (q-r, Y[q+r]), (q+2*r, Y[q])):
                for a_ in (x-1, x, -x, -1-x):
                    for b_ in (y-1, y, -y, -1-y): hit[(84+b_)//8, (160+a_)//8] = 1
    bad = [(int(r), int(c)) for r, c in zip(*np.nonzero(hit)) if out[r, c].any()]; assert not bad, bad
    lo = [int(np.nonzero(h)[0].min()) if h.any() else 40 for h in hit]; hi = [int(np.nonzero(h)[0].max()) if h.any() else 0 for h in hit]  # first and last crystal column of each row
    print('crystal rows', [(a_, b_) for a_, b_ in zip(lo, hi)][:21])
    open('build/hex.inc', 'w').write('hexlo   .byte %s\nhexhi   .byte %s\n' % (','.join(map(str, lo[:21])), ','.join(map(str, hi[:21]))))
    open('build/scene.bin', 'wb').write(bit.tobytes() + col.tobytes())
    open('build/win.inc', 'w').write('nwin = %d\nwinl    .byte %s\nwinh    .byte %s\n' % (len(WIN), ','.join('<$0400+%d' % (y*40+x) for x, y in WIN), ','.join('>$0400+%d' % (y*40+x) for x, y in WIN)))  # screen address of each window's colour byte
    q = Image.fromarray(np.array(PAL, np.uint8)[out.transpose(0, 2, 1, 3).reshape(200, 320)]); q.resize((960, 600), 0).save('build/scene.png'); print('windows', len(WIN))
