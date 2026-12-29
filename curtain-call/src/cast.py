# ============================================================================
# cast.py : the singers as 12x21 multicolour sprite art (MOSS, CLOD, BAKER,
# SKULL), 5 hires mouth shapes for each, and the sun. Writes build/cast.bin
# (26 sprites) and a preview rec/cast.png.
# Art letters: . transparent, k black ($d025), o own colour, w white ($d026)
# ============================================================================
"""The cast: four singers, each a big multicolour sprite with a mouth on top. o own colour, k black, w light. build/cast.bin, build/cast.inc, rec/cast.png"""
import numpy as np
from PIL import Image
MOSS = """
............
.o.......o..
.oo.....oo..
.owo...owo..
.ooooooooo..
.ooooooooo..
.owwoooowwo.
.owkooookwo.
.ooookkoooo.
kkoookkoookk
.oooooooooo.
.oooooooooo.
..oooooooo..
..oowwwwoo..
.ooowwwwooo.
.ooowwwwooo.
.ooowwwwooo.
.oooowwoooo.
.ooo.oo.ooo.
.www....www.
............"""
CLOD = """
............
............
............
............
.oooooooooo.
.oooooooooo.
.oookooookoo
.oookooookoo
ooookooookoo
oooooooooooo
oooooooooooo
.ooooooooooo
.oooooooooo.
.oooooooooo.
.oooooooooo.
.oooooooooo.
.oooooooooo.
.oo.oo.oo.oo
.oo.oo.oo.oo
.oo.oo.oo.oo
............"""
BAKER = """
...wwwwww...
..wwwwwwww..
.wwwwwwwwww.
.wwwwwwwwww.
..wwwwwwww..
..wwwwwwww..
..oooooooo..
..okooooko..
..oooooooo..
.okkkookkko.
..oooooooo..
..oooooooo..
...oooooo...
..wwwkkwww..
.wwwwwwwwww.
.wwwwkkwwww.
.wwwwwwwwww.
.ooowkkwooo.
...wwwwww...
...kk..kk...
...kk..kk..."""
SKULL = """
............
...oooooo...
..oooooooo..
.oooooooooo.
.oooooooooo.
.okkkookkko.
.okwkookwko.
.okkkookkko.
.ooookkoooo.
..oooooooo..
..oooooooo..
..oooooooo..
...oooooo...
....kkkk....
..kkkkkkkk..
.kkkwkkwkkk.
.kkkkwwkkkk.
.kkkkkkkkkk.
.ookkkkkkoo.
...kk..kk...
...kk..kk..."""
CAST = [('moss', MOSS, 12), ('clod', CLOD, 8), ('baker', BAKER, 10), ('skull', SKULL, 15)]  # name, art, sprite colour
# mouth shapes on the pixels of a hires sprite, two wide = one multicolour pixel; middle column and row differ per singer  # mouth shapes 0 shut .. 4 round
MOUTH = [["######"], [".########.", "##########"], [".######.", "########", "########", ".######."], [".########.", "##########", "##########", "##########", ".########."], ["..####..", ".######.", ".######.", "..####.."]]
AT = {'moss': (12, 11), 'clod': (13, 11), 'baker': (12, 10), 'skull': (12, 10)}  # column, row of each singer's mouth
def rows(a): r = [x.ljust(12, '.') for x in a.strip('\n').split('\n')]; assert len(r) == 21 and all(len(x) == 12 for x in r), (len(r), [len(x) for x in r]); return r
# bodies first (4 sprites), 2 bits per pixel
B = b''
for n, a, c in CAST:
    for r in rows(a):
        v = 0
        for x in r: v = v << 2 | {'.': 0, 'k': 1, 'o': 2, 'w': 3}[x]
        B += v.to_bytes(3, 'big')
    B += b'\0'
# then 4 x 5 mouth sprites
def mouth(n, k):
    g = np.zeros((21, 24), bool); cx, y = AT[n]
    for j, r in enumerate(MOUTH[k]):
        for i, q in enumerate(r):
            if q == '#': g[y+j, cx-len(r)//2+i] = 1
    return g
for n, a, c in CAST:
    for k in range(5): B += np.packbits(mouth(n, k), 1).tobytes()+b'\0'
# the sun                               # sun, then a second copy: the program reveals it row by row
y, x = np.mgrid[0:21, 0:24]; B += np.packbits(((x-11.5)**2/1.0+(y-10.5)**2 <= 10.4**2), 1).tobytes()+b'\0'; B += B[-64:]
open('build/cast.bin', 'wb').write(B); print(len(B)//64, 'sprites')
# preview picture only
PAL = [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141), (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120), (148, 224, 137), (120, 105, 196), (159, 159, 159)]
im = Image.new('RGB', (5*220, 4*150), PAL[14]); px = im.load()
for i, (n, a, c) in enumerate(CAST):
    for k in range(5):
        m = mouth(n, k); R = rows(a)
        for yy in range(21):
            for xx in range(24):
                q = R[yy][xx//2]; col = {'.': None, 'k': 0, 'o': c, 'w': 1}[q]
                if m[yy, xx]: col = 2 if k and 0 else 0
                if col is not None:
                    for s in range(36): px[20+k*220+xx*6+s % 6, 12+i*150+yy*6+s//6] = PAL[col]
im.save('rec/cast.png')
