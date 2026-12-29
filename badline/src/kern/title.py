"""title.py OUT: seven letters and an empty sprite, the letters upside down with holes for the mirror, two cars"""
# Part 1 sprites: title letters BADLINE (+ 1 empty), the same upside down and broken (the mirror in the
# lower border), and two car shapes. 18 sprites, written to title.spr (loaded at $c000).
import sys, numpy as np
from PIL import Image
L = {                                                   # strokes x0 y0 x1 y1 in a field of 24 x 21, cut corners by hand
 'B': [(1,0,17,4),(1,8,18,12),(1,16,18,20),(1,0,5,20),(17,2,21,9),(17,11,21,18)],
 'A': [(4,0,19,4),(1,3,5,20),(18,3,22,20),(1,10,22,13)],
 'D': [(1,0,16,4),(1,16,16,20),(1,0,5,20),(17,3,21,17),(15,1,19,5),(15,15,19,19)],
 'L': [(1,0,5,20),(1,16,20,20)],
 'I': [(9,0,13,20)],
 'N': [(1,0,5,20),(17,0,21,20),(5,3,8,7),(8,6,11,10),(11,9,14,13),(14,12,17,16)],
 'E': [(1,0,20,4),(1,8,16,12),(1,16,20,20),(1,0,5,20)]}
# sprite data: 21 rows x 3 bytes + 1 pad byte = 64
def spr(a): return bytes(np.packbits(a.astype('u1'), 1).tobytes())+b'\0'
o = []; pic = []
for ch in 'BADLINE':
    a = np.zeros((21, 24), bool)
    for x0, y0, x1, y1 in L[ch]: a[y0:y1+1, x0:x1+1] = 1
    a[14, :] = 0; a[15:, :] = np.roll(a[15:, :], 1, 1)   # one cut, the lower part slipped
    o.append(a)
o.append(np.zeros((21, 24), bool))
# mirror: flip, drop every third line, shift lines left and right
mir = []
for a in o:
    b = a[::-1].copy(); b[1::3] = 0
    for y in range(21): b[y] = np.roll(b[y], [0, 1, 0, -1][y//2 & 3])
    mir.append(b)
car = np.array([[int(c) for c in r.ljust(24, '0')] for r in ('000000111111100000','000001111111110000','000011000110011000','011111111111111111','111111111111111111','111011111111011110','011111111111111100','000100000000010000')]); cars = []
for flip in (0, 1):
    a = np.zeros((21, 24), bool); a[6:14] = car[:, ::-1] if flip else car; cars.append(a)
open(sys.argv[1]+'/title.spr', 'wb').write(b''.join(spr(a) for a in o+mir+cars))
im = np.concatenate([np.concatenate(o[:7], 1), np.concatenate(mir[:7], 1)], 0); Image.fromarray((im*255).astype('u1')).resize((24*7*4, 42*2), 0).save(sys.argv[1]+'/title.png')
