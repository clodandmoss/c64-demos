#!/usr/bin/env python3
# NOTE: called by mk.sh after gfx.py. Writes build/data.asm (tables),
# build/data2.asm (sky colour sets), bitmap.bin, sprites.bin. Reads lights.asm.
"""Turn picture, story and light plan into build/data.asm"""
import random, math
from gfx import *
random.seed(3)
out=[]
# Table writer: label plus .byte lines.
def tab(l,v,w=24):
    out.append(l)
    for i in range(0,len(v),w): out.append('        .byte '+','.join(str(int(x)&255) for x in v[i:i+w]))
# Window numbers: houses 1..nh (from gfx), then bulbs, tower, clock, doors, and
# the far windows. Every cell containing glass gets one owner.
# --- every cell with glass gets a window number: 1..n houses, then bulbs, tower, clock, doors, back
def glass(r,c): return any(P[y][x]==1 for y in range(r*8,r*8+8) for x in range(c*4,c*4+4))
nh=len(WINS); BULB,TOWER,CLK,DOOR=nh+1,nh+2,nh+3,nh+4; nb=DOOR; own=[[0]*40 for _ in range(25)]
bset=set(BACK); backs=[]
for r in range(19):
    for c in range(40):
        if not glass(r,c): continue
        if win[r][c]: own[r][c]=win[r][c]
        elif (c,r) in CLOCK: own[r][c]=CLK
        elif (c,r) in bset and not (tx-0<=c<tx+4): nb+=1; own[r][c]=nb; backs.append(nb)
        elif r>=17: own[r][c]=BULB
        elif tx<=c<tx+4: own[r][c]=TOWER
        else: own[r][c]=DOOR
# Rows 19..24 (water) belong to the window that is mirrored there.
for r in range(19,25):
    for c in range(40):
        if glass(r,c):
            a=[own[u][c] for u in (18-(r-19)*2,17-(r-19)*2,16-(r-19)*2) if own[u][c]]; own[r][c]=a[-1] if a else 0
NW=nb+1
# Per window: list of screen addresses, glass cells, 0, reflection cells, 0.
cl=[[] for _ in range(NW)]; wl=[[] for _ in range(NW)]
for r in range(25):
    for c in range(40):
        if own[r][c]: (cl if r<19 else wl)[own[r][c]].append(0xc000+r*40+c)
for w in range(NW): out.append('wl%d'%w); out.append('        .word '+','.join('$%04x'%a for a in cl[w]+[0]+wl[w]+[0]))
out.append('wllo    .byte '+','.join('<wl%d'%w for w in range(NW))); out.append('wlhi    .byte '+','.join('>wl%d'%w for w in range(NW)))
out.append('NW = %d'%NW)
# Class byte per cell for recol: wall class, $40 water, $80 sky.
# --- cell classes: wall class, +$40 water, +$80 sky
SKYR=12
cm=[]
for r in range(25):
    for c in range(40):
        if r>=19: cm.append(0x40|wall[max(0,17-(r-19)*2)][c])
        elif sky[r][c] and r<SKYR+4: cm.append(0x80)
        else: cm.append(wall[r][c])
tab('clsmap',cm,40)
# Convert pixel pairs to the C64 multicolour bitmap layout (8 bytes per cell).
bm=[]
for r in range(25):
    for c in range(40):
        for y in range(8): bm.append(sum(P[r*8+y][c*4+i]<<(6-2*i) for i in range(4)))
open('build/bitmap.bin','wb').write(bytes(bm))
tab('top',top)
# Palette per phase: 9 wall colours, 9 reflected colours, trim, dark glass.
# --- colours per phase: night, before dawn, dawn, day. 9 walls, 9 water walls, trim, dark glass
PH=[([0,0,9,0,11,0,9,11,11],[0]*9,12,0),([0,9,9,11,11,11,2,11,11],[0]*9,12,0),([2,9,8,12,12,11,8,11,11],[9,0,9,11,11,0,9,11,0],15,6),([2,9,8,15,12,5,10,12,11],[2,9,8,12,11,11,4,11,0],1,6)]
tab('phwall',sum((p[0] for p in PH),[]),9); tab('phwat',sum((p[1] for p in PH),[]),9); tab('phtrim',[p[2] for p in PH]); tab('phglass',[p[3] for p in PH])
# Sky and water as (line, colour) stops; between stops a 4 line ordered dither.
# --- sky and water gradients
TH=[.12,.62,.37,.87]
def grad(st,n):
    o=[]
    for y in range(n):
        a=max((s for s in st if s[0]<=y),key=lambda s:s[0]); b=[s for s in st if s[0]>y]; b=min(b,key=lambda s:s[0]) if b else a
        f=(y-a[0])/(b[0]-a[0]) if b[0]!=a[0] else 0; o.append(b[1] if f>TH[y%4] else a[1])
    return o
SL_=96; WL=56
S=[[(0,0),(28,0),(62,6),(80,6),(95,4)], [(0,0),(20,0),(52,11),(75,11),(95,12)], [(0,0),(50,0),(94,6)], None, [(0,0),(20,0),(56,6),(74,6),(95,4)],
   [(0,6),(30,6),(55,4),(72,4),(88,10),(95,8)], [(0,6),(30,14),(52,14),(70,10),(80,10),(94,7)], [(0,14),(40,14),(66,3),(78,3),(95,1)]]
W_=[[(0,4),(10,6),(30,0),(55,0)], [(0,12),(12,11),(34,0),(55,0)], [(0,6),(20,6),(44,0),(55,0)], [(0,5),(12,6),(40,0),(55,0)], [(0,4),(14,6),(40,0),(55,0)],
   [(0,8),(10,10),(24,4),(44,6),(55,6)], [(0,7),(10,10),(26,14),(44,6),(55,6)], [(0,1),(8,3),(22,14),(46,6),(55,6)]]
# 8 sets of 152 line colours (96 sky + 56 water). Set 3 is a hard split, no dither.
sets=[]
for i in range(8): sets+= ([0]*48+[6]*48 if S[i] is None else grad(S[i],SL_))+grad(W_[i],WL)
NL=SL_+WL; assert NL==152
# sets goes to data2.asm (placed after the sprites), perm = random dissolve order.
hold=out; out=[]; tab('sets',sets,38); open('build/data2.asm','w').write('\n'.join(out)+'\n'); out=hold; out.append('setlo   .byte '+','.join('<(sets+%d)'%(i*NL) for i in range(8))); out.append('sethi   .byte '+','.join('>(sets+%d)'%(i*NL) for i in range(8)))
pm=list(range(NL)); random.shuffle(pm); tab('perm',pm)
# Which window belongs to which SID/FM voice, and its base, medium and flash colour.
# --- voices: window, base, mid, hit colour
VW={9:(18,8),10:(19,8),11:(20,8),12:(21,8), 13:(9,15),14:(36,7),15:(10,6), 0:(6,10),1:(8,10),2:(0,14),3:(15,15),4:(0,8),5:(3,8),6:(38,10),7:(33,9),8:(35,9)}
def wn(c,r): return win[r][c]
tab('vwin',[wn(*VW[v]) for v in range(16)]+[CLK,TOWER]); used={wn(*VW[v]) for v in range(16)}
tab('vbase',[14,14,14,11,14,14,14,14,14, 8,8,8,8,8,8,8,7,8]); tab('vmid',[3,3,3,12,3,3,3,3,3, 7,7,7,7,7,7,7,7,7]); tab('vhit',[1,1,3,15,1,1,1,1,1, 1,1,1,1,7,1,1,1,1])
# Light plan of all non voice windows: most go out during the night, some return
# in the morning. Sorted by (bar, row).
# --- light plan of the other windows: (bar,row,window,colour), $f0 = television
ev=[]
for w in list(range(1,nh+1))+backs+[BULB,DOOR]:
    if w in used: continue
    if w==BULB: ev+=[(0,0,w,7),(150,0,w,0)]; continue
    if w==DOOR: ev+=[(0,1,w,8),(34,3,w,0),(112,3,w,8),(149,3,w,0)]; continue
    warm=random.choice([7,7,8,7,10,15]); r=random.random()
    if r<.85:
        ev.append((0,1,w,0xf0 if random.random()<.14 and w<=nh else warm)); ev.append((random.randint(7,42),random.randrange(18),w,0))
    if random.random()<.8: ev.append((random.randint(112,135),random.randrange(18),w,random.choice([7,7,8,15]))); ev.append((random.randint(146,158),random.randrange(18),w,0))
# No code follows from this comment here; the list is only sorted.
# baker: ground floor of the third house before anyone
ev.sort(); ev.append((255,0,0,0))
tab('evbar',[e[0] for e in ev]); tab('evrow',[e[1] for e in ev]); tab('evwin',[e[2] for e in ev]); tab('evcol',[e[3] for e in ev]); assert len(ev)<256,len(ev)
# Bits per bar: which voices are active (from score.py), 3 bytes per bar.
# --- voice lights per bar, 3 bytes
A=[[int(x) for x in l.split('.byte ')[1].split(',')] for l in open('build/lights.asm')]
nbar=len(A[0])
for k in range(3): tab('litb%d'%k,[sum(A[k*8+i][b]<<i for i in range(8) if k*8+i<18) for b in range(nbar)])
# Bitmap address of pixel (x, y) split into y and x parts, plus pair masks.
# --- plot tables
tab('ylo',[(0xe000+(y//8)*320+y%8)&255 for y in range(200)]); tab('yhi',[(0xe000+(y//8)*320+y%8)>>8 for y in range(200)])
tab('xlo',[(x//4*8)&255 for x in range(160)]); tab('xhi',[(x//4*8)>>8 for x in range(160)]); tab('xmask',[0xc0>>(2*(x&3)) for x in range(160)])
# 44 stars above the roofs, not close to each other: bitmap and screen addresses.
# --- stars
st=[]
while len(st)<44:
    x,y=random.randrange(2,158),int(random.random()**1.4*92)
    if y<top[x]-6 and sky[y//8][x//4] and all(abs(x-a)+abs(y-b)>7 for a,b in st) and all((x//4,y//8)!=(a//4,b//8) for a,b in st): st.append((x,y))
a=[0xe000+(y//8)*320+y%8+x//4*8 for x,y in st]; tab('stlo',[v&255 for v in a]); tab('sthi',[v>>8 for v in a]); tab('stmask',[0x40>>(2*(x&3)) for x,y in st])
a=[0xc000+(y//8)*40+x//4 for x,y in st]; tab('sclo',[v&255 for v in a]); tab('schi',[v>>8 for v in a]); out.append('NSTAR = %d'%len(st))
# Aurora: sky depth per column, sine table, colour ramp.
# --- aurora: pattern cells and height wave
ac=[(r,c) for c in range(40) for r in range(10) if sky[r][c]]
lim=[]
for c in range(40):
    n=0
    while n<10 and sky[n][c]: n+=1
    lim.append(n)
tab('aulim',lim); tab('ausin',[round(127*math.sin(i*math.pi/128)) for i in range(256)])
tab('ramp',[0]*16+[6,4,4,14,14,3,3,13,1]+[0]*23)       # index = row - height + 24
# 5 x 7 font, lines doubled. One font pixel = one multicolour pixel.
# --- text
F5={'n':'00000 00000 11110 10001 10001 10001 10001','i':'00100 00000 01100 00100 00100 00100 01110','g':'00000 00000 01111 10001 01111 00001 01110','h':'10000 10000 11110 10001 10001 10001 10001','t':'01000 01000 11110 01000 01000 01001 00110',
 's':'00000 00000 01111 10000 01110 00001 11110','f':'00110 01001 01000 11100 01000 01000 01000','o':'00000 00000 01110 10001 10001 10001 01110','d':'00001 00001 01111 10001 10001 10001 01111','m':'00000 00000 11010 10101 10101 10101 10001','r':'00000 00000 10110 11001 10000 10000 10000','.':'00000 00000 00000 00000 00000 00000 01000',' ':'00000 '*7}
def text(l,s,row,col):
    px_={}
    x=0
    for ch in s:
        for j,b in enumerate(F5[ch].split()):
            for i,v in enumerate(b):
                if v=='1': px_[(x+i,2*j)]=px_[(x+i,2*j+1)]=1
        x+=6 if ch not in ' .' else 4
    n=(x+3)//4; by=[]
    for c in range(n):
        for y in range(16): by.append(sum(0xc0>>(2*i) for i in range(4) if (c*4+i,y) in px_))
        for r in (0,1): assert sky[row+r][col+c],(s,row+r,col+c)
    tab(l,by,16); out.append('%s_n = %d\n%s_a = $%04x'%(l,n,l,0xe000+row*320+col*8))
text('title','night shift',1,9); text('morn','good morning',1,8)
# Moon path (parabola) and bridge height table.
# --- moon path
tab('moony',[round(58+((x-230)/170)**2*70) for x in range(60,344)])
tab('arch',[174-max(0,round(8-((x+190+12-27-219.5+0)/44)**2*8)) for x in range(100)])
# Water scroll sine, snow sway (-1/0/+1), 256 random bytes.
# --- water sines
tab('wsin',[round(3+2.4*math.sin(i*math.pi/32)+.6*math.sin(i*math.pi/16+1)) for i in range(256)]); tab('sway',[1 if i%16==3 else 255 if i%16==11 else 0 for i in range(256)])
tab('rnd',[random.randrange(256) for _ in range(256)])
# Clock hands pre-drawn: 60 minute shapes and 60 hour shapes, 63 bytes each.
# --- clock hands: 60 positions each, 21 rows of 3 bytes, centre between pixels 11 and 12
def hand(q,l,w):
    s=[[0]*24 for _ in range(21)]
    for k in range(-4,l*4+1):
        d=k/4; x=11.5+math.sin(q)*d; y=10-math.cos(q)*d
        for o in ([0] if w==1 else [-.5,.5]): 
            xx=int(math.floor(x+.5+o*math.cos(q))); yy=int(math.floor(y+.5+o*math.sin(q)))
            if 0<=xx<24 and 0<=yy<21: s[yy][xx]=1
    return [sum(s[y][b*8+i]<<(7-i) for i in range(8)) for y in range(21) for b in range(3)]
for i in range(60): tab('hm%d'%i if i else 'hm',hand(i*math.pi/30,9,1)); 
for i in range(60): tab('hh%d'%i if i else 'hh',hand(i*math.pi/30,6,2))
# Sprites, 64 bytes each, placed at $c400. Numbers below = position in this list.
# --- sprites at $c400
spr=[]
def ascii_(s,w=24):
    L=[l.ljust(w,'.') for l in s.strip('\n').split('\n')]; L=['.'*w]*(21-len(L))+L; assert len(L)==21,len(L)
    for part in range(w//24):
        b=[]
        for l in L:
            for k in range(3): b.append(sum((l[part*24+k*8+i]=='#')<<(7-i) for i in range(8)))
        spr.append(b+[0])
# pic(f): draw with PIL into a 1 bit image (48 wide = two sprites).
def pic(f,w=24):
    from PIL import Image, ImageDraw
    im=Image.new('1',(w,21)); f(ImageDraw.Draw(im)); q=im.load(); ascii_('\n'.join(''.join('#' if q[x,y] else '.' for x in range(w)) for y in range(21)),w)
spr.append([0]*64)                                                   # 0 clock hands, built at run time
def craters(d): d.ellipse((6,4,10,8),fill=1); d.ellipse((13,9,17,12),fill=1); d.ellipse((8,13,10,15),fill=1); d.ellipse((14,3,15,4),fill=1); d.point([(5,11),(12,17),(17,7),(11,7)],fill=1)
pic(craters); pic(lambda d: d.ellipse((2,0,21,20),fill=1))           # 1 craters 2 moon
def shoot(d):
    d.line((3,17,20,8),fill=1); d.line((2,17,8,15),fill=1); d.rectangle((2,16,4,18),fill=1)
pic(shoot)                                                           # 3 star
cat0='''
..................#..#..
..................####..
.#................#.##..
#.................#####.
#......##########.###...
.#..################....
..##################....
....################....
....################....
'''
legs=['....###........####.....\n....##.#.......##.#.....\n...##...#.....##...#....\n..##....##...##....##...','....###........####.....\n.....##.........##......\n.....###........###.....\n.....#.##.......#.##....','....###........####.....\n.....##.........##......\n.....##.........##......\n.....###........###.....','....###........####.....\n.....##.........###.....\n....##.#.......##.#.....\n....##.##......##.##....']
for l in legs: ascii_(cat0+l)                                        # 4-7 cat walks
ascii_('''
.........#..#...........
.........####...........
.........####...........
.........###............
........####............
.......######...........
.......######...........
......#######...........
......#######...........
......#######..#........
......########..#.......
......#########.#.......
......############......''')                                         # 8 cat sits
def bike(k):
    def f(d):
        d.ellipse((4,10,14,20),outline=1); d.ellipse((26,10,36,20),outline=1)
        d.line((9,15,16,15),fill=1); d.line((16,15,14,9),fill=1); d.line((14,9,28,9),fill=1); d.line((16,15,28,9),fill=1); d.line((28,7,31,15),fill=1); d.line((28,7,32,6),fill=1); d.line((9,15,14,9),fill=1)
        d.line((14,8,20,2),fill=1,width=3); d.line((20,4,29,7),fill=1); d.ellipse((19,-3,24,2),fill=1)         # rider
        a=k*math.pi/2; fx,fy=16+3*math.cos(a),15+3*math.sin(a); d.line((14,8,19,10),fill=1,width=2); d.line((19,10,fx,fy),fill=1)
        fx,fy=16-3*math.cos(a),15-3*math.sin(a); d.line((19,9,fx,fy),fill=1)
        d.rectangle((33,5,41,9),outline=1); d.line((33,7,41,7),fill=1)                                       # bread box
        x=9+4*math.cos(a+.5); y=15+4*math.sin(a+.5); d.line((9,15,x,y),fill=1); d.line((31,15,x+22,y),fill=1)
    return f
for k in range(4): pic(bike(k),48)                                   # 9-16
def bird(k): return lambda d: (d.line((8,10-k*3,11,10),fill=1),d.line((12,10,15,10-k*3),fill=1),d.point([(7,10-k*4),(16,10-k*4),(11,11),(12,11)],fill=1))
for k in (1,0,-1): pic(bird(k))                                      # 17-19
open('build/sprites.bin','wb').write(bytes(sum(spr,[])))
open('build/data.asm','w').write('\n'.join(out)+'\n'); print('windows',NW,'events',len(ev),'sprites',len(spr),'bars',nbar)
