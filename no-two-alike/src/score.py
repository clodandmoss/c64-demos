#!/usr/bin/env python3
# ============================================================================
# score.py : the arrangement of "Stille Nacht" and everything the interrupt
# needs to play along. Run by mk.sh; writes build/music.asm.
#
# Layout: 4 bars of night, then 5 verses of 16 bars each (12 bars of carol,
# 4 bars tail). 84 bars of 12 sixteenths. After the last bar the song goes
# back to bar 20 (verse 2).
#
# Tracks: 0-2 SID 1, 3-5 SID 2, 6-8 SID 3, 9-17 FM. Track 2 and FM tracks
# 16/17 are left for notes the program plays live.
# ============================================================================
"""Stille Nacht (Gruber 1818) for a crystal: 6/8 in sixteenths, 4 bars of night, five verses of 12 bars and 4 bars for the flake's own song. Loops from verse 2"""
from lib2 import *
# extra SID instruments (tuple: see lib.py)
INS.update({
 'box': (0x09,0x59,'music',8,0,24,1,0,0x80,0,0),   'boxR':(0x09,0x38,'music',8,0,20,1,7,0x80,0,0),
 'gut': (0x04,0x46,'plk',4,0x18,99,0,0,0x80,0,0),  'gutR':(0x04,0x35,'plk',6,0x18,99,0,6,0x80,0,0),
 'sing':(0x59,0x9a,'pad',6,0x0a,20,2,0,0x070,0,0), 'singR':(0x5a,0x79,'pad',8,0x0c,24,2,9,0x070,0,0),
 'low': (0x28,0x89,'tri',8,0,99,0,0,0x100,0,0),    'wind':(0xdd,0x2d,'breath',8,0,99,0,0,0x18,0,0),
 'c1':(0xaa,0x7b,'pad',7,0x07,40,1,0,0x40,0,0),    'c2':(0xba,0x7b,'pad',5,0x0b,36,1,6,0x40,0,0), 'c3':(0xba,0x6b,'pad',9,0x09,44,1,11,0x40,0,0),
 'far': (0x4a,0x9a,'tri',8,0,20,2,5,0x070,0,0),    'ice':(0x08,0x4a,'music',8,0,99,0,0,0x80,0,0)})
# FM patches: (modulator, carrier, feedback)
FM.update({
 'soft':(op(1,28,6,2,2,5,vib=1), op(1,12,5,2,1,5,vib=1), 4),
 'tower':(op(7,22,15,2,4,2,sus=0), op(2,10,15,2,7,2,sus=0), 3),
 'cel2':(op(4,32,15,5,5,4,sus=0), op(2,14,15,4,5,4,sus=0), 0)})
# chord quality -> intervals in semitones
CQ = {'':(0,4,7,12), 'm':(0,3,7,12), '7':(0,4,7,10), 'm7':(0,3,7,10), 'M7':(0,4,7,11), 'add':(0,2,4,7), 'sus':(0,5,7,10), 'm9':(0,3,10,14), 'm6':(0,3,7,9)}
SEM = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11,'Bb':10,'Ab':8,'Eb':3}  # root names used in the chord strings
def P(s, key=0):
    """Half bars to (root, quality, bass)"""
    o = []
    for w in s.replace('|',' ').split():
        m = re.fullmatch(r'([A-G]b?)([a-zM0-9]*)(?:/([A-G]b?))?', w); r = (SEM[m[1]]+key)%12
        o.append((r, m[2], (SEM[m[3]]+key)%12 if m[3] else r))
    return o
# chords, two per bar (half bars): plain, reharmonised, and the grand version
PLAIN = 'C C | C C | G7 G7 | C C | F F | C C | F F | C C | G7 G7 | C C | C/G G7 | C C'
RICH  = 'Cadd Cadd | Am7 Am7 | Em7 Em7 | Am7 C7 | FM7 FM7 | Em7 Am7 | Dm7 Dm7 | Em7 A7 | Dm7 G7 | Am7 CM7 | C/G Gsus | Fm6/C C'
GRAND = 'C C | C C7 | G7/B G7 | Am7 C7 | F F | C/E Am7 | F Fm6 | C/G Am7 | Dm7 G7 | Am7 C/E | Dm7 G7 | C C'
# the tune (T), a second voice below (T2) and a high descant (T3), bar by bar
T = 'G4:3 A4:1 G4:2 E4:6 | G4:3 A4:1 G4:2 E4:6 | D5:4 D5:2 B4:6 | C5:4 C5:2 G4:6 | A4:4 A4:2 C5:3 B4:1 A4:2 | G4:3 A4:1 G4:2 E4:6 | A4:4 A4:2 C5:3 B4:1 A4:2 | G4:3 A4:1 G4:2 E4:6 | D5:4 D5:2 F5:3 D5:1 B4:2 | C5:6 E5:6 | C5:3 G4:1 E4:2 G4:3 F4:1 D4:2 | C4:12'.split(' | ')
T2 = 'E4:3 F4:1 E4:2 C4:6 | E4:3 F4:1 E4:2 C4:6 | B4:4 B4:2 G4:6 | E4:4 E4:2 E4:6 | F4:4 F4:2 A4:3 G4:1 F4:2 | E4:3 F4:1 E4:2 C4:6 | F4:4 F4:2 A4:3 G4:1 F4:2 | E4:3 F4:1 E4:2 C4:6 | B4:4 B4:2 D5:3 B4:1 G4:2 | E4:6 G4:6 | E4:4 C4:2 D4:3 D4:1 B3:2 | C4:12'.split(' | ')
T3 = 'r:6 C5:6 | ~B4:6 ~A4:6 | r:6 E5:4 D5:2 | C5:6 Bb4:6 | A4:12 | r:6 E5:6 | F5:8 ~E5:4 | D5:6 C#5:6 | F5:6 ~E5:4 ~D5:2 | r:6 G5:6 | ~E5:6 ~D5:6 | ~Eb5:6 ~E5:6'.split(' | ')
V = 16; t = Tune(4+5*V); CHO = [None]*(2*t.n); TUNEROWS = []  # 4 bars night + 5 verses of 16; CHO = chord of every half bar
def put(ch, bar, src, ins, key=0, v=0):  # write one line of melody, bar by bar (each must be 12 sixteenths)
    for b,m in enumerate(src):
        e = mel(m, ins, key, v); assert rows(e) == 12, m; t.put(ch, bar+b, e)
# vo: n chord tones from note lo upwards; bas: the bass note
def vo(c, lo=48, n=4):
    """Close position from lo"""
    s = sorted({(c[0]+i)%12 for i in CQ[c[1]]}); o = []; k = lo
    while len(o) < n:
        if k%12 in s: o.append(k)
        k += 1
    return o
def bas(c, lo=24): k = lo+(c[2]-lo)%12; return k
def chords(bar, cs):
    for i,c in enumerate(cs): CHO[2*bar+i] = c
# pads: held chord over n tracks, re-struck only when the chord changes
def pads(bar, cs, ins, v, trk=9, lo=48, n=4):
    for i in range(0, len(cs), 2):
        a, b = cs[i], cs[i+1]
        for k in range(n):
            x, y = vo(a,lo,n)[k], vo(b,lo,n)[k]
            t.put(trk+k, bar+i//2, [(x,ins,12,False,v)] if a == b else [(x,ins,6,False,v),(y,ins,6,x == y,v)])
# choir: the same with three SID voices, legato
def choir(bar, cs, lo=43, trk=(4,5,8), ins=('c1','c2','c3')):
    for i in range(0, len(cs), 2):
        for k in range(3):
            x, y = vo(cs[i],lo,3)[k], vo(cs[i+1],lo,3)[k]
            t.put(trk[k], bar+i//2, [(x,ins[k],12,False,0)] if x == y else [(x,ins[k],6,False,0),(y,ins[k],6,True,0)])
# bass: a note per half bar (up = take the fifth for the second half)
def bass(bar, cs, ins, trk, v=0, lo=24, pat='x.....x.....', up=False):
    for i in range(0, len(cs), 2):
        ev = []
        for h in (0,1):
            c = cs[i+h]; n = bas(c,lo)
            if h and c == cs[i] and up: n = lo+(c[0]+7-lo)%12
            if h and c == cs[i] and not up: ev[-1] = ev[-1][:2]+(12,)+ev[-1][3:]; continue
            ev.append((n,ins,6,False,v))
        t.put(trk, bar+i//2, ev)
# guitar: arpeggio, "order" picks notes from [bass, five chord tones]
def guitar(bar, cs, ins, trk, order=(0,2,3,4,3,2), lo=36, step=2, v=0):
    for i in range(0, len(cs), 2):
        ev = []
        for h in (0,1):
            n = [bas(cs[i+h],lo)]+vo(cs[i+h],lo+8,5)
            k = 6//step; ev += [(n[order[(j+h*k)%len(order)]] if not (j == 0 and h == 0) else n[0],ins,step,False,v) for j in range(k)]
        t.put(trk, bar+i//2, ev)
def tail(bar, s, key=0):                # chords of the 4 tail bars of a verse
    c = P(s,key); chords(bar, c); return c
# --- the night, 4 bars
chords(0, P('C C C C G7 G7 C C'))
t.put(1, 0, [(74,'wind',48,False,0)]); t.put(8, 1, [(79,'wind',36,False,0)])
t.put(15, 0, mel('C4:12 | G3:12 | C4:12 | G3:12','tower',0,4)); t.put(3, 0, [(24,'low',48,False,0)])
t.put(14, 2, mel('r:6 G5:3 A5:1 G5:2 | E5:12','cel2',0,12))
# --- 1: a music box
b = 4; c = P(PLAIN); chords(b, c); put(0, b, T, 'box', 12); put(14, b, T, 'cel', 12, 0)
e = sum((mel(m,'boxR',12) for m in T),[]); t.put(6, b, delay(e, 6)); t.put(15, b, delay(sum((mel(m,'cel2',0) for m in T),[]), 3, None, 6))
bass(b+4, c[8:], 'low', 3, lo=24); guitar(b+2, c[4:], 'gutR', 7, (1,3,4,5,4,3), 36, 2)
pads(b+8, c[16:], 'soft', 10)
q = tail(b+12, 'C C Am7 Am7 Dm7 G7 C C'); pads(b+12, q, 'soft', 5); bass(b+12, q, 'low', 3)
# --- 2: two voices and a guitar, as in Oberndorf
b = 4+V; c = P(PLAIN); chords(b, c); put(0, b, T, 'sing', 0); put(6, b, T2, 'singR', 0); put(14, b, T, 'flug', 12, 10)
guitar(b, c, 'gut', 2, (0,2,3,4,3,2), 36); guitar(b, c, 'gutR', 7, (1,3,4,5,4,3), 48); bass(b, c, 'bass', 13, 6, 24)
pads(b+4, c[8:], 'soft', 10)
q = tail(b+12, 'C C FM7 FM7 Gsus G7 C C'); pads(b+12, q, 'soft', 5); bass(b+12, q, 'bass', 13, 6); bass(b+12, q, 'low', 3)
# --- 3: other harmonies under it, the tune far away
b = 4+2*V; c = P(RICH); chords(b, c); put(14, b, T, 'flug', 12, 4); choir(b, c); pads(b, c, 'str', 12, 9); bass(b, c, 'low', 3, up=True); bass(b, c, 'bass', 13, 5, up=True)
put(0, b, T3, 'far', 0); t.put(6, b, delay(sum((mel(m,'singR',0) for m in T3),[]), 6)); guitar(b+4, c[8:], 'gutR', 7, (1,3,5,4,5,3), 48)
q = tail(b+12, 'CM7 CM7 FM7 FM7 Em7 Em7 Asus A7'); pads(b+12, q, 'str', 8); bass(b+12, q, 'bass', 13, 5); bass(b+12, q, 'low', 3); choir(b+12, q)
# --- 4: all the bells, a tone higher
b = 4+3*V; k = 2; c = P(GRAND,k); chords(b, c); put(0, b, T, 'sing', k); put(1, b, T2, 'sing', k); put(6, b, T, 'boxR', 12+k); put(14, b, T, 'cel', 12+k, 0)
choir(b, c, 43, (4,5,8)); pads(b, c, 'str', 8); bass(b, c, 'low', 3, up=True); bass(b, c, 'bass', 13, 2, up=True); guitar(b, c, 'gut', 2, (0,2,3,4,3,2)); guitar(b, c, 'gutR', 7, (1,3,4,5,4,3,2,5,4,3,4,5), 48, 1)
for i in range(12): t.put(15, b+i, [(48+c[2*i][2]%12-(12 if c[2*i][2]%12 > 6 else 0),'tower',6,False,2),(55+(c[2*i+1][0]+7)%12-7,'tower',6,False,5)])
q = tail(b+12, 'C C F F Dm7 G7 C C', k); pads(b+12, q, 'str', 8); bass(b+12, q, 'bass', 13, 3); bass(b+12, q, 'low', 3); choir(b+12, q); t.put(15, b+12, [(50,'tower',12,False,3),(45,'tower',12,False,5),(50,'tower',24,False,7)])
# --- 5: one voice, one light
b = 4+4*V; c = P(PLAIN,k); chords(b, c); put(0, b, T, 'far', k); t.put(1, b, [(74,'wind',12*7,False,0)]); t.put(8, b+6, [(79,'wind',12*7,False,0)])
bass(b, c, 'low', 3); t.put(6, b, delay(sum((mel(m,'boxR',k) for m in T),[]), 6)); put(14, b+8, T[8:], 'glass', 12+k, 0)
for i in (0,3,5,7,8,9,11): t.put(7, b+i, [(n,'gutR',2,False,0) for n in vo(c[2*i],50,4)]+rest(4))
pads(b+4, c[8:], 'soft', 9)
q = tail(b+12, 'D D G G/B G7 G7 G7 G7'); pads(b+12, q, 'soft', 5); bass(b+12, q, 'low', 3); t.put(15, b+12, [(50,'tower',12,False,5),(55,'tower',36,False,6)])
SOFT = ((0x31,0x1f,0x20,30,200),(0x31,0x1f,0,-30,200),('jmp',0)); OPEN = ((0x01,0x1f,0x80,0,250),('jmp',0))
CHOIR = ((0x61,0x1f,0x18,40,240),(0x61,0x1f,0,-40,240),('jmp',0)); WIND = ((0x24,0x2f,0x20,90,200),(0x24,0x2f,0,-90,200),('jmp',0))
W2 = ((0x44,0x2f,0x28,80,220),(0x44,0x2f,0,-80,220),('jmp',0))
for s,bar,p in ((0,0,((0x22,0x2f,0x20,90,200),(0x22,0x2f,0,-90,200),('jmp',0))),(1,0,OPEN),(2,0,W2),(0,4,OPEN),(2,4,OPEN),(0,20,SOFT),(1,20,OPEN),(2,20,SOFT),(0,36,OPEN),(1,36,CHOIR),(2,36,((0x44,0x1f,0x18,40,240),(0x44,0x1f,0,-40,240),('jmp',0))),
    (0,52,OPEN),(1,52,CHOIR),(2,52,((0x44,0x1f,0x28,40,240),(0x44,0x1f,0,-40,240),('jmp',0))),(0,68,((0x22,0x2f,0x20,90,200),(0x22,0x2f,0,-90,200),('jmp',0))),(1,68,OPEN),(2,68,W2)): t.filt(s, bar, *p)
# live notes: the ice (SID 1 voice 3) and two bells on FM. A voice of the score that only rests brings the instruments along
t.put(2, t.n-1, [(N,None,12,False,0)])  # give track 2 a rest so it exists
LIVE_S, LIVE_F = 'ice', ('cel2', 'cel')  # instruments only the interrupt uses: SID 'ice', FM 'cel2', 'cel'
# live_tables: data for the interrupt.
#  choix  chord number of each half bar
#  chot   12 tones per chord (from note 60 up)
#  airrow per row of the tune: scale degree, bit 7 on the first row of a note
def live_tables():
    """Twelve tones per half bar: chord over three octaves"""
    kinds = {}; idx = []
    for c in CHO:
        s = tuple(vo((c[0],c[1],0), 60, 12)); idx.append(kinds.setdefault(s, len(kinds)))
    air = []; SC = {'C4':0,'D4':1,'E4':2,'F4':3,'G4':4,'A4':5,'B4':6,'C5':7,'D5':8,'E5':9,'F5':10}
    for m in T:
        for w in m.split(): n,d = w.split(':'); air += [SC[n]|(0x80 if j == 0 else 0) for j in range(int(d))] if 1 else 0  # the "if 1 else 0" has no effect
    f = lambda l,v: l+'\n'+''.join('        .byte '+','.join(map(str,v[i:i+16]))+'\n' for i in range(0,len(v),16))
    return f('choix', idx)+f('chot', [n for s in kinds for n in s])+f('airrow', air)
if __name__ == '__main__':
    import lib2
    # make sure that the live instruments are in the tables: one silent note each is not needed, emit() takes them from a list
    asm, np_, nbytes, act = emit(t, 4+V, ([LIVE_S], list(LIVE_F))); open('build/music.asm','w').write(asm+live_tables())  # 4+V = bar 20 = loop point
    s = t.n*12*11/50.1245; print('bars %d patterns %d bytes %d length %d:%05.2f'%(t.n,np_,nbytes,s//60,s%60))  # length: rows * 11 frames at 50.1245 Hz
