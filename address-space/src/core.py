# NOTE: Python model of the picture, made to try the look before the 6502
# version. It is not part of the build. t_ray.py imports PAL from it. Note that
# importing it loads ../../nightshift/nightshift.prg as sample memory.
"""Look prototype: the same ray march as the 6502 will do. proto.py out.png"""
import math, sys, numpy as np
from PIL import Image
PAL=[(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]
# M = 64 KB sample memory
M=np.zeros(65536,int)
def load(f):
    b=open(f,'rb').read(); a=b[0]|b[1]<<8; M[a:a+len(b)-2]=list(b[2:])
load('../../nightshift/nightshift.prg'); rng=np.random.default_rng(1); M[0:512]=rng.integers(0,256,512)
ROWS=19; HZ=9*8
# glyphs
G=np.zeros((64,8,8),int)
for k in range(1,9): G[k,8-k:,:]=1
for n in range(16):
    for b in range(4):
        x=1+4*(b&1); y=1+4*(b>>1)
        if n>>(3-b)&1: G[16+n,y:y+2,x:x+2]=1
        if n>>(3-b)&1: G[32+n,y+1,x+1]=1
G[48,7,::4]=1; G[49]=0; G[49,3,3]=1
# one column = one ray; same front/side/street logic as ray.asm, in floating point
def render(cx,cy,ang,h,sky,cls,fgr,FAR=12,F=230.):
    scr=np.zeros((ROWS,40),int); cl=np.zeros((ROWS,40),int)
    dx,dy=math.cos(ang),math.sin(ang); px,py=-dy*.66,dx*.66
    for c in range(40):
        u=(c-19.5)/20; rx,ry=dx+px*u,dy+py*u
        maj=abs(ry)>abs(rx)
        a0,b0,ra,rb=(cy,cx,ry,rx) if maj else (cx,cy,rx,ry)   # a = major
        s=1 if ra>0 else -1; dt=1/abs(ra); sl=rb*dt            # b per unit of a
        yb=ROWS*8; pend=None
        n=math.floor(a0) if s>0 else math.ceil(a0-.5)
        def hit(a,b,t,side):
            nonlocal yb,pend
            v=M[((a&255)<<8|(b&255)) if maj else ((b&255)<<8|(a&255))]
            if v==0: return
            t=max(t,.06); y=HZ-(v-h)/100*F/t; base=HZ+h/100*F/t
            y=int(min(max(y,0),ROWS*8)); base=int(min(base,ROWS*8))
            if base<yb:                      # ground between
                for r in range((base+7)//8,(yb+7)//8): scr[r,c]=48 if r>9 else 0; cl[r,c]=0
                yb=base//8*8+8 if base&7 else base
            if y>=yb: return
            k=1 if t>6 else (2 if side else 3)
            r0=(yb-1)//8; rt=y//8; cr=8-(y&7)
            if pend is not None and rt<pend: cl[pend,c]=k
            ch=(v>>4 if c&1 else v&15)+(16 if t<5 else 32)
            for r in range(r0,rt-1,-1): scr[r,c]=ch; cl[r,c]=k
            if y>0: scr[rt,c]=cr; cl[rt,c]=0; pend=rt
            yb=rt*8
        for i in range(FAR+1):
            a=n+i*s; tf=((a if s>0 else a+.5)-a0)*s*dt; bf=b0+sl*((a if s>0 else a+.5)-a0)*1.0*(1 if True else 0) if False else b0+rb*tf
            fr=bf-math.floor(bf); inside=fr<.5
            if tf>0 and inside: hit(a,math.floor(bf),tf,0); 
            else:
                te=tf+.5*dt; be=b0+rb*te; ts=None
                b1=b0 if tf<0 else bf; t0=max(tf,0)
                if rb>0:
                    e=math.floor(b1)+1 if (b1-math.floor(b1))>=.5 else None
                    if e is not None and be>=e: ts=(e-b0)/rb; bi=e
                elif rb<0:
                    e=math.floor(b1)+.5 if (b1-math.floor(b1))>=.5 else None
                    if e is not None and be<=e: ts=(e-b0)/rb; bi=math.floor(b1)
                if ts is not None and ts>0: hit(a,bi,ts,1)
            if yb<=0: break
        for r in range(10,(yb+7)//8): scr[r,c]=48
    im=np.zeros((ROWS*8,320,3),np.uint8); P=np.array(PAL)
    for r in range(ROWS):
        for c in range(40):
            bg=P[sky[r]] if cl[r,c]==0 else P[cls[cl[r,c]-1]]
            im[r*8:r*8+8,c*8:c*8+8]=np.where(G[scr[r,c]][:,:,None]>0,P[fgr[r]],bg)
    return im
