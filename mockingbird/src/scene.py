# ============================================================================
# scene.py : the window view. Draws wire, pole and roofs, then decides for
# each of the 1000 character cells a "kind" and, for 8 sky stages, the colour
# byte of every row and kind. Writes build/scene.bin (bitmap 8000 + kinds
# 1000), build/sky.inc, build/stars.inc and rec/scene.png.
# ============================================================================
"""Bitmap, kinds of cells and colours of the sky: build/scene.bin (8000 bitmap, 1000 kinds), build/sky.inc, picture rec/scene.png"""
import numpy as np, random
from PIL import Image, ImageDraw
W, H = 320, 200; r = random.Random(11); i = Image.new('1', (W, H), 0); d = ImageDraw.Draw(i)  # fixed seed
WY = 119                                               # the wire
for y in (WY, ): d.line((0, y, 319, y), fill=1)
d.rectangle((252, 92, 256, 167), fill=1); d.rectangle((238, 100, 270, 102), fill=1); d.rectangle((238, 96, 240, 100), fill=1); d.rectangle((268, 96, 270, 100), fill=1); d.rectangle((243, WY-3, 265, WY-1), fill=1)
x = 0; lit = set()
# random roofs with windows
while x < 40:                                           # roofs, with windows
    w = r.randrange(3, 7); top = r.randrange(134, 154)//2*2; x1 = min(40, x+w); d.rectangle((x*8, top, x1*8-1, 167), fill=1)
    k = r.random()
    if k < .3: d.polygon(((x*8, top), (x1*8-1, top), ((x+x1)*4, top-9)), fill=1)
    elif k < .55: d.rectangle((x*8+4, top-6, x*8+8, top), fill=1)
    elif k < .7: d.line((x*8+10, top-12, x*8+10, top), fill=1)
    for cx in range(x, x1):
        for cy in range((top+9)//8, 21):
            if r.random() < .62: d.rectangle((cx*8+2, cy*8+2, cx*8+5, cy*8+5), fill=0); lit.add((cx, cy)) if r.random() < .3 else None
    x = x1
SKY = [[0, 0, 0, 0, 6, 6, 6, 6], [0, 0, 0, 6, 6, 6, 6, 4], [0, 0, 6, 6, 6, 4, 4, 10], [0, 6, 6, 6, 4, 4, 10, 10], [6, 6, 6, 14, 4, 10, 10, 7], [6, 6, 14, 14, 14, 10, 7, 7], [6, 14, 14, 14, 3, 13, 7, 1], [14, 14, 14, 3, 3, 3, 13, 7]]  # 8 stages x 8 horizontal bands of 3 rows
SKY0 = lambda cy: SKY[0][cy//3] == SKY[0][cy//3+1]
A = np.array(i).astype(int); kind = np.zeros((25, 40), int); B = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])  # 4x4 Bayer matrix for the gradient between two bands
for cy in range(25):
    for cx in range(40):
        c = A[cy*8:cy*8+8, cx*8:cx*8+8]
        if cy >= 21: kind[cy, cx] = 5; c[:] = 0  # text rows
        elif c.any(): kind[cy, cx] = 4 if (cx, cy) in lit else 3 if cy*8 >= 144 and c.mean() > .6 and not c.all() else 1  # drawn cell: 1 silhouette, 3 solid roof, 4 lit window
        elif cy < 11 and SKY0(cy) and r.random() < .09: kind[cy, cx] = 2; c[r.randrange(1, 7), r.randrange(1, 7)] = 1  # sometimes a star
        else:
            t = (cy % 3+.5)/3*16
            c[:] = [[B[(cy*8+y) % 4, (cx*8+x_) % 4] < t for x_ in range(8)] for y in range(8)]  # dithered sky: the bits mix the colour of this band with the next
STAR = [1, 1, 15, 12, None, None, None, None]; LAMP = [7, 7, 7, 7, 7, 11, 11, 11]  # star and window colour per stage
# colour byte (set pixels high nibble, clear low) for kind k, row, stage
def cell(k, cy, s):
    b, q = cy//3, cy % 3; c = SKY[s]
    if k == 5: return 0x10
    lo, up = c[b], c[b+1]; n = lo if q < 1 else up if q > 1 else lo
    return up << 4 | lo if k == 0 else n if k == 1 else (STAR[s] if STAR[s] is not None else n) << 4 | n if k == 2 else 11 if k == 3 else LAMP[s]
if __name__ == '__main__':
    bm = bytes(int(''.join(map(str, A[cy*8+y, cx*8:cx*8+8])), 2) for cy in range(25) for cx in range(40) for y in range(8)); open('build/scene.bin', 'wb').write(bm+bytes(kind.ravel().astype('u1').tolist()))
    stars = []                                          # a star goes when its row begins to change: stage, cell, byte with the dot, dot
# stars: stage at which each fades, position, dot, and a replacement cell
    for cy in range(21):
        for cx in range(40):
            if kind[cy, cx] == 2: st = next(s for s in range(9) if s > 3 or SKY[s][cy//3] != SKY[s][cy//3+1]); y = int(A[cy*8:cy*8+8, cx*8:cx*8+8].any(1).argmax()); stars.append((st, cy*40+cx, y, int(''.join(map(str, A[cy*8+y, cx*8:cx*8+8])), 2), next(q for q in range(840) if kind[q//40, q % 40] == 0 and q//40 == cy)))
    inc = 'NSTAR = %d\n' % len(stars)+''.join('%s\n        .byte %s\n' % (n, ','.join(map(str, v))) for n, v in (('sst', [a[0] for a in stars]), ('skl', [a[1] & 255 for a in stars]), ('skh', [a[1] >> 8 for a in stars]), ('sbl', [a[1]*8 & 255 for a in stars]), ('sbh', [a[1]*8 >> 8 for a in stars]), ('sy', [a[2] for a in stars]), ('sdot', [a[3] for a in stars]), ('snl', [a[4]*8 & 255 for a in stars]), ('snh', [a[4]*8 >> 8 for a in stars]))); open('build/stars.inc', 'w').write(inc); print(len(stars), 'stars')
    # for each stage and row the byte of the six kinds  # sky table: 8 stages x 5 kinds x 21 rows, padded to 128 per stage
    t = [[cell(k, cy, s) for cy in range(25) if cy < 21] for s in range(8) for k in range(5)]; open('build/sky.inc', 'w').write('WY = %d\nskyt\n' % WY+''.join('        .byte '+','.join(map(str, l))+'\n'+('        .fill 23,0\n' if i % 5 == 4 else '') for i, l in enumerate(t)))
    PAL = [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141), (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120), (148, 224, 137), (120, 105, 196), (159, 159, 159)]
    o = Image.new('RGB', (W*4, H*2))
    for s in range(8):
        p = np.zeros((H, W, 3), 'u1')
        for cy in range(25):
            for cx in range(40): v = cell(kind[cy, cx], cy, s); p[cy*8:cy*8+8, cx*8:cx*8+8] = np.array(PAL, 'u1')[np.where(A[cy*8:cy*8+8, cx*8:cx*8+8], v >> 4, v & 15)]
        o.paste(Image.fromarray(p), (s % 4*W, s//4*H))
    o.save('rec/scene.png')
