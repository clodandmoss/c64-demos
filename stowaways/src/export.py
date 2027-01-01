"""The move: living state of the island to data for the C64. export.py state.json. Writes build/data.s, build/data.h, build/w0.bin, build/w1.bin"""
# THE MOVE. Reads minds.json (a frozen state of the PC island) and writes everything the C64 needs:
# build/w0.bin, w1.bin (16 bit net weights), build/data.s (all tables, tiles, sprites, sentences) and
# build/data.h (C declarations and #defines). Also builds a new, smaller 40x21 island with the PC world code.
import collections, json, math, re, sys, random
sys.path.insert(0, 'terrarium')
import numpy as np
import world, voices, life
from brain import KI, NONE
from tiles import KIND, TILE, chars, SPR, thing, LET
MW, MH = 40, 21
st = json.load(open(sys.argv[1])); two = st['two']
K = {k: i for i, k in enumerate(KIND)}; assert all(KI[k] == K[k] for k in KI if k in K), 'kinds moved'
E = {e: i for i, e in enumerate(world.EVENTS)}; V = {v: i for i, v in enumerate(world.VERBS)}; NE = len(E)
o = ['        .segment "RODATA"']; h = ['/* made by export.py */', '#define MW %d' % MW, '#define MH %d' % MH, '#define NE %d' % NE]
# tab() = emit one table into data.s (.byte or .word) and its 'extern' line into data.h
def tab(n, v, seg=None, word=0, typ=None):
    if seg: o.append('        .segment "%s"' % seg)
    o.append('        .export _%s\n_%s:' % (n, n)); v = [int(x) for x in v]
    for i in range(0, len(v), 16): o.append(('        .word ' if word else '        .byte ')+','.join(str(x & (65535 if word else 255)) for x in v[i:i+16]))
    if seg: o.append('        .segment "RODATA"')
    h.append('extern %s %s[];' % (typ or ('unsigned' if word else 'unsigned char'), n))
# minds
# net weights as signed 16 bit fixed point, 4096 = 1.0 (range about -8..+8). Order: 163x24 input weights,
# 24 output weights, bias. That is 3937 words = 7874 bytes per creature.
fix = lambda v: int(max(-32768, min(32767, round(v*4096))))
for i, c in enumerate(two):
    w, ou, b = c['brain']['value']; assert len(w) == 163 and c['brain']['dims'][:2] == [39, 12]
    np.array([fix(v) for r in w for v in r]+[fix(r[0]) for r in ou]+[fix(b[0])], '<i2').tofile('build/w%d.bin' % i)
# what was tried: 10 bit place, 5 bits how often, 3 bits how dull
# The C64 has no dictionary: (held, verb, kind) is hashed into a 1024 byte table as
# (kind_held*a + verb*b + kind*c) & 1023. 300 random multiplier triples are tried, the one with the fewest
# collisions for the things these two actually tried wins.
tr = [t for c in two for t in c['brain']['tried']]; keys = {(K[t[0]], V[t[1]], K[t[2]]) for t in tr}; best = None; r = random.Random(1)
for _ in range(300):
    a, b, c_ = r.randrange(1, 1024, 2), r.randrange(1, 1024), r.randrange(1, 1024, 2); n = len(keys)-len({(x*a+y*b+z*c_) & 1023 for x, y, z in keys})
    if best is None or n < best[0]: best = (n, a, b, c_)
_, a, b, c_ = best; print('tried', len(keys), 'double places', best[0])
for n, m, k in (('mh', a, 39), ('mv', b, 12), ('mk_', c_, 39)): tab(n, [(i*m) & 1023 for i in range(k)], word=1)
# table byte: bits 0-4 = how often tried, bits 5-7 = how dull it turned out
for i, c in enumerate(two):
    t = [0]*1024
    for x, y, z, n, _, _, dull in c['brain']['tried']: t[(K[x]*a+V[y]*b+K[z]*c_) & 1023] = min(31, round(n)) | min(7, round(dull*7)) << 5
    tab('tried%d' % i, t, 'DATA')
# state of both creatures: needs (0..255), character traits, event counts, held thing, kinds already met
tab('need0', [c['need'][n]*255 for c in two for n in world.NEEDS]); tab('curious', [c['brain']['traits'][0]*128 for c in two]); tab('sociable', [c['brain']['traits'][1]*44 for c in two])
tab('known', [min(255, c['known'].get(e, 0)) for c in two for e in E], 'DATA'); tab('held0', [K[c['held']] if c['held'] else K['none'] for c in two])
tab('met', [1 if k in c['kinds'] else 0 for c in two for k in KIND], 'DATA'); h.append('#define DAY0 %d' % (st['world']['tick']//world.DAY+1))
# words, 9 bytes each
wd = []
for c in two:
    for k in KIND: w = c['lex']['words'].get(k); w = max(w, key=w.get) if w else ''; wd += list(w.encode()[:8].ljust(9, b'\0'))
tab('words', wd, 'DATA', typ='char')
# songs: the five that each likes best
sg = []
for c in two:
    s = [x[1] for x in c['songs']['works'][:5]] or [[3, 0, 5, 0, 6, 0, 5, 3, 0, 1, 0, 3, 0, 0, 5, 0]]
    while len(s) < 5: s.append(list(s[0]))
    sg += [n for x in s for n in x]
tab('songs', sg, 'DATA')
# build the small island: same generator as the PC, with the pond/beach coordinates squeezed to fit
# the new island: same rules, less room
world.W, world.H = MW, MH
class Small(world.World):
    def _shape(self):
        ri = self.rng.randint
        self.rng.randint = lambda a, b: ri(a-4, b-4) if a == 13 else ri(a-3, b-3) if a == 8 else ri(a, b)
        super()._shape(); del self.rng.randint
        self.ground = ['w'*MW]+['w'+r[1:-1]+'w' for r in self.ground[1:-1]]+['w'*MW]
    def _fill(self):
        for kind, n, on in (('tree', 20, 'g'), ('berrybush', 9, 'g'), ('bush', 4, 'g'), ('stone', 7, 'gs'), ('stick', 7, 'g'), ('flower', 9, 'g'), ('mushroom', 3, 'g'), ('nut', 4, 'g'), ('shell', 4, 's'), ('clay', 4, 's'), ('frog', 2, 's'), ('butterfly', 3, 'g'), ('cave', 1, 'g'), ('seed', 1, 'g')):
            for _ in range(n): self.add(kind, on=on)
# an island is good when the border is all water and all land is connected; the biggest good one wins
def good(w):
    g = w.ground; land = sum(c != 'w' for r in g for c in r); edge = g[0]+g[-1]+''.join(r[0]+r[-1] for r in g)
    seen = {next((x, y) for y in range(MH) for x in range(MW) if g[y][x] != 'w')}; q = list(seen)
    while q:
        x, y = q.pop()
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x+d[0], y+d[1])
            if 0 <= n[0] < MW and 0 <= n[1] < MH and n not in seen and g[n[1]][n[0]] != 'w': seen.add(n); q.append(n)
    return set(edge) == {'w'} and len(seen) == land and land
seed = max(range(60), key=lambda s: good(Small(s)) or 0); w = Small(seed); print('island', seed, 'land', good(w), 'things', len(w.things)); print('\n'.join(w.ground))
G = {'g': 0, 's': 1, 'w': 2}; tab('ground', [G[c] for r in w.ground for c in r])
# wet[pos] = offset to the nearest water within 7 tiles, packed as (dx+8)<<4 | (dy+8), 0 = none
wet = []
for y in range(MH):
    for x in range(MW):
        d = min(((abs(a-x)+abs(b-y), a-x, b-y) for b in range(max(0, y-7), min(MH, y+8)) for a in range(max(0, x-7), min(MW, x+8)) if w.ground[b][a] == 'w'), default=None); wet.append((d[1]+8) << 4 | (d[2]+8) if d else 0)
tab('wet', wet)
th = [t for t in w.things.values()]; assert len(th) < 90; tab('thk', [K[t.kind] for t in th]); tab('thx', [t.x for t in th]); tab('thy', [t.y for t in th]); h.append('#define NTH0 %d' % len(th))
# where the two come ashore: two beach tiles next to each other
s = [(x, y) for y in range(MH) for x in range(MW) if w.ground[y][x] == 's' and (x, y) not in w.at]; land = min(s, key=lambda p: p[0]+abs(p[1]-10)/9); second = min((p for p in s if p != land), key=lambda p: abs(p[0]-land[0])+abs(p[1]-land[1])+(p[0] == land[0])*.5)
tab('startx', [land[0], second[0]]); tab('starty', [land[1], second[1]])
# world rules as 11 byte records, searched top down by act() in main.c, first match wins:
# verb, held, thing, event, thing becomes, held becomes, 4 need changes (1/128 units), special action number
# rules: verb, held, thing, event, thing becomes, held becomes, food, rest, warmth, company, wonder (1/128), special
# 255 = any / unchanged, 254 = the thing disappears
ANY, KEEP, GONE = 255, 255, 254; R = []
def rule(v, held, k, e, to=KEEP, hand=KEEP, sp=0, **d): R.append([V[v], ANY if held == '*' else K[held or 'none'], ANY if k == '*' else K[k or 'none'], E[e], K[to] if to in K else to, K[hand] if hand in K else hand]+[round(128*d.get(n, 0)) for n in world.NEEDS[:4]]+[sp])
for k, e, f in (('berry', 'tasty', -.3), ('kernel', 'very_tasty', -.42), ('grilledfish', 'feast', -.85), ('fish', 'yuck', -.12)): rule('eat', '*', k, e, GONE, food=f)
rule('eat', '*', 'melon', 'feast', GONE, sp=1, food=-.75); rule('eat', '*', 'jam', 'feast', GONE, sp=2, food=-.8, warmth=-.25); rule('eat', '*', 'berrybush', 'tasty', 'bush', food=-.34); rule('eat', '*', 'melonplant', 'feast', 'sprout', food=-.75)
rule('eat', '*', 'mushroom', 'sick', GONE, rest=.3, food=.05); rule('eat', '*', 'nut', 'too_hard'); rule('eat', '*', '*', 'yuck', food=.01)
rule('touch', '*', 'friend', 'cuddle', sp=3, company=-.45, warmth=-.08); rule('touch', '*', 'fire', 'hot', rest=.12, warmth=-.15); rule('touch', '*', 'water', 'wet', warmth=.08); rule('touch', '*', 'tree', 'leaves', sp=4)
rule('touch', '*', 'frog', 'hop', sp=5); rule('touch', '*', 'butterfly', 'flutter', sp=5); rule('touch', '*', 'mirror', 'myself', company=-.05); rule('touch', '*', 'bell', 'ring', sp=6); rule('touch', '*', 'drum', 'boom', sp=7); rule('touch', '*', 'ball', 'rolled', sp=8)
for k, e in (('lamp', 'light'), ('shell', 'sea_sound'), ('flower', 'smells_nice'), ('book', 'pictures'), ('cube', 'hums'), ('bottle', 'empty')): rule('touch', '*', k, e, sp=9 if k == 'cube' else 0)
rule('touch', '*', '*', 'nothing')
rule('take', None, 'berrybush', 'picked', 'bush', 'berry'); rule('take', None, 'melonplant', 'picked', 'sprout', 'melon'); rule('take', '*', '*', 'cant_take', sp=10)
rule('drop', None, None, 'nothing'); rule('drop', '*', None, 'put_down', sp=11); rule('give', '*', 'friend', 'gift_welcome', sp=12, company=-.4)
u = lambda *a, **k: rule('use', *a, **k)
u('stone', 'nut', 'nut_open', 'kernel'); u('stone', 'stone', 'sparks', sp=13); u('stone', 'stick', 'fire_born', 'fire', sp=14, warmth=-.2); u('stick', 'fire', 'fire_fed', hand=None or 'none', sp=15, warmth=-.1); u('waterpot', 'fire', 'fire_out', GONE, 'pot'); u('clay', 'fire', 'pot_made', hand='pot')
u('pot', 'water', 'pot_filled', hand='waterpot'); u('pot', 'berrybush', 'pot_filled', 'bush', 'berrypot'); u('berrypot', 'fire', 'jam_made', hand='jam'); u('fish', 'fire', 'grilled', hand='grilledfish'); u('bottle', 'water', 'sent', hand='none', company=-.15); u('stick', 'water', 'ripples', sp=16)
for k in ('drum', 'bell', 'pot'): u('stick', k, 'music', sp=17)
for k in ('sprout', 'bush', 'flower'): u('waterpot', k, 'watered', hand='pot', sp=18)
u('stone', 'mirror', 'broke', 'shell', sp=19, company=.05); u('stone', 'pot', 'broke', GONE, sp=19, company=.05); u('stone', 'lamp', 'broke', GONE, sp=19, company=.05); u('seed', None, 'nothing', sp=20); u('stick', None, 'nothing', sp=21); u('*', '*', 'nothing')
rule('watch', '*', 'sky', 'nothing', sp=22)
for k in ('butterfly', 'flower', 'drawing', 'fire', 'frog', 'fish'): rule('watch', '*', k, 'pretty')
rule('watch', '*', '*', 'nothing'); tab('rules', [x for q in R for x in q]); h.append('#define NRULES %d' % len(R)); assert len(R[0]) == 11
tab('carry', [world.KINDS[k][0] if k in world.KINDS and k != 'bottle' else 0 for k in KIND])  # their boat stays on the beach
tab('block', [world.KINDS[k][1] if k in world.KINDS else 0 for k in KIND]); tab('joy', [life.JOY.get(e, 0)*256 for e in E]); tab('dullev', [int(e in ('nothing', 'cant_take', 'yuck', 'too_hard')) for e in E])
# need cost curves: weight * need^1.6, 128 steps, same formula as life.comfort() on the PC
# feelings: cost of a need, 128 steps, 4096 = 1.0
for n in world.NEEDS: tab('cost_'+n, [life.WEIGHT[n]*(i/127)**1.6*4096 for i in range(128)], None if n in ('food', 'rest') else 'DATA', word=1)
h.append('extern unsigned *costs[];'); o.append('        .export _costs\n_costs: .addr '+','.join('_cost_'+n for n in world.NEEDS))
# less = novelty decay, isq = 1/sqrt(n) curiosity, gumbel = random noise that turns "pick the best"
# into softmax sampling (temperature .07), light_ = daylight for 48 half hours
tab('less', [min(255, 256/math.sqrt(1+(4*i+2)/12)) for i in range(64)]); tab('isq', [min(255, 256*.8/math.sqrt(1+n)) for n in range(32)]); rr = random.Random(3); tab('gumbel', [max(-1100, min(1500, -math.log(-math.log((i+.5)/256))*.07*4096)) for i in rr.sample(range(256), 256)], word=1, typ='int')
L = [max(0, min(1, .5+1.4*math.sin((i/2-6.5)/24*2*math.pi))) for i in range(48)]; tab('light_', [v*255 for v in L])
# SENTENCES. Picked from voices.py, then compressed: the most frequent pair of bytes gets a new code
# 128..255, repeatedly (byte pair encoding, recursive). main.c out() expands it while printing.
# sentences: \1 thing, \2 held thing, \3 friend, \4 day. Pairs of characters packed into 128 to 255
T = []; IX = collections.defaultdict(lambda: 255)
def say(key, s): 
    s = s.replace('{x}', '\1').replace('{h}', '\2').replace('{f}', '\3').replace('{d}', '\4'); assert '{' not in s, s; IX[key] = len(T); T.append(s.replace("\\'", "'"))
for e in E:
    if e in ('sent', 'letter'): continue           # no sea post on this machine
    for i in (0, 1):
        if e in voices.FIRST: say(('f', e, i), voices.FIRST[e][i][0])
        if e in voices.AGAIN: say(('a', e, i), voices.AGAIN[e][i][0])
X = [('word', voices.WORD), ('miss', voices.MISHEARD), ('see', voices.SEE), ('sky', voices.SKY), ('lonely', voices.LONELY), ('evening', None), ('arrive', None)]
own = {'evening': (['day \4. the island is smaller. the evening is the same size.', 'day \4. if you add up all the small things it was a big day.', 'day \4. sixty-four kilobytes. enough for two.'], ['day \4: ate, slept, judged.', 'day \4. \3 was fine. do not quote me.', 'day \4. the island is still in the right place. checked.']),
       'arrive': (['the bottle opened. this is a smaller sky. \3 is next to me. so it is home.'], ['new beach. it has corners. i will allow it.'])}
for n, b in X:
    q = own[n] if b is None else b; m = max(len(z) for z in q); h.append('#define N_%s %d' % (n, m))
    for i in (0, 1):
        for j in range(m): say((n, i, j), q[i][j % len(q[i])])
    tab('t_'+n, [IX[n, i, j] for i in (0, 1) for j in range(m)])
for i, s in enumerate(('S T O W A W A Y S', 'two small minds from another island.', 'nobody plays them. they learn.')): say(('title', i), s)
h.append('#define N_title 3'); tab('t_title', [IX['title', i] for i in range(3)])
tab('t_first', [IX['f', e, i] for i in (0, 1) for e in E]); tab('t_again', [IX['a', e, i] for i in (0, 1) for e in E]); assert len(T) < 250
raw = sum(map(len, T))+len(T); seq = [[ord(c) for c in s] for s in T]; assert all(c < 128 for s in seq for c in s), 'odd character'; pairs = []
while len(pairs) < 128:
    cn = collections.Counter(p for s in seq for p in zip(s, s[1:])); p, n = cn.most_common(1)[0]
    if n < 4: break
    c = 128+len(pairs); pairs.append(p)
    for s in seq:
        i = 0
        while i < len(s)-1:
            if (s[i], s[i+1]) == p: s[i:i+2] = [c]
            i += 1
# 'HIGH' segment = RAM under $d000
print('sentences', len(T), 'bytes', raw, 'packed', sum(len(s)+1 for s in seq)+2*len(pairs)); tab('pairs', [x for p in pairs for x in p], 'HIGH')
tab('sent', [c for s in seq for c in s+[0]], 'HIGH'); off = [0]
for s in seq: off.append(off[-1]+len(s)+1)
tab('soff', off[:-1], 'HIGH', word=1)
for n, k in (('NONE', 'none'),): h.append('#define K_NONE %d' % K[k])
h += ['#define K_%s %d' % (k.upper(), i) for k, i in K.items() if k != 'none']+['#define V_%s %d' % (v.upper(), i) for v, i in V.items()]+['#define E_%s %d' % (e.upper(), i) for e, i in E.items()]+['#define T_%s %d' % (n.upper(), i) for n, i in TILE.items()]+['#define T_LET %d' % len(TILE)]
# colour tables: 64 entries per picture set, sets = (day, dusk, night) x (normal, snow)
# pictures
tab('ktile', [TILE.get(k, 0) for k in KIND]); DAYC = dict(bush=5, berrybush=2, berry=2, tree=5, nut=9, kernel=8, stick=9, stone=12, flower=4, mushroom=2, shell=1, clay=8, fire=2, pot=9, jam=2, berrypot=2, waterpot=6, fish=11, grilledfish=8, seed=9, sprout=5, melonplant=5, melon=8, bell=8, drum=2, mirror=6, ball=2, lamp=0, book=4, cube=6, frog=5, butterfly=10, drawing=9, cave=11, bottle=1)
DUSK = dict(DAYC, bush=13, berrybush=10, tree=0, nut=9, kernel=7, stone=15, berrypot=10, waterpot=14, fish=15, frog=13, sprout=13, melonplant=13, melon=7, bell=7, fire=7, mirror=3, ball=10, lamp=1, cube=3, butterfly=7, cave=0, seed=7, drum=9, flower=10)
NIGHT = dict(DUSK, bush=5, berrybush=2, tree=5, stick=9, stone=12, flower=4, mushroom=2, shell=15, clay=9, pot=8, drawing=8, book=4, cave=12, nut=9, drum=2)
WHITE = dict(DAYC, shell=15, bottle=3); base = (dict(tuft=5, tuft2=5, sand=8, wave=1), dict(tuft=13, tuft2=13, sand=7, wave=14), dict(tuft=11, tuft2=11, sand=12, wave=14))
ct = []
for snow in (0, 1):
    for ph, C in enumerate((DAYC, DUSK, NIGHT)):
        C = dict(WHITE if snow and ph == 0 else C, **base[ph]); C['canopy'] = C['tree']
        if snow: C.update(tuft=15 if ph == 0 else 1 if ph == 1 else 12, tuft2=15 if ph == 0 else 1 if ph == 1 else 12)
        if snow and ph == 1: C.update(shell=11, stone=11, lamp=0, bush=5, sprout=5, frog=5)
        ct += [C.get(n, 0) for n in TILE]+[0]*(64-len(TILE))
tab('tcol', ct); tab('sky_', [13, 7, 14, 5, 8, 6, 0, 11, 6, 1, 7, 14, 15, 8, 6, 11, 12, 6]); tab('letters', [LET.index(chr(97+i))+len(TILE) if chr(97+i) in LET else 0 for i in range(26)])
o.append('        .segment "GFX"\n        .export _tiles\n_tiles: .byte '+'\n        .byte '.join(','.join(map(str, c)) for c in chars)); o.append('        .segment "SPR"\n        .export _shapes\n_shapes: .byte '+'\n        .byte '.join(','.join(map(str, s)) for s in SPR))
open('build/data.s', 'w').write('\n'.join(o)+'\n'); open('build/data.h', 'w').write('\n'.join(h)+'\n')
