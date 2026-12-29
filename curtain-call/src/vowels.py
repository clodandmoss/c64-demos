# vowels.py : checks a board recording: finds where the song starts by
# correlating loudness, then prints per long sound the spectrum of both
# channels in 300 Hz bands next to its three target formants.
"""Spectrum of each long sound in a take against its target, 300 Hz bands from 100 Hz, both channels. vowels.py take.wav [events]"""
import sys, numpy as np, scipy.io.wavfile as w
from score import compile_, PH
r,d=w.read(sys.argv[1]); d=d/32768.; syl,ev=compile_(); t=0; T=[]
for p,k,s in ev: T.append((t,p,k)); t+=k  # (start frame, sound, length) of every event
N=int(sys.argv[2]) if len(sys.argv)>2 else 300; FR=r/50.12; e=np.array([d[int(i*FR):int((i+1)*FR)].std() for i in range(int(len(d)/FR))]); e=np.log(e+1e-3); seen={}
want=np.concatenate([np.full(k,1. if PH[p][3]>0 else 0.) for t,p,k in T[:N]])                       # find the song: voiced sounds are loud
fit=[np.corrcoef(want[:len(e)-o],e[o:o+len(want)])[0,1] if len(e)-o>1500 else -1 for o in range(700)]; sh=int(np.argmax(fit)); print('song starts at %.2f s, fit %.2f'%(sh/50.12,max(fit)))  # best offset = largest correlation
for (t,p,k) in T[:N]:
    if k<12 or PH[p][3]==0 or int((t+sh+k)*r/50.12)>len(d): continue
    a=d[int((t+sh+6)*r/50.12):int((t+sh+k-1)*r/50.12)]; f=np.fft.rfftfreq(len(a),1/r)
    for c in (0,1):
        s=np.abs(np.fft.rfft(a[:,c]*np.hanning(len(a))))**2; seen.setdefault(p,([],[]))[c].append([s[(f>=lo)&(f<lo+300)].sum() for lo in range(100,3400,300)])
print('                          '+' '.join('%4d'%(lo+150) for lo in range(100,3400,300)))
for p,(a,b) in seen.items():
    for c,x in enumerate((a,b)): x=10*np.log10(np.mean([np.array(q)/max(q) for q in x],0)); print('%-3s F %4d %4d %4d | %s  %s'%(p,*PH[p][:3],'LR'[c],' '.join('%4d'%v for v in x)))
