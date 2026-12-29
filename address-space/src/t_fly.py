"""Run the program in the simulator with its chain of raster interrupts. t_fly.py prg sym firstbar bars [trace]
Prints pictures per second per bar, stops at a crash"""
# NOTE: runs the whole program in the simulator. The raster interrupts are
# faked: frame() enters the handler through $fffe, then runs main code for a slice.
import ctypes, re, sys, numpy as np
L = ctypes.CDLL('build/sim6502.so'); M = (ctypes.c_uint8*65536).in_dll(L,'M'); L.frame.restype = ctypes.c_long; L.frame.argtypes = [ctypes.c_long]
r8 = lambda n: ctypes.c_uint8.in_dll(L,n); PC = ctypes.c_uint16.in_dll(L,'PC'); BAD = ctypes.c_int.in_dll(L,'BAD')
S = {m[0]:int(m[1][1:],16) if m[1][0]=='$' else int(m[1]) for m in re.findall(r'^(\w+)\s*= (\$[0-9a-f]+|\d+)',open(sys.argv[2]).read(),re.M)}
b = open(sys.argv[1],'rb').read(); a = b[0]|b[1]<<8; M[a:a+len(b)-2] = list(b[2:]); M[0xdc01] = 255; M[0xdc00] = 255; M[0xd012] = 100
PC.value = S['start']; r8('P').value = 0x24; L.frame(250000)
# one video frame: split into as many slices as there are raster interrupts
# (19656 cycles minus 25 badlines of 42 cycles)
def step():
    n = M[S['hudi']]+2
    for i in range(n): L.frame((19656-25*42)//n-30)
    M[0xdc00] = 255
if __name__ == '__main__':
    # count screen buffer flips = pictures, per bar (112 frames)
    n = int(sys.argv[4])*112; pb = None; cnt = 0; last = M[S['buf']]; f0 = 0; out = []; prev = None
    for f in range(n):
        step(); bb = M[S['buf']]
        if bb != last: cnt += 1; last = bb
        if BAD.value: print('CRASH frame',f,'bar',M[S['bar']],'row',M[S['row']],'pc %04x'%PC.value,'BAD %x'%BAD.value,'cam',M[S['cax']+1],M[S['cay']+1],'sy',M[S['sy']]); break
        if M[S['bar']] != pb:
            if pb is not None: out.append('%d:%.1f'%(pb,cnt/(f-f0)*50.12))
            pb = M[S['bar']]; cnt = 0; f0 = f
        if len(sys.argv) > 5 and f%28 == 0: print(f,M[S['bar']],'cam %02x %02x h%d a%d'%(M[S['cax']+1],M[S['cay']+1],M[S['camh']],M[S['cang']]))
    print('pictures per second by bar:',' '.join(out))
