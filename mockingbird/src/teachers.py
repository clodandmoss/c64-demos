# teachers.py : the pool of desktop sounds, loaded mono 48 kHz through ffmpeg.
# As a script: prints length and loudness and draws spectrograms. load() and
# spec() are used by cut.py and look.py.
"""The sounds to learn: mono, 48000, cut to where they are. build/t_NAME.wav and a picture"""
import subprocess, numpy as np, wave
from PIL import Image
D = '/usr/share/sounds/freedesktop/stereo/'; L = [('bell', 'bell.oga'), ('camera', 'camera-shutter.oga'), ('phone', 'phone-incoming-call.oga'), ('busy', 'phone-outgoing-busy.oga'), ('message', 'message.oga'), ('trash', 'trash-empty.oga'), ('alarm', 'alarm-clock-elapsed.oga'), ('drop', 'audio-volume-change.oga'), ('login', 'service-login.oga'), ('voice', 'audio-channel-front-center.oga'), ('complete', 'complete.oga'), ('added', 'device-added.oga'), ('instant', 'message-new-instant.oga'), ('info', 'dialog-information.oga')]
def load(f):
    r = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', D+f, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout; return np.frombuffer(r, '<f4').copy()
def spec(x, n=2048, hop=480):           # magnitude spectrogram
    x = np.pad(x, (n//2, n//2)); w = np.hanning(n); return np.array([abs(np.fft.rfft(x[i:i+n]*w)) for i in range(0, len(x)-n, hop)])
if __name__ == '__main__':
    ims = []
    for n, f in L:
        x = load(f); on = np.nonzero(abs(x) > .02*abs(x).max())[0]; print('%-9s %.2f s, sound from %.2f to %.2f, peak %.2f' % (n, len(x)/48000, on[0]/48000, on[-1]/48000, abs(x).max())); s = spec(x[:48000*3])[:, :340]; s = np.log10(s+1e-3); s = (s-s.max()+3.5)/3.5; ims.append(Image.fromarray((np.clip(s, 0, 1)*255).astype('u1').T[::-1]).resize((min(620, s.shape[0]*2), 170)))
    o = Image.new('L', (1260, 180*-(-len(ims)//2)), 60)
    for i, p in enumerate(ims): o.paste(p, (i % 2*630, i//2*180))
    o.save('rec/teachers.png')
