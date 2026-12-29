# NOTE: this is the compiler of an earlier 9 voice tune. Night Shift
# imports only nn, WT, INS and QUAL from it (see lib2.py). Its emit(), mel(), Tune
# are not used in this piece.
"""Tune compiler: score to player data, only used instruments and filters"""
import re, sys
NCH, NSID = 9, 3
SEMI = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
# Note name to number: 12 * octave + semitone. 57 = A4 = 440 Hz.
def nn(s):
    m = re.fullmatch(r'([A-G])([#b]?)(\d)', s)
    return SEMI[m[1]] + {'#':1,'b':-1,'':0}[m[2]] + 12*int(m[3])

# --- wavetables: (wave, note), note 0 = pitch with glide and vibrato, abs = 128 + n
# A(n): absolute pitch n in a wavetable (bit 7 set), for drums and noise.
A = lambda n: 128+n
# Wavetable = list of (SID control byte, note) pairs, one pair per frame, plus the
# loop position. Control byte: $81 noise+gate, $41 pulse+gate, $21 saw, $11 triangle,
# $49 pulse+test (silent, used by sample instruments).
# Note byte: 0 = the note being played (glide and vibrato apply), 1..127 = semitones
# above it (chords), 128+n = fixed note n.
WT = {
 'lead':  ([(0x41,12),(0x41,0)], 1),
 'saw':   ([(0x81,A(88)),(0x21,0)], 1),
 'sync':  ([(0x41,24),(0x41,12),(0x41,0)], 2),
 'bass':  ([(0x41,12),(0x41,0)], 1),
 'kick':  ([(0x81,A(64)),(0x41,A(43)),(0x41,A(36)),(0x41,A(30)),(0x11,A(25)),(0x41,0)], 5),
 'snare': ([(0x81,A(70)),(0x41,A(50)),(0x41,A(45)),(0x81,A(75)),(0x81,A(72)),(0x81,A(76)),(0x81,A(70)),(0x80,A(74)),(0x41,0)], 8),
 'hat':   ([(0x81,A(94)),(0x80,A(90)),(0x80,A(94))], 2),
 'pick':  ([(0x41,12),(0x41,0)], 1),
 'pad':   ([(0x41,0)], 0),
 'dkick': ([(0x49,0)]*7+[(0x41,0)], 7),
 'dsnare':([(0x49,0)]*9+[(0x41,0)], 9),
 'dhat':  ([(0x49,0)]*9+[(0x80,A(90))], 9),
 'say':   ([(0x49,0)], 0),
 'skick': ([(0x81,A(64)),(0x41,A(43)),(0x11,A(36)),(0x11,A(31)),(0x11,A(27)),(0x11,A(24)),(0x10,A(22))], 6),
 'tri':   ([(0x11,0)], 0),
 'bell':  ([(0x11,24),(0x11,12),(0x11,0)], 2),
}
# Chord qualities and the arpeggio wavetable made for each of them.
QUAL = {'m':(0,3,7), 'M':(0,4,7), '7':(0,4,10), 'sus':(0,5,7), 'dim':(0,3,6), 'm7':(0,3,10), 'M7':(0,4,11)}
for q, t in QUAL.items():
    WT['arp'+q] = ([(0x41,12)]+[(0x41,i) for i in (t[2],t[1],t[0]) for _ in (0,1)], 1)

# Instrument: (AD, SR, wavetable, pulse width hi, pulse sweep step, vibrato delay,
# vibrato depth, detune, glide speed per frame, filter program, sample number)
INS = {
 'lead':  (0x08,0xa9,'lead', 6,0x18,14,2,0,0x140,0,0),
 'leadR': (0x08,0x99,'lead', 9,0x14,17,2,11,0x140,0,0),
 'saw':   (0x08,0xe9,'saw',  8,0x00,12,2,0,0x180,0,0),
 'sawR':  (0x08,0xc9,'saw',  8,0x00,15,2,13,0x180,0,0),
 'fast':  (0x07,0xb8,'sync', 4,0x30,14,2,0,0x200,0,0),
 'fastR': (0x07,0x98,'sync', 7,0x28,16,2,12,0x200,0,0),
 'echo':  (0x07,0x48,'lead', 9,0x20,10,2,9,0x140,0,0),
 'bass':  (0x08,0x96,'bass', 5,0x20,99,0,0,0x080,0,0),
 'bassR': (0x08,0x86,'bass', 7,0x18,99,0,5,0x080,0,0),
 'dkick': (0x00,0xf6,'dkick',15,0x00,99,0,0,0x080,0,1),
 'dsnare':(0x00,0xf6,'dsnare',8,0x00,99,0,0,0x080,0,2),
 'line':  (0x00,0xf6,'say', 15,0x00,99,0,0,0x080,0,3),
 'out':   (0x00,0xf6,'say', 15,0x00,99,0,0,0x080,0,4),
 'say':   (0x00,0xf6,'say', 15,0x00,99,0,0,0x080,0,0),
 'hat':   (0x02,0x00,'hat',  8,0x00,99,0,0,0x080,0,0),
 'heart': (0x08,0x06,'skick',8,0x00,99,0,0,0x080,0,0),
 'pick':  (0x08,0x57,'pick', 4,0x28,99,0,0,0x080,0,0),
 'soft':  (0x07,0x27,'pick', 4,0x28,99,0,0,0x080,0,0),
 'padL':  (0x89,0x8a,'pad',  7,0x09,40,1,0,0x040,0,0),
 'padR':  (0x99,0x7a,'pad',  5,0x0d,30,1,7,0x040,0,0),
 'padS':  (0xa9,0x7a,'pad', 10,0x07,50,1,13,0x040,0,0),
 'solo':  (0x9a,0xda,'tri',  8,0x00,50,2,0,0x030,0,0),
 'soloR': (0xaa,0x7b,'tri',  8,0x00,40,2,5,0x030,0,0),
 'sub':   (0x46,0xb8,'tri',  8,0x00,99,0,0,0x100,0,0),
 'bell':  (0x0a,0x0a,'bell', 8,0x00,20,1,0,0x080,0,0),
}
for q in QUAL:
    INS['arp'+q] = (0x06,0x66,'arp'+q,0,0x30,99,0,0,0x080,0,0)
    INS['Arp'+q] = (0x06,0x86,'arp'+q,0,0x30,99,0,0,0x080,0,0)

# Extra instruments added later.
WT['breath'] = ([(0x81,0)], 0); WT['music'] = ([(0x11,12),(0x11,0),(0x10,0)], 2)
WT['glass'] = ([(0x41,0),(0x11,12),(0x11,0)], 2); WT['tick'] = ([(0x81,A(80)),(0x10,A(60))], 1)
INS.update({
 'breath':(0xcc,0x4c,'breath',8,0,99,0,0,0x40,0,0), 'mbox':(0x0a,0x09,'music',8,0,30,1,0,0x80,0,0), 'mboxR':(0x0b,0x0a,'music',8,0,24,1,6,0x80,0,0),
 'glass':(0x0b,0x3a,'glass',3,0x10,20,1,0,0x80,0,0), 'glassR':(0x0b,0x2a,'glass',5,0x10,24,1,8,0x80,0,0), 'tick':(0x01,0x00,'tick',8,0,99,0,0,0x80,0,0),
 'warm':(0x29,0xba,'pad',8,0x08,18,2,0,0x60,0,0), 'warmR':(0x29,0xaa,'pad',6,0x0a,22,2,9,0x60,0,0), 'low':(0x09,0x99,'bass',6,0x10,99,0,0,0x80,0,0),
 'lowR':(0x09,0x89,'tri',6,0x10,99,0,0,0x80,0,0), 'boom':(0x09,0x09,'skick',8,0,99,0,0,0x80,0,0), 'speak':(0x00,0xf6,'say',8,0,99,0,0,0x80,0,1), 'bias':(0x00,0xf6,'say',8,0,99,0,0,0x80,0,0),
 'snap':(0x05,0x05,'snare',8,0,99,0,0,0x80,0,0), 'sweep':(0x7a,0x8b,'pad',2,0x20,99,0,0,0x18,0,0), 'sweepR':(0x7a,0x8b,'pad',4,0x24,99,0,11,0x18,0,0)})
N = None
CH = lambda s: [(nn(a), q) for a, q in (c.split(':') for c in s.split())]
def mel(txt, ins, key=0):
    """Parse 'A4:4 ~C5:2 r:2 | ...' to events (note, instrument, rows, legato)"""
    ev = []
    for t in txt.replace('|',' ').split():
        n, d = t.split(':'); leg = n[0]=='~'; n = n.lstrip('~')
        ev.append((N if n in 'r-' else nn(n)+key, ins, int(d), leg))
    return ev
rows = lambda ev: sum(e[2] for e in ev)
rest = lambda n: [(N,'pick',n,False)] if n else []
def fit(ev, n):
    """Cut or pad to n rows"""
    o = []; p = 0
    for a,i,d,l in ev:
        if p >= n: break
        d = min(d, n-p); o.append((a,i,d,l)); p += d
    return o + rest(n-p)
def delay(ev, r, ins=None): return fit(rest(r)+[(a, ins or i, d, l) for a,i,d,l in ev], rows(ev))
def voicing(c, key=0, lo=43):
    b = c[0]+key
    while b < lo: b += 12
    while b >= lo+12: b -= 12
    return [b+i-(12 if b+i >= lo+13 else 0) for i in QUAL[c[1]]]
class Tune:
    def __init__(s, bars): s.n = bars; s.t = [[] for _ in range(NCH)]; s.f = {}
    def add(s, ch, ev): s.t[ch] += ev
    def pad(s, upto):
        for c in range(NCH):
            r = rows(s.t[c]); assert r <= upto*16, (c, r/16, upto); s.t[c] += rest(upto*16-r)
    def filt(s, sid, bar, *prog): s.f[(sid,bar)] = prog
def emit(tn, samples=''):
    nb = tn.n; tn.pad(nb)
    F = [N]; pid = {}
    for k, pr in tn.f.items():
        if pr in pid: continue
        s0 = pid[pr] = len(F)
        for r in pr: F.append(('jmp', s0+r[1]) if r[0]=='jmp' else r)
    used = []
    for tr in tn.t:
        for n,i,d,l in tr:
            if n is not N and i not in used: used.append(i)
    IN = {k:i for i,k in enumerate(used)}
    pats = {}; order = []
    for ci, tr in enumerate(tn.t):
        bars = [[] for _ in range(nb)]; pos = 0
        for i,(n,ins,d,leg) in enumerate(tr):
            nx = tr[(i+1)%len(tr)]; hr = nx[0] is not N and not nx[3] and n is not N; first = True
            while d:
                k = min(d, 16-pos%16); bars[pos//16].append((n if first else 'hold', ins, k, leg and first, hr and k==d)); pos += k; d -= k; first = False
        assert pos == nb*16, (ci, pos, nb*16)
        o = []
        for bar in bars:
            by = []; cur = N
            for n, ins, k, leg, hr in bar:
                if n not in (N,'hold'):
                    if ins != cur: by.append(0x80+IN[ins]); cur = ins
                    if leg: by.append(0xc0)
                    assert 0 <= n < 96, n
                by += [0x7f if n=='hold' else 0x7e if n is N else n, k | (0x80 if hr else 0)]
            o.append(pats.setdefault(tuple(by), len(pats)))
        order.append(o)
    out = []
    def tab(l, v):
        out.append(l)
        for i in range(0, len(v), 16): out.append('        .byte '+','.join('$%02x'%(x&255) for x in v[i:i+16]))
    wtw, wtn, wpos = [], [], {}
    for k in {INS[i][2]:0 for i in used}:
        rw, lp = WT[k]; wpos[k] = len(wtw)
        for w,n in rw: wtw.append(w); wtn.append(n)
        wtw.append(0xff); wtn.append(wpos[k]+lp)
    assert len(wtw) < 256
    k = next((IN[x] for x in ('heart','boom','kick','dkick') if x in IN), 99); sn = next((IN[x] for x in ('snap','snare','dsnare') if x in IN), 99)
    out += ['KICK = %d'%k, 'SNARE = %d'%sn, 'NBARS = %d'%nb, 'LOOPBAR = %d'%(nb-1)]
    fr = [min(65535, round(440*2**((n-57)/12)*16777216/985248)) for n in range(128)]
    tab('flo', fr); tab('fhi', [x>>8 for x in fr]); tab('wtw', wtw); tab('wtn', wtn)
    I = [INS[i] for i in used]
    for l, fn in (('i_ad',lambda i:i[0]),('i_sr',lambda i:i[1]),('i_wt',lambda i:wpos[i[2]]),('i_pw',lambda i:i[3]),('i_ps',lambda i:i[4]),('i_vd',lambda i:i[5]),
        ('i_vs',lambda i:i[6]),('i_dt',lambda i:i[7]),('i_gl',lambda i:i[8]),('i_gh',lambda i:i[8]>>8),('i_fl',lambda i:i[9]),('i_dg',lambda i:i[10])): tab(l, [fn(i) for i in I])
    f = [0]*8
    for r in F[1:]: f += [r[1],0,0,0,0,255,0,0] if r[0]=='jmp' else [r[0],r[1],r[2],r[3]&255,(r[3]>>8)&255,r[4],0,0]
    assert len(f) <= 256, len(f)/8; tab('ft', f)
    for s in range(NSID): tab('ford%d'%s, [pid[tn.f[(s,b)]] if (s,b) in tn.f else 0 for b in range(nb)])
    out += ['fordl   .byte '+','.join('<ford%d'%s for s in range(NSID)), 'fordh   .byte '+','.join('>ford%d'%s for s in range(NSID))]
    for c, o in enumerate(order): out += ['ord%d'%c, '        .word '+','.join('p%d'%p for p in o)]
    out += ['ordl    .byte '+','.join('<ord%d'%c for c in range(NCH)), 'ordh    .byte '+','.join('>ord%d'%c for c in range(NCH))]
    for p, i in pats.items(): tab('p%d'%i, p)
    return '\n'.join(out)+'\n', len(pats), sum(map(len,pats))
