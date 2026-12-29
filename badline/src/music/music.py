"""music.py OUTDIR: techno, 23 frames a beat (130.8 bpm), 92 frames a bar.
A page = 156 samples (one frame) + 92 bytes at offset 160: one register for one bar.
pages.bin: the pages. seq.bin: per stream one row of page numbers, one per bar. All in fixed time, no decisions in the player"""
# Makes the whole song as data: drum samples (8 bit, 7819 Hz) in 156 byte pages, and one byte per
# frame streams for the SID registers of voices 2 and 3 and the filter. A bar = 92 frames = 4 beats
# of 23 frames. The 6502 player only copies bytes: no decisions, always the same time.
import sys, os, numpy as np
R = 985248/126; FR = 156; BEAT = 23; BAR = 92; BASE = 0x40
OUT = sys.argv[1] if len(sys.argv) > 1 else '../build'
rng = np.random.default_rng(64)
# time axis of fr frames in seconds
def T(fr): return np.arange(fr*FR)/R
# two pole low pass used for offline sound design
def lp(x, fc):
    """One pole pair, fc number or array"""
    a = 1-np.exp(-2*np.pi*np.broadcast_to(fc, x.shape)/R); y = np.zeros_like(x); u = v = 0.
    for i in range(len(x)): u += a[i]*(x[i]-u); v += a[i]*(u-v); y[i] = v
    return y
# ---- samples
# kick drum: falling pitch sine, soft clipped, with a noise click
t = T(BEAT)
f = 47+150*np.exp(-t/.020)+420*np.exp(-t/.0035)
kick = np.tanh(3.0*np.sin(2*np.pi*np.cumsum(f)/R)*np.exp(-t/.15))
kick += .35*np.exp(-t/.002)*rng.standard_normal(len(t)); kick *= np.clip((BEAT*FR-np.arange(len(t)))/200, 0, 1)
# rumble: kick convolved with a noise reverb, low passed, ducked under the kick
ir = rng.standard_normal(len(t))*np.exp(-t/.22)
rum = np.fft.irfft(np.fft.rfft(np.tile(kick, 2), 4*len(t))*np.fft.rfft(ir, 4*len(t)))[len(t):2*len(t)]
rum = lp(lp(rum, 120), 160); rum /= np.abs(rum).max()
duck = np.clip((t-.13)/.12, 0, 1)**1.5*np.clip((t[-1]-t)/.01, 0, 1)
beat = .92*kick*np.exp(-t/.5)+.55*np.tanh(1.8*rum)*duck
# clap: high passed noise with three short bursts and a tail
def clap():
    n = rng.standard_normal(9*FR); tt = T(9); e = sum(np.where(tt > d, np.exp(-(tt-d)/.006), 0) for d in (0, .010, .021))+np.where(tt > .030, .9*np.exp(-(tt-.03)/.045), 0)
    y = n-lp(n, 900); return .5*y*e/np.abs(y*e).max()
# chord stab: detuned saws per note with a closing filter
def stab(notes, fr, bright=3200):
    tt = T(fr); y = np.zeros(len(tt))
    for n in notes:
        for d in (-.09, 0, .11):
            p = (440*2**((n+d-69)/12)*tt+rng.random()) % 1; y += 2*p-1
    y = lp(y, 350+bright*np.exp(-tt/.055)); y /= np.abs(y).max(); return y*np.exp(-tt/.16)*np.clip((len(tt)-np.arange(len(tt)))/150, 0, 1)
# page 0 = silence; put() cuts a sound into frame sized pages and remembers their numbers
pages, index = [np.zeros(FR)], {}
def put(name, x):
    x = np.asarray(x); index[name] = [len(pages)+i for i in range(len(x)//FR)]
    for i in range(len(x)//FR): pages.append(x[i*FR:(i+1)*FR])
def mix(a, off, b, g):
    c = a.copy(); c[off*FR:off*FR+len(b)] += g*b; return c
F = 53   # F3
put('beat', beat)
cl = clap(); put('clapb', mix(beat, 0, cl, 1.0)[:9*FR])
fm7 = [F, F+3, F+7, F+10]; dbm = [F-4, F, F+3, F+8]
s1 = stab(fm7, 11); s2 = stab(dbm, 11)
put('st1', (beat*.85)[12*FR:]+1.15*s1); put('st2', (beat*.85)[12*FR:]+1.15*s2)
put('hit', .95*stab([F-12]+fm7, 9, 3600))
print('sample pages', len(pages), index.keys())
# drum patterns: lists of 92 page numbers (which page plays in which frame)
# ---- bars of sample pages: 92 numbers
S = [0]*BEAT; b = index['beat']; c = index['clapb']+b[9:]; o1 = b[:12]+index['st1']; o2 = b[:12]+index['st2']; co1 = c[:12]+index['st1']; co2 = c[:12]+index['st2']
h = index['hit']+[0]*(BEAT-9); roll = (b[:6]+b[:6]+b[:6]+b[:5])
D = {'none': S*4, 'kick': b*4, 'clap': b+c+b+c, 'stab': b+co1+b+co1, 'stab2': b+co2+o2+c, 'hit': h+S*3, 'fill': b+c+roll+roll, 'drop': b+c+b+S}
# ---- SID streams
# SID frequency register value of a MIDI note
def fq(n): return 440*2**((n-69)/12)*16777216/985248
# 4 rows per beat, 23 frames = 6+6+6+5
ROW = [0, 6, 12, 18]                                  # frames of the four rows of a beat: 6 6 6 5
ROWS = [bt*BEAT+r for bt in range(4) for r in ROW]
# acid line generator: per frame frequency (with slides), gate and filter cutoff envelope
def acid(steps, lo, hi, dec=.80, ring=False):
    """steps: 16 of (note or None, accent, slide to next). ring: a note sounds through the rest after it. Returns freq lo, freq hi, control, cutoff"""
    fr, ct, co = np.zeros(BAR), np.full(BAR, 0x20), np.zeros(BAR); cur = fq(F)
    for i, (n, ac, sl) in enumerate(steps):
        a = ROWS[i]; e = ROWS[i+1] if i < 15 else BAR; prev = i and steps[i-1][2] and steps[i-1][0] is not None
        for k in range(a, e):
            if n is None: ct[k] = 0x21 if ring and k < e-2 else 0x20; fr[k] = cur; co[k] = max(lo, co[k-1]*dec if k else lo); continue
            to = fq(n); cur = cur+(to-cur)*.55 if prev else to
            fr[k] = cur; ct[k] = 0x21 if sl or k < e-2 or ring and i < 15 and steps[i+1][0] is None else 0x20
            top = hi*(1.0 if ac else .62); co[k] = lo+(top-lo)*dec**(k-a)*(1 if not prev or ac else .55)
    v = fr.astype(int); return v & 255, v >> 8, ct, np.clip(co, 0, 255).astype(int)
B = F-12
x = None
L1 = [(B,1,0),(x,0,0),(B,0,0),(B+12,0,1),(B,0,0),(x,0,0),(B+3,1,0),(B,0,0),(B,0,1),(B+10,0,0),(x,0,0),(B,1,0),(B+12,0,1),(B+13,0,0),(B,0,0),(B+7,1,1)]
L2 = [(B,1,0),(B,0,0),(B+12,0,1),(B,0,0),(x,0,0),(B+15,1,0),(B,0,1),(B+3,0,0),(B,0,0),(B+12,1,0),(x,0,0),(B+1,0,1),(B,0,0),(B+10,1,0),(B+12,0,1),(B+24,0,0)]
L3 = [(n-4 if n is not None and n < B+12 else n, a, s) for n, a, s in L1]
REST = 0x08
# voice 3: hats (noise $81), arpeggio (pulse $41) or both
def v3(kind, chord=()):
    """Third voice: freq lo, hi, control, AD, SR"""
    f, c, ad, sr = np.zeros(BAR, int), np.zeros(BAR, int), np.zeros(BAR, int), np.zeros(BAR, int)
    for i, r in enumerate(ROWS):
        e = ROWS[i+1] if i < 15 else BAR
        off = i % 4 == 2
        if 'h' in kind and (off or 'H' in kind) or ('a' in kind and off):
            n = 4 if off else 2
            f[r:r+n] = 0xf000 if off else 0xc800; c[r:r+n] = 0x81; ad[r:r+n] = 0x04 if off else 0x01; c[r+n:e] = 0x80 if off else 0x10; f[r+n:e] = f[r]
        elif 'a' in kind and chord:
            n = chord[(i*3) % len(chord)]+(12 if i % 8 > 4 else 0)
            f[r:e] = int(fq(n)); c[r:e-2] = 0x41; c[e-2:e] = 0x40; ad[r:e] = 0x06; sr[r:e] = 0x04
    return f & 255, f >> 8, c, ad, sr
# noise riser before a break
def riser():
    k = np.arange(BAR); f = (0x0800*2**(k/BAR*4.5)).astype(int); c = np.where(k < BAR-4, 0x81, 0x80); return f & 255, f >> 8, c, np.full(BAR, 0xc0), np.full(BAR, 0xf0)
A = [v3('')]
V = {'-': v3(''), 'h': v3('h'), 'H': v3('hH'), 'a1': v3('ha', [F+12, F+15, F+19, F+22, F+24]), 'a2': v3('ha', [F+8, F+12, F+15, F+20, F+24]), 'r': riser()}
AC = {'i1': acid(L1, 9, 46, .82, True), 'i2': acid(L1, 12, 92, .85, True), 'i3': acid(L2, 12, 110, .85, True), 'l1': acid(L1, 9, 46, .82), 'm1': acid(L1, 12, 92, .85), 'm2': acid(L2, 12, 110, .85), 'h1': acid(L1, 16, 170, .88), 'h2': acid(L2, 16, 215, .88), 'h3': acid(L3, 16, 190, .88), '-': (np.zeros(BAR, int), np.zeros(BAR, int), np.full(BAR, 0x20), np.full(BAR, 5))}
# ---- the song: (drums, acid, third voice) a bar
# the arrangement: one line per bar
BREAKS = [4, 21, 30, 39]; LOOP = 40       # bars in which the next part unpacks, start of the last part
SONG = [('none','i1','-'),('none','i1','-'),('none','i2','h'),('none','i3','h')]+[('none','m2','r')]+\
 [('kick','m1','-')]*2+[('kick','m1','h')]*2+[('clap','m2','h'),('clap','m1','h'),('clap','m2','h'),('fill','m1','H')]+\
 [('stab','m1','H'),('stab','m2','H'),('stab2','h3','H'),('stab','m2','H'),('stab','h1','a1'),('stab','h2','a1'),('stab2','h3','a2'),('fill','h2','H')]+[('none','h1','r')]+\
 [('clap','h1','H'),('clap','h2','H'),('stab2','h3','H'),('stab','h2','H'),('stab','h1','a1'),('stab','h2','a1'),('stab2','h3','a2'),('fill','h2','a1')]+[('none','l1','r')]+\
 [('hit','l1','a1'),('none','l1','a1'),('hit','l1','a2'),('none','m1','a2'),('kick','m1','a1'),('kick','m2','a1'),('kick','h3','a2'),('fill','h1','a1')]+[('none','h2','r')]+\
 [('stab','h1','a1'),('stab','h2','a1'),('stab2','h3','a2'),('stab','h2','a1')]*2+[('clap','h1','H'),('clap','h2','H'),('stab2','h3','H'),('fill','h2','H')]+[('stab','h1','a1'),('stab','h2','a1'),('stab2','h3','a2'),('fill','h2','a1')]
# identical 92 byte register streams are stored once
rows, streams = [[] for _ in range(10)], {}
def st(a):
    k = bytes(int(q) & 255 for q in a); return streams.setdefault(k, len(streams))
for d, a, v in SONG:
    for r, s in zip(rows, [[BASE+p for p in D[d]]]+list(AC[a])+list(V[v])): r.append(st(s))
# write pages.bin (samples at offset 0..155, a register stream at 160..251 of each page) and seq.bin
# (10 rows of 64 page numbers: which page each stream uses in each bar)
n = max(len(pages), len(streams)); print('bars', len(SONG), 'streams', len(streams), 'pages', n, 'seconds %.1f' % (len(SONG)*BAR/50.1246))
o = bytearray(256*n); pk = max(np.abs(p).max() for p in pages); print('peak', round(pk, 2))
# samples to 8 bit with soft clipping
for i, p in enumerate(pages): o[i*256:i*256+FR] = bytes(np.clip(np.round(127.5+127*np.tanh(p*1.05)/np.tanh(1.05*max(1, pk*.9))), 0, 255).astype(int).tolist())
for i in range(len(pages), n): o[i*256:i*256+FR] = bytes([128]*FR)
for k, i in streams.items(): o[i*256+160:i*256+160+BAR] = k
open(OUT+'/pages.bin', 'wb').write(o); open(OUT+'/seq.bin', 'wb').write(b''.join(bytes(BASE+p for p in r)+bytes(64-len(r)) for r in rows))
open(OUT+'/music.inc', 'w').write('BARS = %d\nNPAGES = %d\n; breaks %s loop %d\n' % (len(SONG), n, ' '.join(map(str, BREAKS)), LOOP))
