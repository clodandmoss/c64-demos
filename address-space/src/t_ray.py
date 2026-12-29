"""Render views with the 6502 code in the simulator, draw what the screen memory says, count cycles"""
# NOTE: test of ray.asm in the small simulator (build/sim6502.so, compiled
# from sim6502.c). Renders 8 camera positions, prints cycles, writes build/r1.png.
# Uses nightshift.prg as sample memory to look at.
import ctypes, re, subprocess, sys, math, numpy as np
from core import PAL, G as _; from PIL import Image
subprocess.check_call('python3 tables.py && 64tass -q -a -C -Wno-portable -o build/t_ray.prg -l build/t_ray.sym -L build/t_ray.lst t_ray.asm',shell=True)
L = ctypes.CDLL('build/sim6502.so'); M = (ctypes.c_uint8*65536).in_dll(L,'M'); L.run.restype = ctypes.c_long; BAD = ctypes.c_int.in_dll(L,'BAD')
# load a PRG into simulator memory
def load(f): b = open(f,'rb').read(); a = b[0]|b[1]<<8; M[a:a+len(b)-2] = list(b[2:]); return a+len(b)-2
M[0x4800:0x8000] = list(open('../../nightshift/nightshift.prg','rb').read()[2+0x4000:2+0x4000+0x3800]); end = load('build/t_ray.prg'); print('code+tables to $%04x'%end)
ch = np.unpackbits(np.frombuffer(open('build/chars.bin','rb').read(),np.uint8)).reshape(-1,8,8)
# turn screen bytes into an image the way extended colour mode would show them
def pic(scr, sky, fg, cls, rows=19):
    P = np.array(PAL); im = np.zeros((rows*8,320,3),np.uint8)
    for r in range(rows):
        for c in range(40):
            v = M[scr+r*40+c]; k = v>>6; im[r*8:r*8+8,c*8:c*8+8] = np.where(ch[v&63][:,:,None]>0,P[fg[r]],P[sky[r] if k == 0 else cls[k-1]])
    return im
S = [([0,0,0,0,0,6,6,4,2,10,2,4,6,6,0,0,0,0,0],[3]*4+[14]*3+[4]*2+[10]*3+[10]*2+[4]*5,(6,11,0)),([0]*4+[9,9,2,8,10,7,8,2,9]+[0]*6,[1]*2+[3]*17,(2,6,0))]
if __name__ == '__main__':
    V = [(0x40+.75,0x46+.75,64,60),(0x40+.75,0x4a+.75,76,90),(0x90+.75,0x4c+.75,64,130),(0x21+.75,0x62+.75,2,100),(0x21+.75,0x62+.75,130,100),(0x21+.75,0x62+.75,200,80),(0x20+.2,0x1c+.75,40,120),(0x80+.75,0x12+.75,20,200)]
    ims = []
    # zero page pokes: $02/$03 cax, $04/$05 cay, $06 heading, $07 height, $08 horizon,
    # $45 farr
    for i,(x,y,a,h) in enumerate(V):
        M[2] = int(x%1*256); M[3] = int(x); M[4] = int(y%1*256); M[5] = int(y); M[6] = a; M[7] = h; M[8] = 72; M[0x45] = 13
        k = L.run(0x1000,10**6); print((hex(int(x)),hex(int(y)),a,h),'cycles',k,'' if k > 0 and not BAD.value else 'BAD %x'%BAD.value); ims.append(pic(0x400,*S[1 if i>3 else 0]))
    im = np.vstack([np.hstack(ims[i:i+4]) for i in (0,4)]); Image.fromarray(im).resize((im.shape[1]*9//8,im.shape[0]*9//8)).save('build/r1.png')
