"""Let them live for some island days and tell what happens. t_day.py days [out.png] [speed 0/1: skip waiting] [season]"""
# Test: simulate some island days, print what they said and did, average needs, and save screenshots.
import collections, re, sys, time
from PIL import Image
from sim import Sim
sys.path.insert(0, 'terrarium'); import world
from tiles import KIND
days = float(sys.argv[1]); s = Sim(); t0 = time.time(); out = sys.argv[2] if len(sys.argv) > 2 else None
for _ in range(40): s.frame()
if len(sys.argv) > 4: L0 = int(sys.argv[4]); s.M[s.L['_season']] = L0; s.M[s.L['_redraw']] = 254; s.M[s.L['_slotn']] = 74; s.M[s.L['_day']] = 1+8*L0
text = lambda r: ''.join(chr(32+s.M[0x400+r*40+x]) for x in range(40)).rstrip(); 
for i in range(2*len(world.EVENTS)): s.M[s.L['_known']+i] //= 4
K0 = [s.b('_known', i) for i in range(2*len(world.EVENTS))]
seen = None; posts = 0; done = collections.Counter(); ev = [collections.Counter(), collections.Counter()]; pics = []; nxt = 0; last = K0[:]; lastplan = [0, 0]; needs = []; sleepf = [0, 0]; lag = []; tk0 = 0; think = []
end = days*3600
while s.w('_tick') < end:
    s.frame(); t = s.w('_tick')
    if s.n % 6: continue
    k = [s.b('_known', i) for i in range(len(K0))]
    for i, (a, b) in enumerate(zip(last, k)):
        if a != b: ev[i//len(world.EVENTS)][world.EVENTS[i % len(world.EVENTS)]] += b-a
    last = k
    for w in (0, 1):
        p = s.b('_plan', w); sleepf[w] += s.b('_asleep', w)
        if p == 2 and lastplan[w] != 2: done[(w, world.VERBS[s.b('_pv', w)], KIND[s.b('_pk', w)])] += 1
        lastplan[w] = p
    q = (text(22), text(23), text(24))
    if q != seen and q[2]:
        posts += 1
        if posts < 400: print('%5d %s | %s' % (t, text(21)[:11], ' / '.join(x for x in q if x and (seen is None or x not in seen))))
        seen = q
    if s.n % 1200 == 0: needs.append([s.w('_need', i)/65535 for i in range(10)])
    if t >= nxt and out: pics.append(s.pic()); nxt += end/12
print('%d pictures, %d ticks, %.2f pictures a tick, %.0f s' % (s.n, s.w('_tick'), s.n/s.w('_tick'), time.time()-t0), 'interrupts', s.worst)
for w in (0, 1):
    print('Clod Moss'.split()[w], 'asleep %.2f' % (sleepf[w]*6/s.n), 'needs', ' '.join('%.2f' % (sum(n[w*5+i] for n in needs)/max(1, len(needs))) for i in range(5)))
    print('  events', dict(ev[w].most_common())); print('  plans', ', '.join('%s %s %d' % (a, b, n) for (x, a, b), n in done.most_common(60) if x == w))
if pics:
    im = Image.new('RGB', (4*324, 3*204))
    for i, p in enumerate(pics[:12]): im.paste(p, (i % 4*324, i//4*204))
    im.save(out)
