# ============================================================================
# song.py : the 95 second story. Places the learned sounds as notes for the
# two birds, writes the hand composed accompaniment (SID 2 + FM) as a timed
# register stream, and the captions/sky changes. Writes build/song.asm and
# build/song2.asm. t_sing.py imports ev, R and END.
# ============================================================================
"""The tune: events for the two singers, stream for the second chip and FM, what is shown. build/song.asm, build/song2.asm"""
import numpy as np
NAMES = 'voice phone camera alarm strike blip paper chime'.split(); VO, PH, CA, AL, ST, BL, PA, CH = range(8)  # sound numbers
D = np.load('learned.npz'); R = {n: D[n] for n in NAMES}; L = [len(R[n]) for n in NAMES]; NAT = {VO: 57.4, PH: 80.69, CA: 60, AL: 119.62, ST: 69.99, BL: 95.3, PA: 60, CH: 100.06}  # learned.npz: per sound an array (pictures, 18). NAT = natural MIDI pitch
Q = 6; BAR = 16*Q; ev = [[], []]; seen = []; sid = {}; W = {}  # Q = frames per sixteenth; ev = the two singers
def t_(bar, s=0): return int(round(bar*BAR+s*Q))  # frame of bar + sixteenth
# sing: ratio = 128 * 2^(semitones/12), at most 255 (almost an octave up);
# step 64 = original speed; first/last = part of the sound
def sing(who, t, snd, note=None, vol=15, step=1., first=0, last=None):
    """note: the pitch wanted, None as it was heard. step: speed"""
    r = 128 if note is None else int(round(128*2**((note-NAT[snd])/12))); assert 1 <= r <= 255, (snd, note, r); ev[who].append((t, snd, r, int(round(step*64)), first, min(L[snd], last or L[snd]), vol))
def text(t, s): seen.append((t, 0, s))
def icon(t, i): seen.append((t, 1, i))
def sky(t, n): seen.append((t, 2, n))
def w(t, *p): sid.setdefault(t, []).extend(p)  # w: register writes of the stream at frame t
hz = lambda n: 440*2**((n-69)/12)
# FM patches. OP = modulator operator of channels 0-8
# ---- FM: three for the chord, bass, flute, glass ----
OP = [0, 1, 2, 8, 9, 10, 16, 17, 18]; fmi = [(1, 0x20), (8, 0), (0xbd, 0)]
# patch(channel, modulator, carrier, $c0 value)
def patch(c, m, k, fb):
    for o, p in ((OP[c], m), (OP[c]+3, k)): fmi.extend(((0x20+o, p[0]), (0x40+o, p[1]), (0x60+o, p[2]), (0x80+o, p[3]), (0xe0+o, p[4])))
    fmi.append((0xc0+c, fb)); fmi.append((0xb0+c, 0))
for c in (0, 1, 2): patch(c, (0x21, 0x22, 0x52, 0x34, 0), (0x21, 0x12, 0x42, 0x25, 0), 0x04)        # soft chord
patch(3, (0x21, 0x18, 0xf4, 0x47, 0), (0x21, 0x08, 0xf3, 0x47, 0), 0x08)                            # bass
patch(4, (0x62, 0x26, 0x62, 0x25, 0), (0x61, 0x0d, 0x71, 0x26, 0), 0x02)                            # flute
patch(5, (0x07, 0x1c, 0xf4, 0x25, 0), (0x02, 0x10, 0xf3, 0x25, 0), 0x00)                            # glass
b0 = [0]*9
# fm note: F-number and block for the OPL, key on at t, key off at t+l
def fm(t, c, n, l, vol=None):
    """a tone of l pictures"""
    f = hz(n); b = 0
    while f*2**(20-b)/49716 > 1000: b += 1
    x = int(round(f*2**(20-b)/49716))
    if vol is not None: w(t, 0x40+OP[c]+3, vol)
    w(t, 0xa0+c, x & 255, 0xb0+c, 0x20 | b << 2 | x >> 8); w(t+l, 0xb0+c, b << 2 | x >> 8)
def s2(t, v, n, l, wave=0x40, ad=0x08, sr=0x00, pw=0x800):  # s2: a note on SID 2 voice v, gate off after l frames
    x = int(round(hz(n)*16777216/985248)); w(t, v*7+5, ad, v*7+6, sr, v*7, x & 255, v*7+1, x >> 8, v*7+2, pw & 255, v*7+3, pw >> 8, v*7+4, wave | 1); w(t+l, v*7+4, wave)
def cut(t, hz_, res=0x40, on=3, vol=0x1c): w(t, 22, min(255, int(hz_/46)), 23, res | on, 24, vol)  # cut: cutoff, resonance/routing, mode/volume of SID 2
# chord -> (bass note, three chord notes, note of the phone)
# ---- chords: bass, three above, root of the phone's third ----
C = {'Em': (40, (59, 64, 67), 67), 'C': (36, (60, 64, 67), 72), 'G': (43, (59, 62, 67), 67), 'D': (38, (57, 62, 66), 74), 'Am': (45, (60, 64, 69), 72), 'Em9': (40, (62, 66, 67), 67), 'F#m': (42, (57, 61, 66), 69), 'A': (45, (57, 61, 64), 69), 'E': (40, (59, 64, 68), 76), 'Bm': (47, (59, 62, 66), 74), 'Dm9': (38, (57, 61, 64), 74)}
# helpers: chord pad, bass (FM, doubled on SID), arpeggio, drum beat made of
# learned sounds, melody
def pad(bar, ch, vol=0x12, l=1.):
    for c, n in enumerate(C[ch][1]): fm(t_(bar), c, n, int(l*BAR)-4, vol)
def bass(bar, ch, pat=((0, 3), (3, 3), (6, 2), (10, 2), (12, 3)), both=True):
    n = C[ch][0]
    for i, (s, l) in enumerate(pat):
        m = n+(12 if i == 3 else 0); fm(t_(bar, s), 3, m, l*Q-2, 0x08)
        if both: s2(t_(bar, s), 0, m, l*Q-2, 0x40, 0x09, 0x40, 0x600+(i*0x80))
def arp(bar, ch, vol=0x07, dens=2, oct=12):
    ns = C[ch][1]; o = [ns[0], ns[1], ns[2], ns[1]+12, ns[2], ns[1], ns[2], ns[1]]
    for i in range(0, 16, dens): s2(t_(bar, i), 1+(i//dens) % 2, o[(i//dens) % 8]+oct, 5, 0x10 if (i//dens) % 2 else 0x40, vol, 0x00, 0x300+i*0x60)
def beat(bar, who, full=True, fill=False, vol=11):  # kick = message sound low, snare = camera, hat = paper
    for s in (0, 8, 10) if full else (0,): sing(who, t_(bar, s), ST, 41 if s != 10 else 39, 15, 1, 0, 5)
    if full or bar % 2:
        for s in (4, 12): sing(who, t_(bar, s), CA, None, vol, 1.4, 3, 14)
    for s in (2, 6) if fill else (2, 6, 14): sing(who, t_(bar, s), PA, 66, 6 if s != 6 else 8, 2, 16+s, 16+s+(5 if s != 6 else 9))
    if fill:
        for i, s in enumerate((13, 14, 15)): sing(who, t_(bar, s), CA, 58-2*i, 9+i, 2, 6, 14)
def melody(bar, who, line, up=0, vol=13, snd=ST):
    for s, n in line: sing(who, t_(bar, s), snd, n+up, vol)
A = [('Em', [(0, 71), (3, 76), (6, 74), (10, 71)]), ('C', [(0, 67), (3, 71), (6, 72), (10, 76), (12, 74)]), ('G', [(0, 74), (3, 71), (6, 67), (10, 69), (12, 71)]), ('D', [(0, 69), (3, 66), (6, 69), (10, 74)]), ('Em', [(0, 76), (3, 79), (6, 78), (10, 74), (12, 76)]), ('Am', [(0, 72), (3, 76), (6, 79), (10, 76)]), ('C', [(0, 76), (3, 74), (6, 72), (10, 67), (12, 71)]), ('D', [(0, 69), (4, 74), (8, 78)])]  # the tune: eight bars, (chord, [(sixteenth, note)])
# from here: the script of the piece, section by section
# ---- night ----
sky(0, 0); cut(0, 700); w(0, 2, 0, 3, 8)
for b, c in ((0, 'Em9'), (1, 'Em9'), (2, 'C'), (3, 'C')): pad(b, c, 0x16)
text(t_(0, 4), 'night. a window is open'); text(t_(1, 8), 'a bird on the wire listens to the room')
sing(0, t_(2), VO, None, 14); icon(t_(2), 0); text(t_(2, 1), 'a voice'); icon(t_(3), 255); sing(1, t_(3, 2), VO, 59, 7, .9)
# ---- the lesson ----
les = [(PH, 'the telephone', 1, 0, 'Em9'), (CA, 'the camera', 2, 0, 'C'), (ST, 'a message', 4, 0, 'G'), (BL, 'the tap', 5, 0, 'D'), (PA, 'paper', 6, 0, 'Em9'), (CH, 'the work is done', 7, 0, 'C'), (VO, 'and once more the voice', 0, 0, 'G')]
for i, (s, nm, ic, _, c) in enumerate(les):
    b = 4+i; pad(b, c, 0x14); fm(t_(b), 3, C[c][0], BAR-12, 0x0c); icon(t_(b), ic); text(t_(b), nm)
    if s == BL:
        for k in (0, 3, 6): sing(0, t_(b, k), BL, None, 13)
        for k in (8, 11, 14): sing(1, t_(b, k), BL, 93, 9)
    elif s == CA: [sing(k // 8 % 2, t_(b, k), CA, None, 13 if k < 8 else 9) for k in (0, 4, 8, 12)]
    elif s == ST: [sing(0, t_(b, k), ST, n, 14) for k, n in ((0, 70), (6, 74))]; sing(1, t_(b, 10), ST, 67, 10)
    elif s == PH: sing(0, t_(b), PH, None, 12); sing(1, t_(b, 9), PH, 79, 7)
    elif s == VO: sing(0, t_(b), VO, None, 15); sing(1, t_(b, 8), VO, 57, 11, 1.3)
    else: sing(0, t_(b), s, None, 13); sing(1, t_(b, 9), s, 98 if s == CH else 57, 9)
sky(t_(8), 1); pad(11, 'D', 0x12); fm(t_(11), 3, 38, BAR-12, 0x0a); icon(t_(11), 255); text(t_(11), 'then it sings'); beat(11, 1, False, True)
for k, n in ((0, 62), (4, 66), (8, 69), (12, 74)): sing(0, t_(11, k), ST, n, 13)
rg = np.random.default_rng(645)                         # crickets, until the beat drowns them  # fixed seed for the crickets
t = 30
while t < t_(11, 8):
    for k in range(int(rg.integers(3, 6))): s2(t+4*k, 2, 106, 2, 0x10, 0x00, 0x30 if t < t_(8) else 0x20)
    t += int(rg.integers(38, 75))
for b, c in ((28, 'C'), (29, 'D'), (30, 'Em9'), (31, 'D')):
    for i, n in enumerate(C[c][1]): s2(t_(b, 4*i), i % 2, n-12, BAR-4*i*Q-8, 0x40, 0x89, 0x50, 0x300+0x100*i) if i < 2 else None
# ---- the song, the near bird leads ----
icon(t_(12), 8); text(t_(12), 'every sound here was learned by ear')
for i, (c, l) in enumerate(A):
    b = 12+i; pad(b, c); bass(b, c); beat(b, 1, True, i % 4 == 3); melody(b, 0, l); cut(t_(b), 800+150*i)
    if i > 3: arp(b, c, 0x06)
    if i == 3: sing(0, t_(b, 13), BL, None, 12)
    if i == 7: sing(0, t_(b, 12), BL, 91, 12); sing(0, t_(b, 14), BL, 95, 13)
text(t_(16), 'tried on the chip, heard by a machine'); sky(t_(14), 2)
# ---- phones and words, the far bird leads ----
text(t_(20), 'the far one has it already'); sky(t_(20), 3); icon(t_(20), 1)
for i, (c, l) in enumerate(A):
    b = 20+i; pad(b, c); bass(b, c); beat(b, 0, True, i % 4 == 3); arp(b, c, 0x07); cut(t_(b), 1600+200*i)
    if i < 4:
        for k, le in ((0, 13), (6, 10), (10, 13)): sing(1, t_(b, k), PH, C[c][2]+(12 if C[c][2] < 72 else 0), 9, 1, 0, le)
        if i % 2: sing(1, t_(b, 14), BL, None, 9)
    else: melody(b, 1, l)
    if i in (1, 3): fm(t_(b), 5, 88 if i == 1 else 86, 60, 0x14)
icon(t_(24), 4); text(t_(24), 'it does not know what a phone is')
# ---- words only ----
sky(t_(26), 4); icon(t_(28), 0); text(t_(28), 'front'); cut(t_(28), 900)
for b, c in ((28, 'C'), (29, 'D'), (30, 'Em9'), (31, 'D')): pad(b, c, 0x10); fm(t_(b), 3, C[c][0], BAR-10, 0x08)
for s in (0, 2, 4, 6): sing(0, t_(28, s), VO, 57+s/2, 13, 1, 0, 9)
sing(1, t_(28, 8), VO, 57, 13, 1, 34, 68); text(t_(28, 8), 'center')
for s in (0, 2, 4, 6): sing(1, t_(29, s), VO, 60-s/2, 12, 1.2, 34, 50)
sing(0, t_(29, 8), VO, 62, 13, .8); text(t_(29, 8), 'front center')
sing(0, t_(30, 8), VO, 57, 14, .5, 0, 24); sing(1, t_(30, 12), VO, 64, 11, .5, 34, 68); text(t_(30, 8), 'fronnnt ... cennnter')
beat(31, 0, True, True); [sing(1, t_(31, k), CA, 60+k/4, 8+k//4, 1.6, 3, 14) for k in range(0, 16, 2)]
# ---- morning, one tone higher, both birds ----
sky(t_(32), 5); text(t_(32), 'morning'); icon(t_(32), 8); up = {'Em': 'F#m', 'C': 'D', 'G': 'A', 'D': 'E', 'Am': 'Bm'}  # morning: same tune two semitones higher
FL = [[(0, 73, 12)], [(4, 74, 4), (8, 78, 8)], [(0, 76, 12)], [(4, 71, 4), (8, 76, 8)], [(0, 81, 6), (6, 80, 6), (12, 76, 4)], [(0, 78, 12)], [(4, 74, 4), (8, 78, 8)], [(0, 80, 8), (8, 83, 8)]]  # flute line per bar (sixteenth, note, length)
for i, (c, l) in enumerate(A):
    b = 32+i; c = up[c]; pad(b, c, 0x10); bass(b, c); arp(b, c, 0x07, 1 if i > 3 else 2); cut(t_(b), 2400+300*i, 0x20); melody(b, 0, l, 2, 14)
    beat(b, 1, True, i % 4 == 3)
    for s, n, le in FL[i]: fm(t_(b, s), 4, n, le*Q-3, 0x0e)
text(t_(36), 'nobody told it how'); sky(t_(36), 6)
for i in range(4):
    b = 40+i; c = ('D', 'E', 'F#m', 'E')[i]; pad(b, c, 0x0f); bass(b, c); arp(b, c, 0x08, 1); beat(b, 1, True, i % 2 == 1); fm(t_(b), 5, C[c][1][2]+12, 50, 0x12)
    for k, n in (((0, 78), (3, 81), (6, 80), (10, 78), (12, 74)), ((0, 76), (3, 80), (6, 78), (10, 76), (12, 71)), ((0, 73), (3, 78), (6, 81), (10, 80), (12, 78)), ((0, 76), (4, 80)))[i]: sing(0, t_(b, k), ST, n, 14)
text(t_(40), ''); sky(t_(40), 7); icon(t_(43, 8), 0); sing(0, t_(43, 8), VO, None, 15)
# ---- 6:45 ----
icon(t_(44, 4), 3); text(t_(44, 4), '6:45')
for k in range(4):                                      # it got one picture of the alarm right, the 14th. That one it holds
    for q in (0, 13): sing(0, t_(44, 4+8*k)+q, AL, None, 15, .14, 14, 15)
text(t_(46, 12), 'nobody gets up. it was the bird'); icon(t_(46, 12), 255); sing(1, t_(47, 8), BL, None, 10); sing(1, t_(47, 11), BL, 93, 10); pad(47, 'A', 0x14, 1.8); sing(0, t_(48, 2), CH, 100, 11)
END = t_(49, 8); seen.append((END, 3, 1))  # END at 49.5 bars; event kind 3 = start over
# write the files
# ---- write it all down ----
if __name__ == '__main__':
    o = []; by = lambda l: o.append('        .byte '+','.join(map(str, l)))
# singers: 8 bytes per event, sorted, one event per frame at most
    for i in (0, 1):
        o.append('ev%d' % i); e = sorted(ev[i], key=lambda x: x[0]); assert len({x[0] for x in e}) == len(e), [x for x in e if [y[0] for y in e].count(x[0]) > 1]
        for t, *r in e: by([t & 255, t >> 8]+r)
        by([255, 255])
# screen events, 4 bytes, sorted by time
    tx = [r for _, k, r in seen if k == 0]; o.append('shown'); q = 0
    for t, k, r in sorted(((t, k, (tx.index(r) if k == 0 else r)) for t, k, r in seen), key=lambda x: (x[0], -x[1] if x[1] != 3 else 9)): by([t & 255, t >> 8, k, r])
    by([255, 255]); assert all(len(x) <= 40 for x in tx)
    o += ['txl     .byte '+','.join('<x%d' % i for i in range(len(tx))), 'txh     .byte '+','.join('>x%d' % i for i in range(len(tx)))]+['x%d      .text "%s"\n        .byte 0' % (i, x) if x else 'x%d      .byte 0' % i for i, x in enumerate(tx)]
    o.append('fmi'); by([v for p in fmi for v in p]+[0]); last = 0; keep = o; o = ['stream']  # FM init table, zero register ends it
# stream: offs before ons within a frame; long waits split with a dummy
    T = sorted(sid); parts = []
    for t in T:
        d = sid[t]; g = [(d[i], d[i+1]) for i in range(0, len(d), 2)]; off = [x for x in g if x[0] in (4, 11, 18, *range(0xb0, 0xb9)) and not (x[1] & (1 if x[0] < 25 else 32))]; on = [x for x in g if x not in off]; parts.append((t, off+on))
    for t, g in parts:
        while t-last > 250: by([250, 1, 8, 0]); last += 250  # the dummy writes 0 to stream register 8 = $d428 on SID 2
        assert len(g) < 120; by([t-last, len(g)]+[v for p in g for v in p]); last = t
    by([255, 0]); far_ = o; o = keep; o.append('t18l    .byte '+','.join(str(18*i & 255) for i in range(70))); o.append('t18h    .byte '+','.join(str(18*i >> 8) for i in range(70)))  # t18l/h: 18 * n, offsets of pictures
    o += ['sndl    .byte '+','.join('<s_%s' % n for n in NAMES), 'sndh    .byte '+','.join('>s_%s' % n for n in NAMES)]; open('build/song.asm', 'w').write('\n'.join(o)+'\n')
    p = far_                            # sound pictures go behind the stream in song2.asm
    for n in NAMES: p.append('s_%s' % n); p += ['        .byte '+','.join(map(str, r)) for r in R[n].tolist()]
    open('build/song2.asm', 'w').write('\n'.join(p)+'\n'); print('events', len(ev[0]), len(ev[1]), 'shown', len(seen), 'stream', sum(2+2*len(g) for _, g in parts), 'most at once', max(len(g) for _, g in parts), 'length %.1f s' % (END/50.12))
