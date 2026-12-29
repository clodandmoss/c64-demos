"""ice_frame.py OUT: a beam of one sprite used five times, the collision register read once a row, colours by the age of the answer"""
# Part 3 generator ("black ice"). Writes build/ice_frame.asm and build/ice.inc.
# The picture is black on black and the code never reads it. A one sprite "beam" sweeps over it;
# the VIC's sprite to background collision bit ($d01f) says whether a set pixel was behind the beam.
# That answer per character row is stored (hm = what is known) and coloured by how long ago it was seen.
import sys
from weave import *
d = sys.argv[1]; f = Frame(16, 'ice.asm'); NC = 10
for r in range(25): f.badline(51+8*r)
# beam sprite DMA on every line of the picture
for l in range(50, 260): f.dma.setdefault(l, []).append((55, 59))       # sprite 0, twice as high, five times
samples(f, 14)
# $d01f latches and clears on read: read it right after each row of characters has been drawn
for r in range(25): f.at(59+8*r, 1, ' lda $d01f\n sta hit+%d' % r, 7)   # row r is over, the beam has not come to this line
# the same sprite is reused 5 times down the screen (42 lines high with Y expansion)
for k in range(1, 5): f.at(next(l for l in range(50+42*k-14, 50+42*k-4) if l & 1 and (l-51) % 8), 1, ' lda #%d\n sta $d001' % (50+42*k), 6)
f.at(43, 1, ' lda #50\n sta $d001', 6)                        # not before line 0: the sprite would start in line 306 too (50 + 256)
f.at(47, 1, ' lda $d01f', 4)
# beam X position for this frame: 40 columns per bar
f.at(45, 14, ' ldx pos\n lda beamx,x\n sta $d000\n lda beamh,x\n sta $d010', 3+16)
player(f)
# store the 25 answers into the map at the column the beam was in one frame ago
for r in range(25): f.work(' ldx hit+%d\n lda touch,x\n ldy cc\n sta hm+%d,y' % (r, 256*(r//6)+40*(r % 6)))
f.work(' ldx pos\n lda beamc,x\n sta cc')
f.work(' ldx fib\n lda flash,x\n ldx bar\n clc\n adc heat,x\n sta agp+1')
# recolour 10 of the 40 columns a frame: age = beam column - column, looked up in an age table,
# ANDed with the map (0 or $ff), written to the screen (high nibble = colour of set pixels)
for n in range(NC):
    f.work(' lda cc\n sec\n sbc fc\n tay\n lda (agp),y\n sta ac')
    for r in range(25): f.work(' ldy fc\n lda hm+%d,y\n and ac\n sta $%04x,y' % (256*(r//6)+40*(r % 6), 0xcc00+40*r))
    f.work(' ldx fc\n lda inc40,x\n sta fc')
open(d+'/ice_frame.asm', 'w').write(f.emit('frame'))
t = lambda n, v: n+'\n'+'\n'.join(' .byte '+','.join(map(str, v[i:i+32])) for i in range(0, len(v), 32))+'\n'
col = [i*40//92 for i in range(92)]
# age table: colour for 0..39 columns behind the beam, in the high nibble
def age(p):
    o = []
    for x in range(256):
        a = x if x < 40 else x-256+40 if x > 216 else 39
        o.append(p[min(len(p)-1, a*len(p)//40)] << 4)
    return o
C = [[1, 13, 3, 3, 14, 14, 14, 6, 6, 6, 6, 6], [1, 1, 13, 13, 3, 3, 3, 14, 14, 14, 14, 14], [1, 7, 10, 10, 4, 4, 4, 2, 2, 6, 6, 6], [1, 1, 7, 7, 10, 10, 10, 10, 4, 4, 4, 4]]
W = ' .align 256\n'+t('beamx', [(24+8*c) & 255 for c in col])+t('beamh', [(24+8*c) >> 8 for c in col])+' .align 256\n'+t('beamc', col)+t('inc40', [(i+1) % 40 for i in range(40)])+t('flash', ['>age0+1']*4+['>age0']*19)+t('heat', [2+0*b if 35 <= b <= 38 else 0 for b in range(64)])+t('touch', [0, 255])
W = W.replace("heat\n", "heat\n"); W += ' .align 256\n'+''.join(t('age%d' % i, age(c)) for i, c in enumerate(C))
open(d+'/ice.inc', 'w').write(W)
