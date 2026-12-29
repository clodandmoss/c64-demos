"""levels.py wav [bar seconds] [first second]: level per hour and loudest peak"""
# Mix check tool: loudness per hour of a recording (10 hours of 16 bars plus intro).
import sys,scipy.io.wavfile as w,numpy as np
r,d=w.read(sys.argv[1]); d=d/32768. if d.dtype!=np.float32 else d; d=d if d.ndim>1 else np.c_[d,d]
# b = seconds per bar: 90 frames at 50.1245 Hz (C64 PAL frame rate). o = start offset.
b=90/50.1245; o=float(sys.argv[2]) if len(sys.argv)>2 else 0; db=lambda x:20*np.log10(x+1e-6)
names=['in']+['%02d'%((23+i)%24) for i in range(10)]
# Steps in blocks of 4 bars; prints left/right RMS in dB and the peak.
for i in range(166//4):
  s=d[int((o+i*4*b)*r):int((o+(i+1)*4*b)*r)]
  if len(s)<r: break
  s=s-s.mean(0); print('%3d L%5.1f R%5.1f pk%.2f'%(i*4,*db(s.std(0)),abs(s).max()),end='  | ' if i%4 else '\n%s '%names[(i+3)//4] if i%4==0 else '')
print()
