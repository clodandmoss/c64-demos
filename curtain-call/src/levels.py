# levels.py : level of left and right per time step, and a spectrogram picture.
"""Level of each channel in steps, and a picture of the tones. levels.py take.wav step out.png"""
import sys, scipy.io.wavfile as w,numpy as np
from scipy.signal import spectrogram
from PIL import Image
r,d=w.read(sys.argv[1]); d=d/32768.; n=float(sys.argv[2]); st=np.argmax(np.abs(d).max(1)>.02); print('start %.1f peak %.2f clipped %d'%(st/r,abs(d).max(),(abs(d)>.99).sum()))
for i in range(int(len(d)/r/n)):
    s=d[int(i*n*r):int((i+1)*n*r)]; s=s-s.mean(0); print('%3d L%5.1f R%5.1f pk%.2f %.2f'%(i*n,*(20*np.log10(s.std(0)+1e-6)),*abs(s).max(0)),end=' | ' if i%5<4 else '\n')
ims=[]
for c in (0,1):
    f,t,p=spectrogram(d[st:,c],r,nperseg=4096,noverlap=3072); q=10*np.log10(p[f<4000]+1e-12)[::-1]; ims.append(np.clip((q+100)*3.2,0,255).astype('u1'))
Image.fromarray(np.vstack([ims[0],np.full((4,ims[0].shape[1]),255,'u1'),ims[1]])).resize((1400,860)).save(sys.argv[3])
