# pairs.py : writes each teacher and the board's version as two FLAC files of
# equal level (rec/pairs/, copied to the piece's pairs/ folder).
"""Each sound twice, for listening: rec/pairs/NAME-room.flac as it was in the room, NAME-chip.flac from the board (after scores.py)"""
import subprocess, os
from ear import *
os.makedirs('rec/pairs', exist_ok=True)
def put(x, n): x = np.r_[np.zeros(2400), x, np.zeros(4800)].astype('f4'); subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '48000', '-ac', '1', '-i', '-', '-sample_fmt', 's16', '-c:a', 'flac', 'rec/pairs/%s.flac' % n], input=x.tobytes(), check=True)  # write flac with a little silence around
r = lambda x: np.sqrt((x**2).mean())
for n in NAMES:
    a = T[n][:-4096]; b = np.fromfile('build/%s-ear-left.f32' % n, '<f4'); g = .16/max(r(a), .05); a, b = a*g, b*g*r(a)/r(b); m = max(abs(a).max(), abs(b).max(), .9)/.9; put(a/m, n+'-room'); put(b/m, n+'-chip'); print(n, '%.2f s, peak room %.2f chip %.2f' % (len(a)/48000, abs(a/m).max(), abs(b/m).max()))
