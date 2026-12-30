# Writes build/solid.inc: 6502 code that computes the screen sums of the 60 "half" corners with
# shared partial sums (pairs, then triples, plus another pair), and the index tables cpi, cpj
# (which sums), cpr (corner) and cpm (the opposite corner). build/solidv.inc reserves the RAM.

"""Generated sums of the solid: build/solid.inc. A corner = the places of the five bells, -2 to 2, seen in a plane that turns in four dimensions"""
import method, itertools
# P[r] = places of bells 1..5 in row r, as -2..2
q, _ = method.ring('PPPB' * 3); P = [tuple(o.index(b) - 2 for b in (1, 2, 3, 4, 5)) for o in q[:-1]]; at = {p: r for r, p in enumerate(P)}
neg = lambda p: tuple(-v for v in p)
CX2, CY2 = 320, 164
out = []; o = out.append
# a corner and its negative are both rows: compute one, mirror the other
half = [r for r in range(120) if P[r] < neg(P[r])]
# distinct triples (first three bells), their pairs, and the pairs of the last two
s3 = sorted({P[r][:3] for r in half}); s2 = sorted({t[:2] for t in s3}); s5 = sorted({P[r][3:] for r in half})
print(len(half), 'pairs', len(s2), len(s3), len(s5))
# T: address of the table entry "v times vector of position pos" (tvx/tvy in solid.asm)
def T(c, pos, v, hi): return 'tv%s+%d' % (c, (pos * 5 + v + 2) * 2 + hi)
# add: emit a 16 bit add (or a copy when one term is zero)
def add(dst, a, b):                                               # 16 bit, a and b give names for low and high
    x = [k for k in (a, b) if k]
    if len(x) == 1:
        for h in (0, 1): o(' lda %s\n sta %s' % (x[0](h), dst(h)))
        return
    o(' clc')
    for h in (0, 1): o(' lda %s\n adc %s\n sta %s' % (x[0](h), x[1](h), dst(h)))
def S(n, c, i): return lambda h: 's%s%s%s+%d' % (n, c, 'lh'[h], i)
# emit the routine "sums"
o('sums')
for c in 'xy':
    t = lambda pos, v: (lambda h: T(c, pos, v, h)) if v else None
    for i, (u, v) in enumerate(s2): add(S('a', c, i), t(0, u), t(1, v))
    for i, (u, v, w) in enumerate(s3): add(S('b', c, i), S('a', c, s2.index((u, v))), t(2, w))
    for i, (u, v) in enumerate(s5): add(S('c', c, i), t(3, u), t(4, v))
o(' rts')
hx = lambda v: ','.join('%d' % x for x in v)
I = [s3.index(P[r][:3]) for r in half]; J = [s5.index(P[r][3:]) for r in half]; M = [at[neg(P[r])] for r in half]
for n, v in (('cpi', I), ('cpj', J), ('cpr', half), ('cpm', M)): o('%s .byte %s' % (n, hx(v)))
open('build/solid.inc', 'w').write('\n'.join(out) + '\n')
open('build/solidv.inc', 'w').write(''.join('s%s%s%s .fill %d\n' % (n, c, h, k) for n, k in (('a', len(s2)), ('b', len(s3)), ('c', len(s5))) for c in 'xy' for h in 'lh'))
