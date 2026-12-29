# ============================================================================
# lib2.py : score compiler for the 18 track player (player.asm): 9 SID voices
# and 9 OPL FM voices, bars of 12 rows. score.py imports it; emit() returns
# the text of build/music.asm (frequency tables, wavetables, instruments, FM
# patches, filter programs, order lists and patterns).
# ============================================================================
"""Score compiler for the 18 track player: 9 SID voices, 9 FM voices, bars of ROWS rows"""
import re, sys

from lib import nn, WT, INS, QUAL       # tables shared with the old compiler
NSV, NCH, NSID, ROWS = 9, 18, 3, 12     # SID voices, tracks, SIDs, rows per bar
A = lambda n: 128+n                     # fixed note marker for wavetables
# extra percussion and bird wavetables
WT.update({'brush':([(0x81,A(91))],0), 'ride':([(0x81,A(95)),(0x81,A(93)),(0x80,A(95))],2), 'bird':([(0x11,0),(0x11,5),(0x11,9),(0x11,3)],0),
 'chirp':([(0x11,0),(0x11,2),(0x11,4),(0x11,7),(0x11,9),(0x10,12)],5), 'plk':([(0x41,12),(0x41,0)],1), 'thud':([(0x81,A(60)),(0x11,A(36)),(0x11,A(31)),(0x11,A(28)),(0x10,A(25))],4)})
# ad sr wavetable pw(hi) pwstep vibdelay vibdepth detune glide filter -
# instruments, same tuple as in lib.py without the digi column
INS.update({
 'song': (0x19,0x99,'pad', 7,0x0c,16,2,0,0x090,0,0), 'songR':(0x2a,0x79,'pad',9,0x0a,20,2,9,0x090,0,0),
 'hum':  (0x3a,0x9a,'tri', 8,0x00,18,2,0,0x070,0,0), 'one': (0x09,0x28,'plk',5,0x14,20,1,0,0x080,0,0),
 'sub2': (0x18,0x78,'tri', 8,0x00,99,0,0,0x100,0,0), 'brush':(0x46,0x00,'brush',8,0,99,0,0,0x80,0,0), 'ride':(0x04,0x00,'ride',8,0,99,0,0,0x80,0,0),
 'p1':(0x8a,0x7b,'pad',7,0x07,40,1,0,0x40,0,0), 'p2':(0x9a,0x7b,'pad',5,0x0b,36,1,6,0x40,0,0), 'p3':(0xaa,0x6b,'pad',9,0x09,44,1,11,0x40,0,0),
 'bird':(0x03,0x02,'bird',8,0,99,0,0,0x80,0,0), 'chirp':(0x12,0x13,'chirp',8,0,99,0,0,0x80,0,0), 'tock':(0x03,0x00,'tick',8,0,99,0,0,0x80,0,0), 'thud':(0x06,0x05,'thud',8,0,99,0,0,0x80,0,0)})
# OPL patch of one operator: mul = frequency multiple, tl = level (0 = loud),
# ar/dr/sl/rr = envelope, wave 0-3, ksl = level falls with pitch, sus = hold at
# sustain level, vib/am = chip LFO, ksr = envelope faster for high notes.
# r20/r60/r80/e0 are the values for registers $20, $60, $80, $e0.
def op(mul, tl, ar, dr, sl, rr, wave=0, ksl=0, sus=1, vib=0, am=0, ksr=0):
    return dict(r20=am<<7|vib<<6|sus<<5|ksr<<4|mul, tl=tl, ksl=ksl<<6, r60=ar<<4|dr, r80=sl<<4|rr, e0=wave)
# modulator, carrier, feedback; carrier tl = level
FM = {
 'ep':   (op(1,30,15,3,3,4,sus=0), op(1,11,15,3,4,5,sus=0,ksl=2), 3),
 'epb':  (op(5,34,15,5,4,5,sus=0), op(1,12,15,3,4,4,sus=0,ksl=2), 1),
 'bass': (op(1,20,14,4,3,6), op(1,4,13,4,4,7), 2),
 'pizz': (op(1,16,15,6,8,7,sus=0), op(1,5,15,5,8,7,sus=0), 1),
 'vibes':(op(4,38,15,4,4,4,sus=0), op(1,9,14,3,3,4,sus=0,am=1), 0),
 'flug': (op(1,26,8,2,2,7,vib=1), op(1,10,8,1,1,7,vib=1), 4),
 'cel':  (op(4,30,15,5,6,5,sus=0), op(2,13,15,4,6,5,sus=0), 0),
 'mar':  (op(4,28,15,8,10,8,sus=0), op(1,8,15,6,10,7,sus=0), 0),
 'glass':(op(3,34,4,2,2,4,vib=1), op(1,18,4,2,1,4), 0),
 'bell': (op(7,20,15,2,5,2,sus=0), op(2,8,15,2,8,2,sus=0), 2),
 'hum':  (op(5,34,12,2,6,2,sus=0), op(1,14,13,2,9,2,sus=0,am=1), 0),
 'str':  (op(1,28,5,1,1,5,vib=1), op(1,16,5,1,1,5,vib=1), 6),
}
N = None
# "C4:6 ~D4:6 r:12" -> [(note, instrument, rows, legato, velocity)]
def mel(txt, ins, key=0, v=0):
    ev = []
    for t in txt.replace('|',' ').split():
        n, d = t.split(':'); leg = n[0]=='~'; n = n.lstrip('~')
        ev.append((N if n in 'r-' else nn(n)+key, ins, int(d), leg, v))
    return ev
rows = lambda ev: sum(e[2] for e in ev)
rest = lambda n: [(N,None,n,False,0)] if n else []
def fit(ev, n):
    o = []; p = 0                       # cut or pad an event list to n rows
    for a,i,d,l,v in ev:
        if p >= n: break
        d = min(d, n-p); o.append((a,i,d,l,v)); p += d
    return o + rest(n-p)
def delay(ev, r, ins=None, v=0, key=0): return fit(rest(r)+[(a if a is N else a+key, ins or i, d, l, w+v) for a,i,d,l,w in ev], rows(ev))  # echo: shift right r rows, optionally other instrument, quieter (v), transposed
# score: s.t = 18 event lists, s.f = filter programs by (sid, bar)
class Tune:
    def __init__(s, bars): s.n = bars; s.t = [[] for _ in range(NCH)]; s.f = {}
    def put(s, ch, bar, ev):
        """Place events at a bar, fill the gap with silence"""
        r = rows(s.t[ch]); assert r <= bar*ROWS, (ch, r/ROWS, bar); s.t[ch] += rest(bar*ROWS-r) + ev
    def filt(s, sid, bar, *prog): s.f[(sid,bar)] = prog
KEEP = 0
# emit(score, loop bar, extra instruments only the interrupt plays)
def emit(tn, loop=None, extra=((), ())):
    nb = tn.n
    for c in range(NCH): tn.put(c, nb, [])  # pad every track to full length
    F = [N]; pid = {}
    for k, pr in tn.f.items():          # filter programs: stored once, jumps made absolute; entry 0 is "none"
        if pr in pid: continue
        s0 = pid[pr] = len(F)
        for r in pr: F.append(('jmp', s0+r[1]) if r[0]=='jmp' else r)
    us, uf = list(extra[0]), list(extra[1])  # SID and FM instruments get separate numbering; extras come first
    for c, tr in enumerate(tn.t):
        for e in tr:
            u = us if c < NSV else uf
            if e[0] is not N and e[1] not in u: u.append(e[1])
    pats = {}; order = []; active = []
    for ci, tr in enumerate(tn.t):      # sid is a flag here (true for tracks 0-8)
        sid = ci < NSV; IN = {k:i for i,k in enumerate(us if sid else uf)}
        bars = [[] for _ in range(nb)]; pos = 0; act = [0]*nb
        for i,(n,ins,d,leg,v) in enumerate(tr):
            nx = tr[(i+1)%len(tr)]; hr = sid and nx[0] is not N and not nx[3] and n is not N; first = True  # hard restart only for SID tracks, before a fresh note
            while d:                    # split events over bar borders
                k = min(d, ROWS-pos%ROWS); b = pos//ROWS
                if n is not N: act[b] = 1  # act: which tracks sound in which bar
                bars[b].append((n if first else 'hold', ins, k, leg and first, hr and k==d, v)); pos += k; d -= k; first = False
        assert pos == nb*ROWS
        active.append(act); o = []
        for bar in bars:                # serialise one bar: instrument, velocity (FM), legato only when needed
            by = []; cur = cv = N
            for n, ins, k, leg, hr, v in bar:
                if n not in (N,'hold'):
                    if ins != cur: by.append(0x80+IN[ins]); cur = ins
                    if not sid and v != cv: assert 0 <= v < 16, v; by.append(0xd0+v); cv = v
                    if leg: by.append(0xc0)
                    assert 0 <= n < 96, n
                by += [0x7f if n=='hold' else 0x7e if n is N else n, k | (0x80 if hr else 0)]  # pitch byte ($7f hold, $7e off), then rows | hard restart bit
            o.append(pats.setdefault(tuple(by), len(pats)))  # identical bars share one pattern
        order.append(o)
    out = []
    def tab(l, v):
        out.append(l)
        for i in range(0, len(v), 16): out.append('        .byte '+','.join('$%02x'%(x&255) for x in v[i:i+16]))
    wtw, wtn, wpos = [], [], {}
    for k in {INS[i][2]:0 for i in us}:
        rw, lp = WT[k]; wpos[k] = len(wtw)
        for w,n in rw: wtw.append(w); wtn.append(n)
        wtw.append(0xff); wtn.append(wpos[k]+lp)
    assert len(wtw) < 256
# frequency tables: SID = f * 2^24 / 985248 (PAL)
    out += ['NBARS = %d'%nb, 'LOOPBAR = %d'%(nb-1 if loop is None else loop)]
    fr = [min(65535, round(440*2**((n-57)/12)*16777216/985248)) for n in range(128)]
    tab('flo', fr); tab('fhi', [x>>8 for x in fr]); tab('wtw', wtw); tab('wtn', wtn)
    I = [INS[i] for i in us]
    for l, fn in (('i_ad',lambda i:i[0]),('i_sr',lambda i:i[1]),('i_wt',lambda i:wpos[i[2]]),('i_pw',lambda i:i[3]),('i_ps',lambda i:i[4]),('i_vd',lambda i:i[5]),
        ('i_vs',lambda i:i[6]),('i_dt',lambda i:i[7]),('i_gl',lambda i:i[8]),('i_gh',lambda i:i[8]>>8),('i_fl',lambda i:i[9])): tab(l, [fn(i) for i in I])
# OPL: F-number = f * 2^(20-block) / 49716 (chip sample rate 3.58 MHz / 72),
# block = smallest octave shift that keeps it in 10 bits. hi byte = $20 (key
# on) | block << 2 | top two bits.
    lo, hi = [], []
    for n in range(96):
        f = 440*2**((n-57)/12); bl = 0
        while f*2**(20-bl)/49716 > 1023: bl += 1
        x = round(f*2**(20-bl)/49716); lo.append(x); hi.append(0x20|bl<<2|x>>8)
    tab('fmlo', lo); tab('fmhi', hi)
# 10 bytes per FM patch, in the order fmpatch writes them; carrier TL apart
    fp = []; P = [FM[i] for i in uf]
    for m,c,fb in P: fp += [m['r20'],m['ksl']|m['tl'],m['r60'],m['r80'],m['e0'],c['r20'],c['r60'],c['r80'],c['e0'],fb<<1]
    assert len(fp) < 256; tab('fp', fp); tab('fp_vol', [p[1]['tl'] for p in P]); tab('fp_ksl', [p[1]['ksl'] for p in P])
# filter programs: 8 byte steps, step 0 unused
    f = [0]*8
    for r in F[1:]: f += [r[1],0,0,0,0,255,0,0] if r[0]=='jmp' else [r[0],r[1],r[2],r[3]&255,(r[3]>>8)&255,r[4],0,0]
    assert len(f) <= 256, len(f)/8; tab('ft', f)
    for s in range(NSID): tab('ford%d'%s, [pid[tn.f[(s,b)]] if (s,b) in tn.f else 0 for b in range(nb)])
    out += ['fordl   .byte '+','.join('<ford%d'%s for s in range(NSID)), 'fordh   .byte '+','.join('>ford%d'%s for s in range(NSID))]
    out.append('        .align 256\nordold')  # page aligned order lists, one .word per bar and track
    for c, o in enumerate(order): out += ['ord%d'%c, '        .word '+','.join('p%d'%p for p in o)]
    out += ['ordl    .byte '+','.join('<ord%d'%c for c in range(NCH)), 'ordh    .byte '+','.join('>ord%d'%c for c in range(NCH))]
    late = set()                        # "late" is always empty here: patold holds all patterns, patnew none
    out.append('patold')
    for p, i in pats.items():
        if i not in late: tab('p%d'%i, p)
    out.append('patnew')
    for p, i in pats.items():
        if i in late: tab('p%d'%i, p)
    return '\n'.join(out)+'\n', len(pats), sum(map(len,pats)), active
