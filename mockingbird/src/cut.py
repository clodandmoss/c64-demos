# cut.py : takes the eight chosen parts of the sounds, pads them and scales
# them to equal loudness (loudest 40 ms window). Writes build/NAME.f32.
"""The lesson: eight sounds, cut and brought to one loudness. build/NAME.f32"""
import numpy as np
from teachers import load
CUT = [('voice', 'audio-channel-front-center.oga', .03, 1.36), ('phone', 'phone-incoming-call.oga', .02, 1.0), ('camera', 'camera-shutter.oga', .06, .33), ('alarm', 'alarm-clock-elapsed.oga', .26, .92), ('strike', 'message-new-instant.oga', 0, .8), ('blip', 'bell.oga', 0, .14), ('paper', 'trash-empty.oga', 0, 1.0), ('chime', 'complete.oga', .0, 1.0)]  # name, file, start s, length s
F = 48000*19656/985248                                  # samples a picture  # samples per frame
# get: returns (samples, number of pictures)
def get(n):
    _, f, a, l = next(c for c in CUT if c[0] == n); x = load(f)[int(a*48000):int((a+l)*48000)]; k = int(round(l*48000/F)); x = np.pad(x, (0, max(0, int(k*F)+4096-len(x)))); r = max(np.sqrt((x[i:i+1920]**2).mean()) for i in range(0, len(x)-1920, 480)); return (x/r*.55).astype('f4'), k
if __name__ == '__main__':
    for c in CUT: x, k = get(c[0]); x.tofile('build/%s.f32' % c[0]); print(c[0], k, end=' | ')
    print()
