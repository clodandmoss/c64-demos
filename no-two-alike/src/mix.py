# mix.py : checks a recording: start, peak, clipped samples, then per 4 bars
# the level of left and right and the energy in five frequency bands (dB).
"""Level left and right per 4 bars, bands, clipping: mix.py file"""
import sys, scipy.io.wavfile as w,numpy as np
from scipy.signal import welch
r,d=w.read(sys.argv[1]); d=d/32768.; db=lambda x:20*np.log10(x+1e-6)
e=np.abs(d).max(1); st=np.argmax(e>.01); B=132*19656/985248; print('start %.2f peak %.2f clipped %d; bands 30 120 500 2000 6000 14000'%(st/r,e.max(),(e>.99).sum()))  # one bar = 132 PAL frames of 19656 cycles
for b in range(0,84,4):
    s=d[int(st+b*B*r):int(st+(b+4)*B*r)]
    if len(s)<r: break
    s=s-s.mean(0); f,p=welch(s.sum(1),r,nperseg=8192); q=[10*np.log10(p[(f>=a)&(f<z)].sum()*f[1]+1e-12) for a,z in ((30,120),(120,500),(500,2000),(2000,6000),(6000,14000))]
    print('bar %3d L%5.1f R%5.1f pk%.2f | '%(b,*db(s.std(0)),abs(s).max())+' '.join('%4.0f'%x for x in q))
