"""Thirty days with keys pressed at random: map and things agree, nobody stands in the sea, stacks stay small, minds stay sane. t_life.py days seed"""
# Stress test: long run with random key presses; checks map/thing consistency, stack headroom
# (memory is painted with $a5 first) and that weights stay in range.
import random, sys
import numpy as np
from sim import Sim
from tiles import KIND
s = Sim(); r = random.Random(int(sys.argv[2])); end = float(sys.argv[1])*3600; bad = 0; low = 255; last = 0; dead = 0; tick = 0; total = 0; peak = 0; hold = 0; n = 0
R = [(7, 0), (7, 3), (1, 0), (1, 3), (2, 0), (2, 3), (3, 0), (3, 3), (4, 0), (0, 4)]
for i in range(0xfec2, 0xfff8): s.M[i] = 0xa5
for i in range(0x100, 0x1a0): s.M[i] = 0xa5
def check(what, c):
    global bad
    if not c: bad += 1; print('day %.2f %s' % (total/3600, what)) if bad < 20 else None
while total < end:
    s.frame(); t = s.w("_tick"); t = tick if (t-tick) & 65535 > 999 else t; total += (t-tick) & 65535; tick = t; n += 1
    if hold: hold -= 1; hold or [s.K.__setitem__(i, 0) for i in range(8)]
    elif r.random() < .0006: a, b = r.choice(R); s.K[a] = 1 << b; hold = 10
    if n % 97: continue
    at = np.array(s.M[s.L['_at']:s.L['_at']+840]); g = np.array(s.M[s.L['_ground']:s.L['_ground']+840]); tk = s.M[s.L['_tk']:s.L['_tk']+100]; tx = s.M[s.L['_tx']:s.L['_tx']+100]; ty = s.M[s.L['_ty']:s.L['_ty']+100]
    if s.b('_plan', 0) > 2 or s.b('_plan', 1) > 2: check('plan', 0)
    w = np.zeros(840, int); w[g == 2] = 255; ok = 1; m = 0
    for i, k in enumerate(tk):
        if k == 255: continue
        m += 1; ok &= k < 39 and tx[i] < 40 and ty[i] < 21 and w[ty[i]*40+tx[i]] == 0
        if ok: w[ty[i]*40+tx[i]] = i+1+128*s.b('_block', k)
    # the main loop may be in the middle of a change: only a difference that stays counts
    d = int((w != at).sum()); dead = dead+1 if d or not ok else 0; check('map and things differ %d' % d, dead < 3); peak = max(peak, m)
    for c in (0, 1): check('in the sea', g[s.b('_cy', c)*40+s.b('_cx', c)] != 2)
free = next(i for i in range(0xfec2, 0xfff8) if s.M[i] != 0xa5)-0xfec2; hw = next(i for i in range(0x100, 0x1a1) if s.M[i] != 0xa5 or i == 0x1a0)-0x100
W = [np.frombuffer(bytes(s.M[a:a+7874]), '<i2')/4096 for a in (0xe000, 0xb100)]
print('days %.1f things at most %d, C stack free %d of 310, 6502 stack free at least %d, weights up to %.1f %.1f, at the limit %d, lessons %d, interrupts %s' % (total/3600, peak, free, hw, *(abs(w).max() for w in W), sum((abs(w) > 7.99).sum() for w in W), s.w('_lessons'), s.worst)); print('FAIL' if bad else 'PASS')
