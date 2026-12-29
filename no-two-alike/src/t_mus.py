# Test: CPU cycles of one p_play call over the whole tune, mean and maximum per
# 4 bars. Needs build/tune.prg from music.sh.
"""Cycles of the player per frame over the whole tune"""
import ctypes, numpy as np
L=ctypes.CDLL('build/sim6502.so'); M=(ctypes.c_uint8*65536).in_dll(L,'M'); L.run.restype=ctypes.c_long
b=open('build/tune.prg','rb').read(); a=b[0]|b[1]<<8; M[a:a+len(b)-2]=list(b[2:]); L.run(a,10**6)  # load and call p_init ($6000), then p_play ($6003) once per frame
c=np.array([L.run(a+3,10**6) for _ in range(84*132)])
for i in range(0,84,4): s=c[i*132:(i+4)*132]; print('bar %3d avg %5d max %5d'%(i,s.mean(),s.max()),end='  ' if i%16<12 else '\n')
print('\nbytes',len(b))
