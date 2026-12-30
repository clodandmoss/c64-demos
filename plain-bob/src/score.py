# The music as data. Writes build/score.inc: bell frequencies, note table, wave tables,
# instruments, the three note streams, the solo and prelude tables and the filter curve.

"""Score of PLAIN BOB: build/score.inc. A blow = 8 frames, a row = 6 blows, a bar = 2 rows = 4 beats of 3 blows"""
import os
N = {n: i for i, n in enumerate(['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'G#', 'A', 'Bb', 'B'])}
def nn(s): return N[s[:-1]] + 12 * int(s[-1])
CLK = 985248; ROWS = 164
# note number = semitones from C0; A4 = 57 = 440 Hz. reg: Hz -> SID frequency word (PAL)
hz = lambda m: 440 * 2 ** ((m - 57) / 12)                       # A4 = 9 + 48
reg = lambda f: min(65535, round(f * 16777216 / CLK))
# bells: notes and the factor for their third. fc = carrier, fm = modulator frequency:
# fc + fm = 2 * note, fc - fm = third * note
BELLS = ['D5', 'C5', 'A4', 'G4', 'F4', 'D4']; TIERCE = [1.2, 1.25, 1.2, 1.2, 1.25, 1.2]   # third of the bell, in the scale
fc = [reg(hz(nn(b)) * (2 + t) / 2) for b, t in zip(BELLS, TIERCE)]; fm = [reg(hz(nn(b)) * (2 - t) / 2) for b, t in zip(BELLS, TIERCE)]
# instruments: ad, sr, wave program, pulse hi, pulse speed, vibrato depth, frames off before the end, cutoff kick
# wave tables: (control register, pitch) pairs, $FF + index = loop back
W = []; WP = {}
def wave(n, prog, loop): WP[n] = len(W); base = len(W); W.extend(prog); W.append((0xff, base + loop))
A = lambda reghi: 0x80 | reghi                                     # absolute frequency, high byte
wave('saw', [(0x21, 0)], 0)
wave('sub', [(0x41, 0)], 0)
wave('lead', [(0x41, 12), (0x41, 0)], 1)
wave('soft', [(0x11, 0)], 0)
wave('maj', [(0x41, 0), (0x41, 0), (0x41, 4), (0x41, 4), (0x41, 7), (0x41, 7)], 0)
wave('min', [(0x41, 0), (0x41, 0), (0x41, 3), (0x41, 3), (0x41, 7), (0x41, 7)], 0)
wave('kick', [(0x81, A(0x50)), (0x41, A(0x20)), (0x41, A(0x14)), (0x41, A(0x0e)), (0x41, A(0x0b)), (0x41, A(9)), (0x41, A(7)), (0x41, A(6)), (0x41, A(5)), (0x41, A(5)), (0x41, A(4)), (0x40, A(4))], 11)
wave('snare', [(0x81, A(0x60)), (0x41, A(0x1a)), (0x41, A(0x14)), (0x81, A(0x48)), (0x81, A(0x50)), (0x81, A(0x44)), (0x80, A(0x4c))], 6)
wave('hat', [(0x81, A(0x7f)), (0x80, A(0x7e))], 1)
wave('rise', [(0x81, 0)], 0)
# instruments: AD, SR, wave table, pulse high byte, pulse speed, vibrato depth,
# gate-off frames before the end, filter kick
INS = {'drone': (0x99, 0xc9, 'saw', 0, 0, 0, 6, 0), 'bass': (0x09, 0xb8, 'sub', 5, 6, 0, 3, 0x38), 'pump': (0x09, 0xb6, 'sub', 5, 6, 0, 3, 0x40),
 'pad': (0xaa, 0x7a, 'sub', 4, 9, 6, 8, 0), 'lead': (0x08, 0x99, 'lead', 6, 14, 10, 4, 0), 'maj': (0x07, 0x05, 'maj', 5, 20, 0, 2, 0), 'min': (0x07, 0x05, 'min', 5, 20, 0, 2, 0),
 'kick': (0x09, 0x08, 'kick', 8, 0, 0, 2, 0), 'snare': (0x08, 0x07, 'snare', 8, 0, 0, 2, 0), 'hat': (0x03, 0x02, 'hat', 0, 0, 0, 2, 0), 'wind': (0xcb, 0x5c, 'rise', 0, 0, 40, 8, 0), 'low': (0x99, 0xaa, 'soft', 0, 0, 0, 6, 0)}
IN = list(INS); PRE = 16; BAR = 12
# Ch: builds one stream; "to" pads with rests up to a bar, "p" plays a note for d blows
class Ch:
    def __init__(s): s.t = 0; s.ins = None; s.o = []
    def to(s, bar, blow=0):
        d = bar * BAR + blow - s.t; assert d >= 0, (bar, blow, s.t)
        if d: s.raw(0x60, d)
    def raw(s, n, d):
        s.t += d
        while d > 0: k = min(d, 255); s.o += [n, k]; d -= k; n = 0x61
    def p(s, ins, note, d):
        if ins != s.ins: s.o.append(0x80 + IN.index(ins)); s.ins = ins
        s.raw(nn(note) if isinstance(note, str) else note, d)
b, l, d = Ch(), Ch(), Ch()
# prelude: wind and a low D
# prelude: wind and a low D
l.to(0); l.p('wind', 'A6', 8 * BAR)
b.to(1); b.p('drone', 'D2', 7 * BAR)
# first course: bells, a drone under them, a line above
# course 1 (bars 8 to 27): bells, a floor under them, a line above
for root, n in [('D2', 5), ('Bb1', 3), ('C2', 2), ('D2', 2), ('F2', 3), ('G2', 2), ('Bb2', 1), ('C3', 2)]: b.p('drone', root, n * BAR)
l.to(13)
for note, n in [('F4', 3), ('G4', 2), ('A4', 2), ('C5', 3), ('Bb4', 2), ('D5', 1), ('E5', 1), ('C5', 1)]: l.p('pad', note, n * BAR)
d.to(18)
for root, n in [('D3', 2), ('F3', 3), ('G3', 2), ('F3', 1), ('G3', 2)]: d.p('low', root, n * BAR)
# second course: walking bass and drums
# course 2 (bars 28 to 47): the floor starts to walk
roots = ['D'] * 5 + ['Bb', 'Bb', 'C', 'C', 'D'] + ['F', 'F', 'C', 'C', 'D'] + ['G', 'G', 'Bb', 'Bb', 'C']; OCT = {'D': 2, 'Bb': 1, 'C': 2, 'F': 2, 'G': 2}
KIND = {'D': 'min', 'G': 'min', 'Bb': 'maj', 'C': 'maj', 'F': 'maj'}
def gallop(root, o, last=False):
    for k in range(4): b.p('pump', '%s%d' % (root, o), 2); b.p('pump', '%s%d' % (root, o + (k & 1 or k == 2)), 1)
for i, r in enumerate(roots):
    B = 28 + i; o = OCT[r]; b.to(B)
    if i < 5:
        for k in range(4): b.p('bass', '%s%d' % (r, o), 3)
    else: gallop(r, o)
    d.to(B)
    for k in range(4):
        roll = i == 19 and k >= 2
        if roll:
            for q in range(3): d.p('snare', 'C4', 1)
        else: d.p('snare' if i >= 10 and k & 1 else 'kick', 'C4', 2 if i >= 5 else 3); i >= 5 and d.p('hat', 'C4', 1)
    if i >= 8:
        l.to(B); st = [(0, 2), (2, 1), (5, 1), (6, 2), (8, 1), (11, 1)] if i < 19 else [(0, 2), (2, 1), (5, 1)]
        for a, n in st: l.to(B, a); l.p(KIND[r], r + '3' if r not in 'FG' else r + '3', n)
# third course: the old song, using only the five bell notes plus the chord floor
# course 3 (bars 48 to 67): the tune that needs five notes
TUNE = '''C5:3 | F5:5 F5:1 F5:3 A5:3 | G5:5 F5:1 G5:3 A5:3 | F5:5 F5:1 A5:3 C6:3 | D6:9 D6:3 | C6:5 A5:1 A5:3 F5:3 | G5:5 F5:1 G5:3 A5:3 | F5:5 D5:1 D5:3 C5:3 | F5:9 D6:3 |
 C6:5 A5:1 A5:3 F5:3 | G5:5 F5:1 G5:3 D6:3 | C6:5 A5:1 A5:3 C6:3 | D6:9 D6:3 | C6:5 A5:1 A5:3 F5:3 | G5:5 F5:1 G5:3 A5:3 | F5:5 D5:1 D5:3 C5:3 | F5:9 A5:3 |
 F5:5 D5:1 D5:3 C5:3 | F5:9 G5:3 | F5:5 D5:1 D5:3 C5:3 | F5:12'''
l.to(47, 9)
for x in TUNE.replace('|', ' ').split(): n, k = x.split(':'); l.p('lead', n, int(k))
HARM = ['F F', 'C C', 'F F', 'Bb Bb', 'F F', 'C C', 'Bb C', 'F F', 'F Dm', 'G C', 'F F', 'Bb Bb', 'F Dm', 'G C', 'Bb C', 'Dm Dm', 'Bb C', 'Dm Bb', 'Bb C', 'F F']
for i, h in enumerate(HARM):
    B = 48 + i; b.to(B); d.to(B)
    for hb, r in enumerate(h.split()):
        r = r.replace('m', ''); o = OCT[r]
        for k in range(2): b.p('pump', '%s%d' % (r, o), 2); b.p('pump', '%s%d' % (r, o + 1), 1)
    for k in range(4):
        if i == 19: d.p('kick', 'C4', 3) if k == 0 else d.raw(0x60, 3)
        elif i in (7, 15) and k == 3: [d.p('snare', 'C4', 1) for _ in range(3)]
        else: d.p('snare' if k & 1 else 'kick', 'C4', 2); d.p('hat', 'C4', 1)
# ending, the solo on the bells, the tolls before the start
# home: rounds, then the last line on the bells alone
b.to(68); b.p('drone', 'F2', 4 * BAR); l.to(68); l.p('pad', 'A4', 2 * BAR); l.p('pad', 'C5', 2 * BAR); d.to(68); d.p('low', 'F3', 4 * BAR)
SOLO = {}                                                          # blow of the outro -> bell
t = 0
for x in 'A4:9 F4:3 F4:6 A4:6 G4:9 F4:3 G4:6 A4:6 F4:9 D4:3 D4:6 C5:6 F4:24 D4:24'.split():
    n, k = x.split(':'); SOLO[t] = BELLS.index(n) if n != 'D4' else 5; t += int(k)
b.to(72)
for r, k in [('F2', 24), ('C2', 24), ('Bb1', 18), ('C2', 6), ('F2', 48)]: b.p('drone', r, k)
l.to(72); l.p('pad', 'F4', 24); l.p('pad', 'E4', 24); l.p('pad', 'D4', 18); l.p('pad', 'E4', 6); l.p('pad', 'F4', 48)
PREL = {}                                                          # tolls before the start
for bar in (1, 2, 3): PREL[bar * 12] = 5
for c in (b, l, d): c.o += [0x60, 255, 0xff]
# cut: filter cutoff per bar
cut = []                                                           # brightness of the floor, one value a bar
for B in range(ROWS // 2):
    if B < 8: c = 10 + B
    elif B < 28: c = 24 + (B - 8)
    elif B < 48: c = 18 + (B - 28) * 2
    elif B < 68: c = 46 + (B - 48) // 2
    else: c = max(12, 40 - (B - 68) * 4)
    cut.append(c)
hx = lambda v: ','.join('$%02x' % (x & 255) for x in v)
def tab(name, v): return '%s\n' % name + ''.join('        .byte %s\n' % hx(v[i:i + 24]) for i in range(0, len(v), 24))
os.makedirs('build', exist_ok=True)
# write all tables
with open('build/score.inc', 'w') as f:
    f.write('ROWS = %d\nPRE = %d\nKICK = %d\n' % (ROWS, PRE, IN.index('kick')))
    for n, v in [('fcl', [x & 255 for x in fc]), ('fch', [x >> 8 for x in fc]), ('fml', [x & 255 for x in fm]), ('fmh', [x >> 8 for x in fm]),
                 ('ntl', [reg(hz(m)) & 255 for m in range(96)]), ('nth', [reg(hz(m)) >> 8 for m in range(96)]),
                 ('wctl', [w[0] for w in W]), ('warp', [w[1] for w in W]), ('cuttab', cut),
                 ('solo', [SOLO.get(i, 255) for i in range((ROWS - PRE - 124) * 6)]), ('prel', [PREL.get(i, 255) for i in range(48)]),
                 ('bstr', b.o), ('lstr', l.o), ('dstr', d.o)]: f.write(tab(n, v))
    for k, n in enumerate(['iad', 'isr', 'iwp', 'ipw', 'ips', 'ivb', 'iof', 'ick']): f.write(tab(n, [WP[INS[i][k]] if k == 2 else INS[i][k] for i in IN]))
print('streams', len(b.o), len(l.o), len(d.o), 'solo', t, 'of', (ROWS - PRE - 124) * 6)
