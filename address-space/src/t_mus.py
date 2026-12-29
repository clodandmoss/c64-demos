"""Cycles of the player per frame over the whole tune"""
# NOTE: calls p_init and then p_play for the whole tune and prints average
# and maximum cycles per frame.
import ctypes, numpy as np
L=ctypes.CDLL('build/sim6502.so'); M=(ctypes.c_uint8*65536).in_dll(L,'M'); L.run.restype=ctypes.c_long
b=open('build/tune.prg','rb').read(); a=b[0]|b[1]<<8; M[a:a+len(b)-2]=list(b[2:]); L.run(a,10**6)
c=np.array([L.run(a+3,10**6) for _ in range(128*112)])
for i in range(0,128,8): s=c[i*112:(i+8)*112]; print('bar %3d avg %5d max %5d'%(i,s.mean(),s.max()),end='  ' if i%32<24 else '\n')
