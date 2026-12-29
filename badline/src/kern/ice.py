"""ice.py OUT: the hidden picture, 320x200, one bit: a skull wired into the net, and two lines of text"""
# (Part 3 picture, the one the program "cannot see": 1 bit, written as a C64 bitmap, cell order.)
import sys, math, random
from PIL import Image, ImageDraw
d = sys.argv[1]; random.seed(8580); im = Image.new('1', (320, 200)); g = ImageDraw.Draw(im); font = open(d+'/chargen', 'rb').read()
def text(x, y, s, sc=1):
    for i, c in enumerate(s):
        k = ord(c)-64 if 'A' <= c <= 'Z' else ord(c)
        for r in range(8):
            for b in range(8):
                if font[k*8+r] >> (7-b) & 1: g.rectangle((x+(i*8+b)*sc, y+r*sc, x+(i*8+b)*sc+sc-1, y+r*sc+sc-1), 1)
cx, cy = 160, 78
# wires, then the skull and its details, then two lines of text
for n in range(26):                                     # wires on the grid of the cells, 45 degrees or straight
    side = n & 1; y0 = 12+(n//2)*12; x = 4 if side == 0 else 315; tx = cx-58 if side == 0 else cx+58; ty = cy-30+(n//2)*7; s = 1 if side == 0 else -1
    x1 = tx-s*(abs(ty-y0)+random.randrange(4, 26)); g.line((x, y0, x1, y0), 1, 2); g.line((x1, y0, x1+s*abs(ty-y0), ty), 1, 2); g.line((x1+s*abs(ty-y0), ty, tx+s*10, ty), 1, 2)
    e = x+s*random.randrange(0, 40); g.ellipse((e-3, y0-3, e+3, y0+3), 1)
g.ellipse((cx-60, cy-68, cx+60, cy+36), 0); g.rectangle((cx-36, cy+16, cx+36, cy+78), 0)
g.ellipse((cx-54, cy-62, cx+54, cy+30), 1); g.polygon([(cx-46, cy+4), (cx+46, cy+4), (cx+32, cy+42), (cx-32, cy+42)], 1); g.rectangle((cx-30, cy+38, cx+30, cy+68), 1)
for s in (-1, 1):
    g.ellipse((cx+s*24-17, cy-16, cx+s*24+17, cy+16), 0); g.polygon([(cx+s*44, cy-20), (cx+s*6, cy-8), (cx+s*8, cy-22)], 1)
    g.ellipse((cx+s*24-5, cy-4, cx+s*24+5, cy+6), 1); g.line((cx+s*24-17, cy+1, cx+s*24+17, cy+1), 1, 1)
g.polygon([(cx, cy+14), (cx-9, cy+31), (cx+9, cy+31)], 0); g.line((cx, cy+14, cx, cy+31), 1, 2)
for k in range(-3, 4): g.line((cx+k*9, cy+40, cx+k*9, cy+68), 0, 2)
g.line((cx-30, cy+54, cx+30, cy+54), 0, 2)
for a, b in ((-20, -50), (-8, -56), (-30, -38)): g.line((cx+a, cy+b, cx+a+14, cy+b+18), 0, 2); g.line((cx+a+14, cy+b+18, cx+a+8, cy+b+26), 0, 1)
g.rectangle((0, 160, 319, 199), 0); text(48, 166, 'THE PROGRAM CANNOT SEE THIS.'); text(12, 184, 'IT ASKS THE VIC WHERE THE BEAM HITS.')
# convert to C64 bitmap layout: 25 rows x 40 cells x 8 bytes
o = bytearray()
for r in range(25):
    for c in range(40): o += bytes(sum(bool(im.getpixel((c*8+b, r*8+y))) << (7-b) for b in range(8)) for y in range(8))
open(d+'/ice.bin', 'wb').write(o); im.save(d+'/ice.png')
