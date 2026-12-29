# t_sing.py : runs mock.prg in the simulator for the whole tune and checks every
# SID 1 and SID 3 register against the learned picture (with pitch ratio and
# step applied), and that the show restarts.
"""The whole tune in the simulator: are both chips given the learned pictures, at the right pitch, all the time?"""
from sim import Sim; import song
s = Sim('build/mock.prg'); IO = s.IO; act = [None, None]; e = [sorted(x, key=lambda y: y[0]) for x in song.ev]; bad = n = dead = 0
for t in range(song.END+200):
    if t == song.END: break
    s.frame()
    for w in (0, 1):
        while e[w] and e[w][0][0] == t: act[w] = [*e[w].pop(0)[1:], 0]
        B = 0x400+w*0x40; a = act[w]    # register base of this singer
        if a is None:
            q = [IO[B+4+7*v] & 1 for v in range(3)]; bad += any(q); continue
        snd, r, st, first, last, vol, fr = a; p = (first*64+fr) >> 6; g = song.R[song.NAMES[snd]][p]; n += 1
        for v in range(3):
            f = min(65535, (int(g[5*v])+256*int(g[5*v+1]))*r >> 7); got = IO[B+7*v] | IO[B+7*v+1] << 8; over = ((first*64+fr+st) >> 6) >= last  # expected frequency = picture value * ratio / 128
            ok = got == f and (IO[B+7*v+2] | (IO[B+7*v+3] & 15) << 8) == int(g[5*v+2]) << 4
            if not over: ok &= IO[B+7*v+4] == g[5*v+3] | 1 and IO[B+7*v+6] == g[5*v+4]
            else: ok &= IO[B+7*v+4] == 0
            if not ok: bad += 1; print('picture', t, 'singer', w, 'voice', v, a, got, f) if bad < 6 else None
        if IO[B+22] != g[15] or IO[B+23] != g[16] or IO[B+24] != (g[17] & 0x70 | vol): bad += 1
        a[6] += st
        if (first*64+a[6]) >> 6 >= last: act[w] = None
print('PASS' if not bad else 'FAIL', n, 'pictures sung,', bad, 'wrong, interrupt at most', s.worst, 'cycles'); print('round again:', end=' ')
for _ in range(5): s.frame()
print('PASS' if s.b('tl') < 8 and s.b('th') == 0 else 'FAIL', s.b('tl'), s.b('th'))
