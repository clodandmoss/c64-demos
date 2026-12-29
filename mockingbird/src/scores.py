# scores.py : report card. Plays the best first practice and the learned
# pictures (song.R) three times on both sides, prints the left over error in
# percent and saves the recordings of each sound.
"""Report card from the real board: the best practice before the ear, and what the ear made of it. Each is played three times on both sides"""
import os; from ear import *
import song
def load(d, s=''): return {n: np.fromfile('%s/%s%s.reg' % (d, n, s), 'u1').reshape(-1, 18) for n in NAMES}
# score(R): fit gain and shift per channel, mean of three takes
def score(R, tag):
    k = layout(R); t = tape(R); want = {n: ear(np.r_[np.zeros(2048, 'f4'), T[n]], LEN[n]) for n in NAMES}; (l, r), _ = render([t]*3, [t]*3); al = []
    for c, xs in (('left', l), ('right', r)):
        e = lambda x, g, d: [far(ear(x[256+int(START[n]*F)+d:]*g, LEN[n]), want[n]).sum()/far(0*want[n], want[n]).sum()*100 for n in NAMES]
        _, g, d = min((sum(e(xs[0], g, d)), g, d) for g in (4, 5, 6, 7, 8, 9, 10, 12, 14) for d in (-160, -96, -48, 0, 48)); v = np.mean([e(x, g, d) for x in xs], 0); al.append(v); print('%-9s %-5s gain %2d ' % (tag, c, g)+' '.join('%s %.1f' % (n, q) for n, q in zip(NAMES, v)), '| mean %.1f' % v.mean(), flush=True)
        for n in NAMES: (xs[0][int(START[n]*F)+2304+d:int((START[n]+LEN[n])*F)+2304+d]*g).astype('f4').tofile('build/%s-%s-%s.f32' % (n, tag, c))
    return np.mean(al, 0)
if __name__ == '__main__': a = score(load('build', '-1'), 'practice'); b = score(song.R, 'ear'); print('both sides: '+' | '.join('%s %.1f > %.1f' % (n, x, y) for n, x, y in zip(NAMES, a, b)))
