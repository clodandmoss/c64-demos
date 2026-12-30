# Tables: build/tabs.inc (quarter squares, radius, quarter sine, bitmap row addresses),
# build/sin7.inc (pixel masks, x and $F8, |sine|), build/blue.bin (clock sector colours),
# build/glow.bin.

"""Tables of the rose: build/tabs.inc. Angle 480 steps a turn, radius from the rope paths"""
import numpy as np
# sine for 480 steps per turn, first quarter (121 entries)
N = 480; a = np.arange(121) * 2 * np.pi / N
s = np.round(255 * np.sin(a)).astype(int)
hx = lambda v: ','.join('$%02x' % (int(x) & 255) for x in v)
def tab(n, v): return n + '\n' + ''.join('        .byte %s\n' % hx(v[i:i + 32]) for i in range(0, len(v), 32))
# radius of the clock: path x position (16..144) -> 21..75 pixels; CY = centre line
R0, R1, CY = 21, 75, 81
r = [int(round(np.clip(R0 + (R1 - R0) * (x - 16) / 128, 12, 78))) for x in range(192)]
# quarter squares i*i/4
sq = [i * i // 4 for i in range(512)]
with open('build/tabs.inc', 'w') as f:
    f.write('CY = %d\n        .align 256\n' % CY + tab('sql', [x & 255 for x in sq]) + tab('sqh', [x >> 8 for x in sq]) + tab('rad', r) + tab('sinq', s))
    # bitmap address of each pixel row for $E000; yhb = the same for $6000
    f.write(tab('ylo', [(0xe000 + (y >> 3) * 320 + (y & 7)) & 255 for y in range(200)]))
    H = [(0xe000 + (y >> 3) * 320 + (y & 7)) >> 8 for y in range(200)]
    f.write('        .align 256\n' + tab('yhi', H + [0] * 56) + tab('yhb', [h ^ 0x80 for h in H]))
open('build/sin7.inc', 'w').write('        .align 256\n' + tab('mask', [128 >> (i & 7) for i in range(256)]) + tab('x8', [i & 0xf8 for i in range(256)]) + tab('sin7', [round(127 * abs(np.sin(2 * np.pi * i / 256))) for i in range(256)]))
# blue.bin: per cell the hour 0..11 (low nibble) and light/dark blue (high nibble)
b = np.zeros((25, 40), np.uint8)
for y in range(25):
    for x in range(40):
        dx, dy = x * 8 + 4 - 160, y * 8 + 4 - CY; d = np.hypot(dx, dy); h = int((np.degrees(np.arctan2(dx, -dy)) % 360) // 30)
        b[y, x] = (0xe0 if d > 59 or d < 30 else 0x60) + h
np.concatenate([b.ravel(), np.full(24, 15, np.uint8)]).tofile('build/blue.bin')
c = np.zeros((25, 40), np.uint8)
for y in range(25):
    for x in range(40):
        d = np.hypot(x * 8 + 4 - 160, y * 8 + 4 - 82); c[y, x] = 0x10 if d < 26 else 0xd0 if d < 40 else 0x30 if d < 58 else 0xe0
c.tofile('build/glow.bin')
