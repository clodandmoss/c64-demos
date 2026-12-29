#!/usr/bin/env python3
# NOTE: draws the picture as 160 x 200 pixel pairs and marks which cells are
# which window, wall class or sky. data.py imports these arrays. Run directly it only
# writes a preview PNG (build/gfx.asm named above is not written).
"""Draw the canal: multicolour bitmap, class maps, reflection. Writes build/gfx.asm and build/preview.png"""
import random, math, sys
random.seed(23)
W,H = 160,200
P = [[0]*W for _ in range(H)]            # pair per pixel: 0 raster 1 glass 2 wall 3 trim
wall = [[0]*40 for _ in range(25)]       # wall class
win = [[0]*40 for _ in range(25)]        # window number, 0 = none
WINS = []                                # (col,row,w,h,kind)
# Drawing helpers. x in multicolour pixels (0..159), y in lines.
def px(x,y,v):
    if 0<=x<W and 0<=y<H: P[y][x]=v
def rect(x,y,w,h,v):
    for j in range(y,y+h):
        for i in range(x,x+w): px(i,j,v)
def cells(c,r,w,h,k):
    for j in range(r,r+h):
        for i in range(c,c+w):
            if 0<=i<40 and 0<=j<25: wall[j][i]=k
Q = 18*8        # quay line     # quay height in pixels
# A window occupies whole character cells, because colour is per cell.
def window(c,r,w,h,kind=0,arch=False,shut=False):
    """Glass over w x h cells, white frame, sash bars"""
    n = len(WINS)+1; WINS.append((c,r,w,h,kind))
    for j in range(r,r+h):
        for i in range(c,c+w): win[j][i]=n
    x,y = c*4,r*8; ww,hh = w*4,h*8
    if w==1: rect(x+0,y+1,4,hh-2,3); rect(x+1,y+2,3,hh-4,1); gx=x+1; gw=3
    else: rect(x+0,y+1,ww,hh-2,3); rect(x+1,y+2,ww-2,hh-4,1); gx=x+1; gw=ww-2
    for i in range(gx,gx+gw): px(i,y+hh//2-1,3)
    if w>1:
        for j in range(y+2,y+hh-2): px(x+ww//2,j,3) if ww%8==0 or 1 else 0
        for i in range(gx,gx+gw): px(i,y+2+(hh-4)//4,3) if h>1 else 0
    if arch: px(x,y+1,2); px(x+ww-1,y+1,2)
def snow(prof,x0,x1):
    """White rim on top of an outline"""
    for x in range(x0,x1):
        y = prof(x)
        if y is not None: px(x,y,3); px(x,y+1,3)
# One house: column, width, first straight wall row, gable shape, wall class,
# windows as (col, row, w, h, kind), door column.
def house(c,w,top,gable,k,wins,door=None):
    """c,w in cells, top = row where the straight wall starts"""
    x0,x1 = c*4,(c+w)*4; cells(c,0,w,18,k); mid=(x0+x1)/2-.5; yb=top*8
    rect(x0,yb,x1-x0,Q-yb,2)
    half=(x1-x0)/2
    # h_at(x) = top line of the gable at pixel column x.
    def h_at(x):
        d=abs(x-mid)
        if gable=='step': return yb-int((half-d)//3)*6-2 if d<half else yb
        if gable=='spout': return yb-int((half-d)*1.9)
        if gable=='bell':
            n=half*.42; return yb-26 if d<n*.6 else yb-24 if d<n else yb-int(18*math.exp(-(d-n)/2.6))
        if gable=='neck': return (yb-26+int(d*1.2) if d<half*.5 else yb-int(8*max(0,1-(d-half*.5)/(half*.45))))
        return yb-4
    for x in range(x0,x1):
        for y in range(max(0,h_at(x)),yb): px(x,y,2)
    if gable=='flat':
        rect(x0,yb-1,x1-x0,1,3); rect(x0,yb-4,x1-x0,1,3)
    if gable=='neck':
        for x in range(x0,x1):
            if abs(x-mid)>half*.5: px(x,yb,3)
    snow(h_at,x0,x1)
    # hoist beam and attic light
    m=int(mid)
    for a in wins: window(c+a[0],a[1],a[2],a[3],a[4],*(a[5:]))
    if door is not None:
        d=(c+door)*4; rect(d,Q-15,4,15,3); rect(d+1,Q-14,2,3,1); rect(d+1,Q-10,2,10,2)
# --- back row: tower first
tx=26
cells(tx-1,0,6,18,7)
# Tower with spire, lantern and a round clock face.
def tower(c):
    x=c*4
    rect(x,8*5,16,Q-40,2); rect(x-1,8*8,18,2,3); rect(x-1,8*5,18,1,3)
    rect(x+2,8*3,12,16,2); rect(x+1,8*3,14,1,3)                       # lantern
    for i in (4,8): rect(x+i,8*3+4,2,9,0)
    # This loop and the one at "for a in range(12)" do nothing (leftovers).
    for j in range(20): w=max(1,int(6-j*.35)) if 0 else 0
    for j in range(24):                                              # spire
        w = 5 if j>18 else 4 if j>14 else 2 if j>8 else 1
        rect(x+8-w,j,2*w,1,2)
    rect(x+7,0,2,1,3)
    for j,w in ((19,5),(15,4),(9,2)): rect(x+8-w,j,2*w,1,3)
    cy=8*6+4                                                         # clock face, 24 hires pixels wide
    for j in range(-11,12):
        for i in range(-6,6):
            d=((i+.5)*2)**2+j*j
            if d<=132: px(x+8+i,cy+j,3 if d>84 else 1)
    for a in range(12):
        q=a*math.pi/6
    for j in range(9,18,3): rect(x+3,8*j+3,2,12,0 if 0 else 1); rect(x+11,8*j+3,2,12,1)
tower(tx)
CLOCK=[(tx+1,5),(tx+2,5),(tx+0,5),(tx+3,5),(tx+0,6),(tx+1,6),(tx+2,6),(tx+3,6),(tx+0,7),(tx+1,7),(tx+2,7),(tx+3,7)]
# --- houses. windows: (col,row,w,h,kind)
house(0,4,7,'step',0,[(0,8,1,2,0),(1,8,1,2,0),(2,8,1,2,0),(3,8,1,2,0),(0,11,1,2,0),(1,11,1,2,0),(2,11,1,2,0),(3,11,1,2,0),(0,14,2,2,0)],3)
house(4,5,6,'neck',1,[(0,7,1,2,0),(2,7,1,2,0),(4,7,1,2,0),(0,10,1,2,0),(2,10,1,2,0),(4,10,1,2,0),(0,13,1,2,0),(2,13,1,2,0),(4,13,1,2,0),(1,16,2,1,0)],4)
house(9,4,8,'spout',2,[(0,9,2,2,0),(2,9,2,2,0),(0,12,2,2,0),(2,12,2,2,0),(1,6,2,1,0),(0,15,2,2,0)],3)
house(13,5,5,'flat',3,[(0,6,1,2,0),(2,6,1,2,0),(4,6,1,2,0),(0,9,1,2,0),(2,9,1,2,0),(4,9,1,2,0),(0,12,1,2,0),(2,12,1,2,0),(4,12,1,2,0),(2,15,2,2,0)],0)
house(18,4,7,'bell',4,[(0,8,1,2,0),(1,8,1,2,0),(2,8,1,2,0),(3,8,1,2,0),(0,11,2,2,0),(2,11,2,2,0),(0,14,2,2,0)],3)
house(33,3,8,'spout',5,[(0,9,1,2,0),(1,9,1,2,0),(2,9,1,2,0),(0,12,1,2,0),(1,12,1,2,0),(2,12,1,2,0),(0,15,1,2,0)],2)
house(36,4,6,'step',6,[(0,7,2,2,0),(2,7,2,2,0),(0,10,2,2,0),(2,10,2,2,0),(0,13,2,2,0),(2,13,2,2,0)],1)
# --- low houses far behind the bridge
BACK=[]
for c,w,top in ((22,4,12),(30,3,11)):
    cells(c,0,w,18,7) if c!=22 else cells(c,0,w,18,7); rect(c*4,top*8,w*4,Q-top*8,2); snow(lambda x: top*8,c*4,(c+w)*4)
    for r in range(top+1,16,2):
        for i in range(w): (rect((c+i)*4+1,r*8+2,2,4,1), BACK.append((c+i,r))) if (i*7+r*3)%4 else 0
# --- bridge over the side canal, cells 22..32
bx0,bx1=22*4,33*4; bm=(bx0+bx1)/2-.5; R=(bx1-bx0)/2
def deck(x): return Q-8+int(((x-bm)/R)**2*8)
for x in range(bx0,bx1):
    for y in range(deck(x),Q+8): px(x,y,2)
    px(x,deck(x),3); px(x,deck(x)+1,3)
for y in range(Q-4,Q+8):
    for x in range(bx0,bx1):
        d=((x-bm)/(R*.72))**2+((Q+8-y)/12.)**2
        if d<1: px(x,y,0)
cells(22,17,11,2,8)
LAMPS=[]
for k in range(9):                                                  # bulbs on the arch
    a=math.pi*(k+.35)/8.7; x=int(bm+math.cos(a)*R*.74); y=int(Q+8-math.sin(a)*13.2)
    rect(x,y,2,2,1); LAMPS.append((x//4,y//8))
for x in range(bx0+2,bx1-1,5):                                       # railing
    for j in range(5): px(x,deck(x)-1-j,2)
for x in range(bx0,bx1): px(x,deck(x)-6,2) if 0<=x else 0
# --- quay
for c in list(range(0,22))+list(range(33,40)): cells(c,18,1,1,8); rect(c*4,Q,4,8,2); rect(c*4,Q,4,2,3)
for x in list(range(0,88))+list(range(132,160)):
    if x%7==3: rect(x,Q+4,1,4,0)
# --- street lamps with cold light, bikes
SL=[]
def lamp(c):
    x=c*4+1; rect(x,Q-26,1,26,2); rect(x-1,Q-31,3,5,1); rect(x-1,Q-32,3,1,3); SL.append((c,(Q-31)//8))
def cellfix(c,r): win[r][c]=0
# Reflection: lines 152..199 mirror the picture at half height, trim is dropped
# or turned into wall, and short gaps make ripples.
# --- reflection, half height, streaked
rwin=[[0]*40 for _ in range(25)]
for r in range(19,25):
    for c in range(40):
        a=[win[u][c] for u in (17-(r-19)*2,16-(r-19)*2) if win[u][c]]; rwin[r][c]=a[0] if a else 0
        wall[r][c]=9
for y in range(152,200):
    drift = 0 if y<160 else int(1.4*math.sin(y*.9))  # drift is computed but not used
    s=151-(y-152)*2
    for x in range(W):
        v=P[max(0,s)][x]
        if v==3: v=2 if s<150 else 0
        if y%4==3 and (x*3+y*5)//11%3: v=0
        if y%8==1 and (x+y*7)//13%2: v=0
        P[y][x]=v
for r in range(25):
    for c in range(40):
        used={P[y][x] for y in range(r*8,r*8+8) for x in range(c*4,c*4+4)}
sky=[[1 if r<18 and all(P[y][x]==0 for y in range(r*8,r*8+8) for x in range(c*4,c*4+4)) else 0 for c in range(40)] for r in range(25)]  # a sky cell is one that contains only background pixels
# sky height per pixel column: first drawn line
top=[next((y for y in range(H) if P[y][x]),Q) for x in range(W)]
if __name__=='__main__':
    from PIL import Image
    PAL=[(0,0,0),(255,255,255),(129,51,56),(117,206,200),(142,60,151),(86,172,77),(46,44,155),(237,241,113),(142,80,41),(85,56,0),(196,108,113),(74,74,74),(123,123,123),(169,255,159),(112,109,235),(178,178,178)]
    night=len(sys.argv)<2 or sys.argv[1]!='day'
    wc=[0,0,9,0,11,0,9,11,11,0] if night else [2,9,8,15,12,5,10,12,11,6]
    im=Image.new('RGB',(320,200)); q=im.load(); lit={n:random.choice([7,7,8,0,7,3]) for n in range(1,len(WINS)+1)}
    for y in range(H):
        bg=(0 if y<30 else [0,6][(y//2)%2] if y<50 else 6 if y<110 else [6,4][(y//2)%2]) if y<152 else ([6,0][(y//2)%2] if y<176 else 0)
        if not night: bg=(14 if y<50 else [14,3][(y//2)%2] if y<70 else 3 if y<110 else 1) if y<152 else (14 if y<176 else 6)
        for x in range(W):
            r,c=y//8,x//4; v=P[y][x]; w=(win if r<19 else rwin)[r][c]
            col=[bg,(lit[w] if w else 7) if night else (6 if w else 7),wc[wall[r][c]],(12 if night else 1)][v]
            if r>=19 and v==1 and night: col={7:8,8:9,3:14,0:0}[col]
            if r>=19 and v==2: col=0 if night else 11
            q[x*2,y]=q[x*2+1,y]=PAL[col]
    im.resize((960,600),0).save('build/preview%s.png'%('' if night else '_day')); print(len(WINS),'windows')
