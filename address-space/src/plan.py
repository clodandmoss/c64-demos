"""Flight path, captions and colours. Bars of 112 pictures"""
# NOTE: writes build/path.asm (camera keys) and build/story.asm (captions,
# palettes, wave sine).
import numpy as np, re, sys
# Read the tune symbols to find where the SID shadow registers (sh) are.
S = dict((m[0],int(m[1][1:],16)) for m in re.findall(r'^(\w+)\s*= (\$[0-9a-f]+)',open('build/tune.sym').read(),re.M))
SH = S['sh']; vy = SH>>8; vx = SH&255
E,So,W,No = 0,64,128,192
# Flight keys: (bar, x, y, heading, height). x/y are addresses: x = low byte,
# y = high byte (page). Values may run past 255 or 360 degrees to fix direction.
# bar x y angle(256 = full turn, unwrapped) height
P = [(0,30.75,-13,64+16,235),(4,12.75,-6,64+8,150),(7,4.75,-1.2,64-4,90),(8.3,7,-.27,22,66),(12,70,-.25,13,62),(19,200,-.25,14,70),(20.6,246,-.25,24,80),(21.6,252.75,1.0,70,88),(24,252.75,3.2,96,80),(25.2,249,3.75,116,70),
 (30,150,3.75,114,66),(35,40,3.75,112,72),(36.4,21.5,3.9,86,90),(38,20.75,9,62,110),(40,20.75,14.8,50,100),(41,24,15.75,20,80),(45.5,112,15.75,12,84),(46.8,120.75,17,50,100),(50,120.75,26,66,90),(55,120.75,38,60,110),
 (57,120.75,46,52,170),(60,128,60,40,215),(63,150,70,70,190),(66,130,78,130,150),(69,60,80,150,150),(71,20,88,100,170),(72.5,vx-60,vy-.25,30,120),(75,vx-22,vy-.25,14,64),(79,vx+44,vy-.25,10,60),(80.5,vx+60,vy+1,40,150),
 (83,170.75,vy+14,64,120),(87,170.75,vy+40,64,120),(88.5,160,152,70,120),(91,140,163,64,60),(94,124,172,64,50),(96,124,174,64,70),(98,138,180,64+58,70),(100,136,194,64+120,90),(102,112,194,64+190,120),(103.3,106,196,64+200,150),
 (104.5,8,206.4,256+20,120),(105.5,14,207.75,256+14,70),(111,200,207.75,256+12,70),(112.2,214,212,256+64,150),(113.2,190,222,256+128,235),(114.5,150,220,256+188,250),(117,128,186,256+192,245),(120,128,140,256+192,235),(123,128,84,256+192,225),(125,128,48,256+192,225),(127,128,6,256+192,240),(128,128,0,256+192,250)]
P[40:40] = []
# Smooth monotone interpolation between the keys, one sample per 32 frames.
from scipy.interpolate import PchipInterpolator
K = np.array(P,float); b = K[:,0]; f = PchipInterpolator(b,K[:,1:],axis=0)
CUT = 103.9                                      # jump cut to the chips  # unused: the jump is only in the key list
n = 128*112//32+2; t = np.arange(n)*32/112; q = f(np.minimum(t,128))
if __name__ == '__main__':
    # Wrap to bytes; 6 bytes per key: X lo/hi, Y lo/hi, heading, height.
    q[:,0] %= 256; q[:,1] %= 256; X = np.round(q[:,0]*256).astype(int)&65535; Y = np.round(q[:,1]*256).astype(int)&65535; A = np.round(q[:,2]).astype(int)&255; H = np.clip(np.round(q[:,3]),1,255).astype(int)
    def tab(l,v): return l+'\n'+'\n'.join('        .byte '+','.join(str(int(x)) for x in v[i:i+16]) for i in range(0,len(v),16))+'\n'
    o = 'NKEY = %d\n'%n+tab('path',np.stack([X&255,X>>8,Y&255,Y>>8,A,H],1).ravel()); open('build/path.asm','w').write(o)
    # Captions: "bar.row|line 1|line 2", centred to 40 columns. Lines with # are skipped.
    C = [l.split('|') for l in open('captions.txt').read().split('\n') if l and l[0] != '#']; o = 'caps\n'
    for l in C:
        w,a,*r = l; r = r[0] if r else ''; br,_,rw = w.strip().partition('.'); assert len(a) <= 40 and len(r) <= 40, l
        o += '        .byte %s,%d\n        .text "%s",0\n        .text "%s",0\n'%(br,int(rw or 0),a.center(40).rstrip() if a else '',r.center(40).rstrip() if r else '')
    o += '        .byte 255\n'
    # B maps colour letters to C64 colour numbers.
    # PAL entry: (from bar, 19 sky/ground colours by screen row, ($d022, $d023, $d024),
    # 19 window colours by row, view distance).
    # colours: from bar, sky of 19 rows around the horizon, near front, near side, far, colours of the windows, far rows
    B = dict(k=0,w=1,r=2,c=3,p=4,g=5,b=6,y=7,o=8,n=9,R=10,d=11,m=12,G=13,B=14,l=15)
    PAL = [(0,'kkkkkkkbbdbbkkkkkkk',(6,11,0),'llllllmmmmmdddddddd',13),(8,'kkkkkbbpprpbbkkkkkk',(6,11,0),'ccccBBBpppRRRRRpppp',13),(24,'kkkkddggGGGggddkkkk',(11,9,0),'GGGGGGGgggggggggggg',13),
     (40,'kkkknnroRyornnkkkkk',(2,6,0),'wwccccccccccccccccc',13),(56,'kkkkkbbBBcBBbbkkkkk',(4,6,0),'wwwwyyyyRRRRRppppBB',12),(72,'kkkkpprRRyRrppkkkkk',(4,6,0),'yyyyyyRRRRRRpppppBB',13),
     (88,'kkkkkkkkkkkkkkkkkkk',(11,11,0),'mmmmmmmmmmmdddddddd',13),(94,'kkkkkbbbBBbbbkkkkkk',(6,6,11),'wwwwccccccBBBBbbbbb',13),(104,'kkkkkddmllmddkkkkkk',(11,6,0),'wwwwwllllRRRRrrrrrr',13),(112,'kkkknnroRyornnkkkkk',(2,6,0),'wwccccccccccccccccc',10),(125,'kkkkkkdddddkkkkkkkk',(11,11,0),'lllllllmmmmmmmddddd',9)]
    o += 'palb    .byte '+','.join(str(p[0]) for p in PAL)+',255\n'
    # Store the sky rows as a change list (row, colour).
    for i,(bar,sky,cl,fg,far) in enumerate(PAL):
        s = [B[x] for x in sky]; ch = [(r,s[r]) for r in range(19) if r == 0 or s[r] != s[r-1]]; assert len(ch) <= 16
        o += 'pal%d    .byte %d,%d,%d,%d\n        .byte %s\n        .byte %s,255\n        .byte %s\n'%(i,*cl,far,','.join(str(B[x]) for x in fg),','.join(str(r) for r,_ in ch),','.join(str(c) for _,c in ch))
    o += 'pall    .byte '+','.join('<pal%d'%i for i in range(len(PAL)))+'\npalh    .byte '+','.join('>pal%d'%i for i in range(len(PAL)))+'\n'
    import math; o += tab('wsin',[round(127.5-127.5*math.cos(2*math.pi*i/64)) for i in range(64)])
    open('build/story.asm','w').write(o); print('keys',n,'path bytes',n*6,'story bytes about',sum(len(a[1])+len(a[2] if len(a)>2 else '')+4 for a in C)+len(PAL)*60)
