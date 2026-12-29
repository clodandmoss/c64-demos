"""city_frame.py OUT: frame code for the city, and its tables (sky colour per line and beat frame, ripple in the free end of the same pages)"""
# Part 1 generator. Writes build/frame.asm (the woven city frame), build/sky.bin (sky colour per line
# for 23 beat frames plus 16 water ripple phases) and build/city.inc (car positions, neon colours).
import sys, math, os
from weave import *
d = sys.argv[1]; HZ = 148; T = 22; C1, C2 = 96, 122       # lines of the title and of the two cars
f = Frame(16, 'city.asm')
# 25 badlines of the bitmap, and the sprite DMA of title (twice: top and bottom border) and two cars
for r in range(25): f.badline(51+8*r)
f.sprites(T, 0, 7); f.sprites(T+256, 0, 7); f.sprites(C1, 0, 0); f.sprites(C2, 1, 1)
samples(f, 14)
# per picture line: background colour $d021 (= the sky gradient), below the horizon also $d016
# (horizontal shift: water ripple). Lines with sprite DMA use a shorter indexed store.
for y in range(200):                                    # colour and scroll of picture line y, written before it
    l = 51+y-1; tail = ' ldy #%d\n' % y
    if any(a == 55 or a == 57 for a, b in f.dma.get(l, [])) and len(f.dma[l]) == 1: f.at(l, 43, tail+' lda (sky),y\n sta $%04x,y' % (0xd021-y), 12)
    elif y < HZ+2: f.at(l, free(f, l, 11, 51 if l in (146, 148, 150) else 50), tail+' lda (sky),y\n sta $d021', 11)
    else: f.at(l, free(f, l, 22, 43), ' ldy #%d\n lda (rip),y\n tax\n lda (sky),y\n sta $d021\n stx $d016' % y, 22)
# 24 row mode switched at line 249 and back at 256: the VIC misses its "start border" compare,
# upper and lower border stay open
f.at(249, 20, ' lda #$33\n sta $d011', 6); f.at(256, 43, ' lda #$3b\n sta $d011', 6)       # upper and lower border stay open
f.at(252, 50, ' lda #$18\n sta $d016\n lda #0\n sta $d021', 12)
# SPRITE MULTIPLEXING: the 8 sprites show the title above, two of them become cars in the picture,
# then title again (mirrored) below line 255. Y = 22 also matches raster 278 (only 8 bits compared).
# title above, cars in the middle, the title upside down below
f.at(44, 43, ' lda #%d\n sta $d001\n lda #%d\n sta $d003' % (C1, C2), 12)
f.at(45, 14, ' ldx cp\n lda carx,x\n sta $d000\n lda carx2,x\n sta $d002\n lda carm,x\n sta $d010', 27)
f.at(46, 43, ' lda #$fc\n sta $d01d', 6)
f.at(47, 14, ' lda #SPR+16\n sta $cff8\n lda #SPR+17\n sta $cff9\n lda #0\n sta $d027\n lda #11\n sta $d028', 24)
f.at(146, 43, ' lda #%d\n sta $d001' % T, 6); f.at(148, 43, ' lda #%d\n sta $d003' % T, 6); f.at(150, 43, ' lda #$ff\n sta $d01d', 6)
f.at(254, 43, ' lda #25\n sta $d000', 6); f.at(253, 14, ' lda #76\n sta $d002\n lda #$c0\n sta $d010', 12)
f.at(257, 14, '\n'.join(' lda #SPR+%d\n sta $cff%x' % (8+i, 8+i) for i in range(6)), 36); f.at(258, 43, ' lda #SPR+14\n sta $cffe', 6)
f.at(259, 14, '\n'.join(' lda #6\n sta $d0%02x' % (0x27+i) if i == 0 else ' sta $d0%02x' % (0x27+i) for i in range(7)), 2+28)
f.at(305, 14, '\n'.join(' lda #SPR+%d\n sta $cff%x' % (i, 8+i) for i in range(6)), 36); f.at(306, 43, ' lda #SPR+6\n sta $cffe', 6)
f.at(307, 14, ' lda tcol\n'+'\n'.join(' sta $d0%02x' % (0x27+i) for i in range(7)), 4+28)
# work to place in the gaps: music, this frame's sky page, ripple phase, car phase, neon colour
player(f)
f.work(' lda fib\n clc\n adc #SKY\n sta sky+1', 3+2+2+3)
f.work(' ldx ripn\n lda ripnext,x\n sta ripn\n clc\n adc #SKY\n sta rip+1', 3+4+3+2+2+3)
f.work(' ldx cp\n inx\n stx cp')
f.work(' ldx fib\n lda neon,x\n sta tcol', 11)
open(d+'/frame.asm', 'w').write(f.emit('frame'))
# sky colours from dark to bright
R2 = [0, 6, 6, 4, 4, 10, 10, 7, 1]
sky = bytearray(23*256)
# 23 frames of a beat: a glow over the horizon that pulses with the kick and a ring that rises
for fr in range(23):
    for y in range(200):
        h = (HZ-y)/HZ if y < HZ else (y-HZ)/(200-HZ)*.75  # height over the horizon, mirrored in the street
        kick = math.exp(-fr/5); w = fr/23*1.15+.12
        glow = 7.6*math.exp(-((h/.62)**1.7))*(.80+.32*kick); ring = 3.6*math.exp(-((h-w)/.05)**2)*max(0, 1-fr/21)
        v = glow+ring; band = [.12, .62, .37, .87][y & 3]  # dither between two steps, line by line
        c = R2[max(0, min(8, int(v+band)))]
        # below the horizon: darker reflected colours
        sky[fr*256+y] = c if y < HZ else {0: 0, 6: 6, 2: 6, 4: 2, 8: 4, 10: 4, 15: 14, 7: 10, 1: 15}[c]
# ripple: values for $d016 ($18 = multicolour, 40 columns, plus x scroll 0..7) stored at offset 200+
for n in range(16):
    for y in range(HZ, 200):
        a = (y-HZ)/52*3.2; sky[n*256+y+52] = 0x18 | max(0, min(7, round(3.5+a*math.sin(y*1.1+n*math.pi/8)*math.sin(y*.37-n*math.pi/8))))
open(d+'/sky.bin', 'wb').write(sky)
# two cars: X positions over 256 frames; values kept outside the visible area when "gone"
x1 = [(i*3 % 512)-60 for i in range(256)]; x2 = [400-(i*2+90) % 512 for i in range(256)]
x1 = [x % 512 if 0 <= x < 400 else 504 if -8 <= x else 380 for x in x1]; x2 = [x if 0 <= x < 400 else 380 for x in x2]
t = lambda n, v: n+'\n'+'\n'.join(' .byte '+','.join(map(str, v[i:i+32])) for i in range(0, len(v), 32))+'\n'
open(d+'/city.inc', 'w').write(' .align 256\n'+t('carx', [x & 255 for x in x1])+t('carx2', [x & 255 for x in x2])+t('carm', [(x1[i] >> 8)+(x2[i] >> 8)*2+0xc0 for i in range(256)])+t('neon', [1, 13, 3, 3, 3, 3, 3, 3, 3, 14, 3, 14, 14, 14, 14, 4, 14, 4, 4, 4, 6, 4, 6]))
