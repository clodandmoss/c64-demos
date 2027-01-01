"""Does learning on the 6502 do anything? t_learn.py days start(moved|newborn) learning(1|0) seed: mean needs and meals per four days"""
# Test: the README table. Start from the moved minds or from random weights, with learning or with
# net_learn replaced by RTS ($60), and report discomfort and meals per 4 days.
import sys, random
import numpy as np
from sim import Sim
sys.path.insert(0, 'terrarium'); import world
days, start, learn, seed = int(sys.argv[1]), sys.argv[2], sys.argv[3] == '1', int(sys.argv[4]); s = Sim(); r = np.random.RandomState(seed)
if start == 'newborn':
    for a in (0xe000, 0xb100):
        w = np.concatenate([r.randn(163*24)*.3*4096, r.randn(24)*.2*4096, [0]]).clip(-8000, 8000).astype('<i2').tobytes()
        for i, v in enumerate(w): s.M[a+i] = v
    for n in ('_tried0', '_tried1'):
        for i in range(1024): s.M[s.L[n]+i] = 0
s.M[s.L['_rs']+1] = seed*37 & 255; s.M[s.L['_ri']] = seed*91 & 255
if not learn: s.M[s.L['_net_learn']] = 0x60
F = [world.EVENTS.index(e) for e in ('tasty', 'very_tasty', 'feast')]; NE = len(world.EVENTS); food = lambda: sum(s.b('_known', c*NE+e) for c in (0, 1) for e in F)
for c in (0, 1):
    for e in F: s.M[s.L['_known']+c*NE+e] = 1
total = tick = n = 0; a = np.zeros(10); nxt = 4*3600; f0 = food(); o = []
while total < days*3600:
    s.frame(); t = s.w("_tick"); t = tick if (t-tick) & 65535 > 999 else t; total += (t-tick) & 65535; tick = t
    if s.n % 400 == 0: a += [s.w('_need', i)/65535 for i in range(10)]; n += 1
    if total >= nxt:
        nxt += 4*3600; f = food(); pain = sum(w*(x/n)**1.6 for w, x in zip([1.3, 1.1, .9, .8, .7]*2, a))/2; o.append('%.2f/%d' % (pain, f-f0)); a[:] = 0; n = 0
        for c in (0, 1):
            for e in F: s.M[s.L['_known']+c*NE+e] = 1
        f0 = food()
import os; print(os.environ.get('PRG', '')[6:-4], '%-8s learning %d seed %d  discomfort/meals per 4 days: %s' % (start, learn, seed, '  '.join(o)))
