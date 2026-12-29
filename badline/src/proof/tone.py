"""tone.py HZ LEVEL OUT: 24 frames of 156 samples, one page each, sine with whole periods"""
# Test tone pages for proof.asm: a sine with a whole number of periods over 24 frames.
import sys,math
hz,lv,out=float(sys.argv[1]),float(sys.argv[2]),sys.argv[3]; fast=len(sys.argv)>4; R=985248/126; N=24*156; k=round(hz*N/R)
f=lambda i,n:max(0,min(255,round(127.5+127.5*lv*math.sin(2*math.pi*k*i/n))))
b=bytearray(56*256)
for i in range(N):
    if fast: b[i//156*256+i%156]=f(2*i,2*N); b[(32+i//156)*256+i%156]=f(2*i+1,2*N)
    else: b[i//156*256+i%156]=f(i,N)
open(out,'wb').write(b if fast else b[:24*256]); print('tone %.2f Hz'%(k*R/N))
