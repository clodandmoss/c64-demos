# ============================================================================
# tabs.py : generates build/tabs.asm (all lookup tables and texts) and
# build/dots.bin (16 flake sprites), and splits scene.bin into the bitmap and
# colour parts. Run by mk.sh after scene.py and score.py.
# ============================================================================
"""Tables, texts and the first snow: build/tabs.asm, build/dots.bin"""
import numpy as np
# f: label + .byte lines. two: split 16 bit values into <name>l / <name>h
f = lambda l, v: l+'\n'+''.join('        .byte '+','.join('$%02x'%(int(x)&255) for x in v[i:i+16])+'\n' for i in range(0,len(v),16))
def two(l, v): return f(l+'l', [x&255 for x in v])+f(l+'h', [x>>8 for x in v])
o = ''
Y = [round(1.732*k) for k in range(48)]; o += f('ytab', Y)  # y of hex row r: r * sqrt(3)
adr = lambda y: 0x2000+(y>>3)*320+64+(y&7)  # address of pixel line y in the bitmap, starting at column 8
o += two('nr', [adr(min(83+y,167)) for y in range(84)])+two('nu', [adr(max(84-y,0)) for y in range(84)])  # nr = lines at and below the centre, nu = above (crystal window 168 lines)
o += f('pcr', [(95+x)&0xf8 for x in range(97)])+f('pbr', [0x80>>((95+x)&7) for x in range(97)])+f('pcl', [max(96-x,0)&0xf8 for x in range(97)])+f('pbl', [0x80>>((96-x)&7) for x in range(97)])  # x -> byte offset and bit, right (95+x) and left (96-x) of the centre
o += f('ccr', [min((95+x)>>3,23) for x in range(96)])+f('ccl', [(96-x)>>3 for x in range(96)])  # x -> character column, right and left
scr = lambda r: 0x0400+r*40+8           # screen address of row r, column 8
o += two('gs', [scr((83+y)>>3) for y in range(82)])+two('gt', [scr((84-y)>>3) for y in range(82)])+two('sr', [scr(r) for r in range(21)])  # gs/gt = colour row for line y below/above the centre, sr = rows 0-20
o += two('br', [0x2000+r*320+64 for r in range(21)])+two('cn', [0xca00+r*24 for r in range(21)])  # br = bitmap rows, cn = the count array
o += f('pop', [bin(i).count('1') for i in range(256)])  # popcount of a byte
# dis: 8 masks of 8 lines, each clearing one bit (melting)
perm = [3,6,1,4,7,2,5,0]; o += f('dis', [255^(1<<perm[(c+l*3)&7]) for c in range(8) for l in range(8)])
o += f('sway', [round(12+12*np.sin(i*np.pi/128)) for i in range(256)])  # horizontal sway, 0..24 pixels, one period over 256
# the 8 airs: (beta, gamma), and the dot pattern kind (0 = dense)
AIR = [(90,262),(108,197),(128,131),(154,66),(192,33),(230,13),(77,524),(141,393)]
o += f('airb', [a for a,_ in AIR])+f('airl', [g for _,g in AIR])+f('airh', [g>>8 for _,g in AIR])+f('airk', [0 if i in (0,1,6,7) else 1 for i in range(8)])
# captions by bar number: C0 first time through, C1 after the loop
C0 = {0:'NO TWO ALIKE', 3:'', 4:'EVERY NOTE IS A LAYER OF AIR.', 8:'THE SONG IS THE WEATHER.', 12:'', 16:'AND THIS IS HOW THE FLAKE SOUNDS.', 19:'',
 20:'SAME SONG. SAME SKY.', 24:'NOT THE SAME SNOW.', 28:'KEYS 1 TO 8: YOU ARE WEATHER TOO.', 31:'', 36:'WATER KNOWS ONE RULE:', 40:'HOLD ON TO YOUR NEIGHBOUR.', 44:'LOOK WHAT IT DOES WITH IT.', 47:'',
 52:'IT TAKES A WHOLE SKY TO MAKE ONE.', 56:'EACH ONE FALLS ONCE.', 60:'THEN IT IS SNOW, WITH ALL THE OTHERS.', 64:'', 68:'ONE BY ONE THE LIGHTS GO OUT.', 71:'SOMEBODY LEFT A COMPUTER ON.', 75:'IT IS MAKING SNOW.', 78:'', 80:'MERRY CHRISTMAS.', 83:''}
C1 = {20:'STILL SNOWING.', 23:'', 36:'KEYS 1 TO 8: YOU ARE WEATHER TOO.', 40:'', 52:'NO TWO ALIKE', 56:'', 68:'SLEEP WELL.', 72:''}
tx = []; tb = []
for C in (C0, C1):
    v = [0]*84
    for b, s in C.items():
        if s not in tx: assert len(s) <= 40; tx.append(s)
        v[b] = tx.index(s)+1
    tb.append(v)
o += f('cap0', tb[0])+f('cap1', tb[1])+''.join(f('ct%d'%i, s.center(40).encode()) for i,s in enumerate(tx))+'ctl     .byte '+','.join('<ct%d'%i for i in range(len(tx)))+'\ncth     .byte '+','.join('>ct%d'%i for i in range(len(tx)))+'\n'  # cap0/cap1 = text number + 1 per bar, ct = texts centred to 40 columns
# bar -> number of the window that goes dark
off = {14:10, 22:4, 30:7, 38:5, 46:8, 54:6, 64:1, 65:2, 66:3, 70:0}; o += f('winoff', [off.get(b,255) for b in range(84)])
# start values of the falling flakes
r = np.random.default_rng(4); r2 = lambda a,b: int(r.integers(a,b))
o += f('spd0', [r2(95,185) for _ in range(8)])+f('fy0', [(i*32+r2(-9,10))//1%256//2*2//1 if 0 else (i*16*5+r2(-6,7))%128 for i in range(8)])  # only the second branch of this "if 0" is used
x = [24+((i*37)%16)*20+r2(-8,9) for i in range(16)]; o += two('fx0', [max(8,v) for v in x])
o += f('ph0', [r2(0,256) for _ in range(16)])+f('phs0', [r2(60,190) for _ in range(16)])+f('fc0', [[1,15,14,1,3,1,14,15][i&7] for i in range(16)])
open('build/tabs.asm','w').write(o)     # write the tables
# 16 small sprites: 3-5 random one to four pixel flakes each, 64 bytes
d = bytearray()
for i in range(16):
    a = np.zeros((21,24), np.uint8)
    for _ in range(3+i%3):
        u, v = r2(1,20), r2(1,23); k = r2(0,4)
        a[u,v] = 1
        if k > 1: a[u-1,v] = a[u,v-1] = 1; a[min(20,u+1),v] = a[u,min(23,v+1)] = 1
        elif k: a[u,v-1] = 1; a[u-1,v] = a[u-1,v-1] = 1
    d += np.packbits(a,1).tobytes()+b'\0'
open('build/dots.bin','wb').write(d)
s = open('build/scene.bin','rb').read(); open('build/scene_b.bin','wb').write(s[:8000]); open('build/scene_c.bin','wb').write(s[8000:])  # bitmap part and colour part of the picture
