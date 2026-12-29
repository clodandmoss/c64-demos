# ============================================================================
# learn.py : second stage of learning, on the real board. Starts from the
# practices of practise.c, mutates the registers of single pictures, plays
# candidates and the current best in the same take, keeps what comes nearer to
# the teacher. Usage: learn.py minutes. Output build/best.npz.
# No script here turns best.npz into learned.npz (the file song.py reads).
# ============================================================================
"""By ear, on the real board: tries other registers for each picture, keeps what comes nearer to the teacher. learn.py minutes : build/best.npz, first from the practices build/NAME-SEED.reg"""
import sys, os, time, glob; from ear import *
r = np.random.default_rng(int(time.time())); end = time.time()+60*float(sys.argv[1]); WV = np.array([0x10, 0x20, 0x40, 0x80, 0x14, 0x22, 0x40, 0x10, 0x12, 0x42], 'u1')  # WV = waveforms the mutation may pick (with ring/sync variants)
# practices of seeds 1-4, laid out as one long tape
P = [{n: np.fromfile('build/%s-%d.reg' % (n, s), 'u1').reshape(-1, 18) for n in NAMES} for s in (1, 2, 3, 4) if os.path.exists('build/voice-%d.reg' % s)]; k = layout(P[0]); A = [tape(p) for p in P]
want = np.zeros((k, 2*NB)); own = np.zeros(k, bool)  # want = heard teacher per picture; base = error of pure silence
for n in NAMES: want[START[n]:START[n]+LEN[n]] = ear(np.r_[np.zeros(2048, 'f4'), T[n]], LEN[n]); own[START[n]:START[n]+LEN[n]] = True
base = far(0*want, want); gain = None; SH = 0
# hear: render, and once per channel fit recording gain and time shift
def hear(L, Rr):
    """error of each picture for each tape, left and right"""
    global gain
    o, on = render(L, Rr); E = []
    if gain is None:
        gain = []
        for c in range(2): gain.append(min((sum(far(ear(x[256+d:]*g, k), want)[own].sum() for x in o[c]), g, d) for g in (4, 5, 6, 7, 8, 9, 10, 12, 14) for d in (-160, -96, -48, 0, 48))[1:])
        print('gain and shift', gain, flush=True)
    for c in range(2): E.append([far(ear(x[256+gain[c][1]:]*gain[c][0], k), want) for x in o[c]])
    return E
def seg(e): return e+.6*np.r_[e[1:], 0]  # a picture also affects the next one (envelope, filter)
# mutate: in 45% of the pictures change one or two things of a voice:
# frequency (small, fine, octave/fifth), pulse width, waveform, sustain,
# cutoff, resonance/routing, mode, or copy from the neighbour picture
def mutate(X):
    Y = X.copy()
    for t in np.nonzero(own & (r.random(k) < .45))[0]:
        for _ in range(1+r.integers(2)):
            v = 5*r.integers(3); f = int(Y[t, v])+256*int(Y[t, v+1]); q = r.integers(15)
            if q < 3: f = f*(1+r.normal()*.015)
            elif q < 5: f = f*(1+r.normal()*.003)+r.integers(-3, 4)
            elif q == 5: f = f*r.choice([.5, 2, 1.5, 2/3])
            elif q == 6: Y[t, v+2] = np.clip(int(Y[t, v+2])+r.normal()*25, 0, 255)
            elif q == 7: Y[t, v+3] = r.choice(WV)
            elif q < 11: Y[t, v+4] = np.clip((Y[t, v+4] >> 4)+r.choice([-3, -2, -1, -1, 1, 1, 2, 3]), 0, 15) << 4
            elif q == 11: Y[t, 15] = np.clip(int(Y[t, 15])+r.normal()*20, 0, 255)
            elif q == 12: Y[t, 16] = r.integers(16) << 4 | (Y[t, 16] & 7)
            elif q == 13: Y[t, 16] = (Y[t, 16] & 0xf0) | r.integers(8); Y[t, 17] = r.integers(8) << 4 | 15
            else: u = np.clip(t+r.choice([-1, 1]), 0, k-1); Y[t, v:v+5] = X[u, v:v+5]; f = int(Y[t, v])+256*int(Y[t, v+1])
            f = int(np.clip(f, 0, 65535)); Y[t, v] = f & 255; Y[t, v+1] = f >> 8
    return Y
pct = lambda e: ' '.join('%s %.1f' % (n, 100*e[START[n]:START[n]+LEN[n]].sum()/base[START[n]:START[n]+LEN[n]].sum()) for n in NAMES)  # left over error per sound in percent of silence
if os.path.exists('build/best.npz'): d = np.load('build/best.npz'); X = d['X']; first = False
else: X = A[0].copy(); first = True
# first run: per sound take the practice that sounds best on the board
if first:                                               # which practice was best, sound by sound
    tot = []
    for a in A: E = hear([a, a], [a, a]); tot.append(np.mean([e for c in E for e in c], 0)); print('practice', pct(tot[-1]), flush=True)
    X = A[0].copy()
    for n in NAMES: q = slice(START[n], START[n]+LEN[n]); c = int(np.argmin([e[q].sum() for e in tot])); X[q] = A[c][q]; print(n, 'from practice', c+1, end=', ')
    print()
ref = None; it = 0; old = X.copy(); log = []
# one round: left SID plays [X, C0, C1], right plays [C2, X, C3], so every
# candidate is compared with X in the same take and channel.
while time.time() < end:
    C = [mutate(X) for _ in range(4)]; E = hear([X, C[0], C[1]], [C[2], X, C[3]]); it += 1; now = (E[0][0]+E[1][1])/2
    if ref is None: ref = now
    else:                                               # what was taken last time and is not better after all goes back
        w = seg(now) > seg(ref)*1.02; b = changed & w; X[b] = old[b]; ref = np.where(b, ref, np.where(changed, now, .7*ref+.3*now))  # undo changes of the last round that did not hold up (2% worse)
        for c, e in ((C[0], E[0][1]), (C[1], E[0][2]), (C[2], E[1][0]), (C[3], E[1][2])): c[b] = X[b]
    e = np.stack([seg(E[0][1]-E[0][0]+ref), seg(E[0][2]-E[0][0]+ref), seg(E[1][0]-E[1][1]+ref), seg(E[1][2]-E[1][1]+ref)]); m = e.argmin(0); good = own & (e.min(0) < seg(ref)*.96); old = X.copy(); X = X.copy()  # accept a candidate picture only if 4% better
    changed = np.zeros(k, bool)
    for t in np.nonzero(good)[0]:
        if (C[m[t]][t] != X[t]).any(): X[t] = C[m[t]][t]; changed[t] = True
    if it % 10 == 1: print('%3d %s taken %d | all %.2f: %s' % (it, time.strftime('%H:%M:%S'), changed.sum(), 100*ref[own].sum()/base[own].sum(), pct(ref)), flush=True); np.savez('build/best.npz', X=old, ref=ref)  # log every 10th round and save
np.savez('build/best.npz', X=old, ref=ref); print('end', it, pct(ref))
