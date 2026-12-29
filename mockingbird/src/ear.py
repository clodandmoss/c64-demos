# ============================================================================
# ear.py : the board as a function. render() plays register tapes on SID 1
# and SID 3 through play.asm and records the line-in; ear() turns sound into
# 2 x 56 band loudness values per frame, the same measure as practise.c.
# Imported by learn.py, scores.py, pairs.py.
# ============================================================================
"""The real board plays, the line-in listens. Helpers: render(list of tapes left, right) -> sound of each tape"""
import subprocess, time, numpy as np, sys, os
F = 48000*19656/985248; NAMES = 'voice phone camera alarm strike blip paper chime'.split(); GAP = 5; NB = 56  # samples of one PAL frame at 48 kHz; the 8 sounds; 5 silent frames between
T = {n: np.fromfile('build/%s.f32' % n, '<f4') for n in NAMES}  # teacher sounds made by cut.py
# tape: all sounds behind each other, volume 15 in the gaps
def tape(R): return np.concatenate([np.vstack([R[n], np.zeros((GAP, 18), 'u1')+np.array([0]*17+[15], 'u1')]) for n in NAMES])
LEN = {}; START = {}
def layout(R):
    a = 0
    for n in NAMES: LEN[n] = len(R[n]); START[n] = a; a += len(R[n])+GAP
# Q = quiet picture, NO = loud noise picture used as a time marker
    return a
Q = np.array([0, 0, 0, 0, 0]*3+[0, 0, 15], 'u1'); NO = np.array([0, 0x60, 128, 0x80, 0xf0]*3+[0, 0, 15], 'u1')
# marker: find where the noise burst starts in the recording
def marker(p):
    """three pictures of noise, quiet before and nine quiet pictures after"""
    c = np.r_[0, np.cumsum(p.astype('f8'))]; i = np.arange(2000, 48000*3); m = lambda a, b: (c[i+b]-c[i+a])/(b-a); q = m(0, 2870)-3*m(3300, 11000)-3*m(-1500, -60); k = int(i[q.argmax()]); e = np.convolve(p[k-600:k+3000], np.ones(48)/48, 'same'); lv = np.median(e[900:3000]); return k-600+int(np.argmax(e[:1500] > .3*lv))
# render: 3 noise + 9 quiet frames, the tapes, 6 quiet; write frames.bin,
# assemble play.asm, record with ffmpeg while sidplayer plays, cut apart.
def render(L, Rr, keep=None):
    """L, Rr: the same number of tapes of one length for the left and the right SID"""
    k = len(L[0]); a = np.concatenate([np.tile(NO, (3, 1)), np.tile(Q, (9, 1))]+L+[np.tile(Q, (6, 1))]); b = np.concatenate([np.tile(NO, (3, 1)), np.tile(Q, (9, 1))]+Rr+[np.tile(Q, (6, 1))]); d = np.hstack([a, b]).astype('u1'); open('build/frames.bin', 'wb').write(d.tobytes()); open('build/frames.inc', 'w').write('FRAMES = %d\n' % len(d))
    subprocess.run(['64tass', '-q', '-C', '-Wno-portable', '-o', 'build/play.prg', 'play.asm'], check=True); s = len(d)/50.12
    r = subprocess.Popen(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'pulse', '-i', 'default', '-t', '%.2f' % (s+2.6), '-ac', '2', '-ar', '48000', '-f', 'f32le', 'build/ear.f32']); time.sleep(.4)
    subprocess.run(['timeout', '-s', 'INT', '%d' % (s+6), 'sidplayer', '-t', '%d' % (s+1.5), '-sc', '3', '-nsl', 'build/play.prg'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); r.wait()
    x = np.fromfile('build/ear.f32', '<f4').reshape(-1, 2); x = x-x.mean(0); on = marker((x**2).sum(1)); o = []
    for c in range(2): o.append([x[on+int((12+i*k)*F)-2304:on+int((12+(i+1)*k)*F)+2048, c].copy() for i in range(len(L))])
    return o, on
# two analysis windows (40 ms and 20 ms) and the 56 band filter bank, log
# spaced above 300 Hz
w0 = np.zeros(2048); w0[128:] = .5-.5*np.cos(2*np.pi*np.arange(1920)/1920); w1 = np.zeros(2048); w1[1088:] = 1.4*(.5-.5*np.cos(2*np.pi*np.arange(960)/960)); k_ = np.arange(1025); m = np.clip(NB*np.log(1+k_*23.4375/300)/np.log(1+16500/300)-4, 0, NB-1.01); M = np.zeros((1025, NB))
for k in range(3, 700): b = int(m[k]); M[k, b] += 1-(m[k]-b); M[k, b+1] += m[k]-b
def ear(x, k):
    """x begins 2048 samples before the first picture: loudness for each of k pictures"""
    e = [int((q+1)*F) for q in range(k)]; X = np.stack([x[i:i+2048] for i in e]); return np.hstack([((abs(np.fft.rfft(X*w, axis=1))**2)@M*1e-3)**.23 for w in (w0, w1)])
# W: the short window counts 0.7; far: squared distance per picture
W = np.r_[np.ones(NB), np.full(NB, .7)]  # band loudness ~ power^0.23
def far(a, b): return ((a-b)**2*W).sum(1)
