# NOTE: writes build/tables.asm (at $4000 in main.asm, page aligned blocks)
# and build/chars.bin.
"""Tables of the ray marcher, page aligned. They are part of the city too"""
import math
# D = projection scale of distance, F = vertical projection scale.
D = 96; F = 230; A = []
def tab(name, v): A.append('%s'%name); v = [int(x)&255 for x in v]; A.extend('        .byte '+','.join(map(str,v[i:i+16])) for i in range(0,len(v),16))
# quarter squares n^2/4 for the mul macro
f = lambda n: n*n//4
# nq is the same table shifted by 255, for the (a - x) term
sq = [f(n) for n in range(512)]; nq = [f(n-255) for n in range(512)]
tab('sqlo',sq); tab('sqhi',[x>>8 for x in sq]); tab('nqlo',nq); tab('nqhi',[x>>8 for x in nq])
# lg = 32 * log2(x), ex = 2^(i/32): multiply and divide by add and subtract
lg = [0]+[min(255,round(32*math.log2(x))) for x in range(1,256)]
tab('lg',lg); tab('ex',[min(255,round(2**(i/32))) for i in range(256)])
# lg - 128 and lg - 64, for the three distance ranges in ray.asm "hit"
tab('lga',[max(0,x-128) for x in lg]); tab('lgb',[max(0,x-64) for x in lg])
# shifts by table
tab('sr2',[x>>2 for x in range(256)]); tab('sr4',[x>>4 for x in range(256)])
# byte -> window character 16 + low nibble / high nibble
tab('niba',[16+(x&15) for x in range(256)]); tab('nibb',[16+(x>>4) for x in range(256)])
# st = change of ray direction per screen column, r0 = direction of column 0,
# for 256 headings. .66 = width of the view cone.
c = [math.cos(2*math.pi*a/256) for a in range(256)]; s = [math.sin(2*math.pi*a/256) for a in range(256)]
st = [round(-s[a]*D*.66/20*256) for a in range(256)]; r0 = [round(c[a]*D*256)-round(st[a]*20.5) for a in range(256)]
tab('stlo',st); tab('sthi',[x>>8 for x in st]); tab('r0lo',r0); tab('r0hi',[x>>8 for x in r0])
# per major direction component x: distance per grid plane (dt), half of it (dth2)
# and 16384/x (rc7, for the slope)
dt = [0 if x < 40 else min(1023,round(256*D/x)) for x in range(128)]
tab('dtlo',dt); tab('dthi',[x>>8 for x in dt]); tab('dth2',[min(255,x>>1) for x in dt]); tab('rc7',[0]+[min(255,round(16384/x)) for x in range(1,128)])
# high byte pieces shifted up, to build the index of lgb / lg
tab('sl6',[(x<<6)&255 for x in range(16)]); tab('sl4',[(x<<4)&255 for x in range(16)])
# KLOG: the constant of the perspective, in log units
open('build/tables.asm','w').write('\n'.join(A)+'\nKLOG = %d\n'%round(32*math.log2(F/100*256)-128))
# Characters: 0 empty, 1..8 bottom k lines filled.
# characters
G = [[0]*8 for _ in range(64)]
for k in range(1,9):
    for y in range(8-k,8): G[k][y] = 255
# 16..31: four 2x2 windows, one per bit of a nibble. 32..47: the same as one pixel
# each, for distance. 48: street dots.
for n in range(16):
    for b in range(4):
        x = 1+4*(b&1); y = 1+4*(b>>1)
        if n>>(3-b)&1:
            for yy in (y,y+1): G[16+n][yy] |= 0xc0>>x
            G[32+n][y+1] |= 0x80>>(x+1)
G[48][7] = 0x88
# 64 picture glyphs, then the text font (font.bin, 96 characters)
o = bytearray(b for g in G for b in g)+open('font.bin','rb').read()
open('build/chars.bin','wb').write(o)
