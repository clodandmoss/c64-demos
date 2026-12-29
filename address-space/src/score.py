#!/usr/bin/env python3
"""Address Space: dark synth, 107 bpm, 16 steps, 128 bars. One flight from $0000 to $ffff, then the program deletes itself"""
from lib2 import *
# SID instruments of this piece (see lib.py for the tuple fields).
INS.update({
 'drive':(0x05,0x87,'bass',4,0x18,99,0,0,0x100,0,0), 'driveR':(0x05,0x77,'bass',7,0x20,99,0,6,0x100,0,0),
 'neon': (0x07,0xc9,'sync',5,0x18,16,2,0,0x180,0,0), 'neonR':(0x07,0xa9,'lead',9,0x14,18,2,12,0x180,0,0),
 'blade':(0x5a,0xcb,'saw',8,0,22,2,0,0x0a0,0,0),     'bladeR':(0x5a,0xab,'pad',7,0x0b,26,2,11,0x0a0,0,0),
 'kick': (0x07,0x06,'skick',8,0,99,0,0,0x80,0,0),    'clap':(0x06,0x06,'snare',8,0,99,0,0,0x80,0,0), 'tss':(0x03,0x00,'hat',8,0,99,0,0,0x80,0,0),
 'wind': (0xcd,0x3c,'breath',8,0,99,0,0,0x18,0,0),   'dot':(0x05,0x47,'plk',3,0x20,99,0,0,0x80,0,0), 'dotR':(0x05,0x36,'plk',6,0x20,99,0,7,0x80,0,0),
 'low':  (0x3a,0xaa,'pad',6,0x06,99,0,0,0x40,0,0)})
# FM patches of this piece.
FM.update({
 'growl':(op(1,14,15,1,1,6), op(1,3,15,2,2,7), 6),
 'stab': (op(1,20,12,4,4,6), op(1,8,13,4,4,6), 5),
 'brass':(op(1,24,5,2,2,5,vib=1), op(1,8,6,2,1,5,vib=1), 5),
 'wire': (op(3,26,15,3,3,6,wave=1), op(1,9,15,3,3,6,vib=1), 4),
 'thump':(op(0,4,15,9,15,9,sus=0), op(0,1,15,7,15,8,sus=0), 3),
 'void': (op(2,36,2,1,1,3,vib=1), op(1,16,2,1,1,3,am=1), 0)})
# 128 bars, 16 rows per bar (1/16 notes), 7 frames per row.
t = Tune(128); R = ROWS
# Chord types and four chord progressions (8 bars each).
CQ = {'m':(0,3,7,12),'M':(0,4,7,12),'m9':(0,3,10,14),'M7':(0,4,7,11),'m7':(0,3,7,10),'sus':(0,5,7,12),'add':(0,4,7,14)}
def CH(s): return [(nn(a),q) for a,q in (c.split(':') for c in s.split())]
DARK = CH('D2:m D2:m Bb1:M C2:M D2:m F2:M G1:m A1:M'); CODE = CH('D2:m D2:m Eb2:M Eb2:M D2:m D2:m G1:m A1:M')
CALM = CH('Bb1:M7 C2:add D2:m9 D2:m7 G1:m9 F2:add Bb1:M7 A1:sus'); HOPE = CH('F2:add C2:add D2:m9 Bb1:M7 F2:add C2:add G1:m9 Bb1:M7')
# T_A..T_D = melodies, one string per bar.
T_A = 'A4:6 D5:6 F5:4 | E5:12 D5:2 C5:2 | D5:8 Bb4:8 | C5:6 D5:6 E5:4 | F5:6 E5:6 D5:4 | C5:8 A4:8 | Bb4:6 D5:6 G5:4 | E5:8 C#5:4 A4:4'.split(' | ')
T_B = 'D5:3 D5:3 F5:2 E5:3 D5:3 C5:2 | D5:6 A4:10 | Eb5:3 Eb5:3 G5:2 F5:3 Eb5:3 D5:2 | Eb5:6 Bb4:10 | D5:3 F5:3 A5:2 G5:3 F5:3 E5:2 | F5:6 D5:10 | G5:3 F5:3 D5:2 Bb4:3 D5:3 G5:2 | A5:6 E5:4 C#5:6'.split(' | ')
T_C = 'F5:12 ~E5:4 | G5:16 | ~F5:6 ~E5:6 ~A4:4 | D5:16 | D5:6 F5:6 A5:4 | G5:12 ~F5:4 | F5:6 ~E5:6 ~D5:4 | E5:16'.split(' | ')
T_D = 'C5:4 F5:4 A5:8 | G5:12 E5:4 | F5:4 A5:4 C6:8 | Bb5:8 A5:4 G5:4 | A5:12 F5:4 | G5:6 E5:6 C5:4 | D5:6 F5:6 A5:4 | F5:16'.split(' | ')
# x(track, bar, pattern, note, instrument, v, bars): x = hit, . = rest or ring.
def x(ch, bar, pat, n, ins, v=0, bars=1):
    """Step pattern: x = hit"""
    for b in range(bars):
        s = pat[(b*16)%len(pat):(b*16)%len(pat)+16]; ev = []; i = 0
        while i < 16:
            if s[i] == '.': ev += rest(1); i += 1; continue
            d = 1
            while i+d < 16 and s[i+d] == '.' and d < 3: d += 1
            ev.append((n,ins,d,False,v)); i += d
        t.put(ch, bar+b, ev)
# Kick on SID track 2 doubled by an FM thump (17), clap on 5, hat on 8. A fill
# every 8th bar.
def drums(bar, n, k='x...x...x...x...', s='....x.......x...', h='..x...x...x...x.', fill=True):
    for b in range(n):
        last = fill and b%8 == 7
        if k: x(2,bar+b,k if not last else 'x...x...x..x..x.',30,'kick'); x(17,bar+b,k if not last else 'x...x...x..x..x.',26,'thump',2)
        if s: x(5,bar+b,s if not last else '....x..x..x.xxxx',60,'clap')
        if h: x(8,bar+b,h if not last else '..x...x.x.x.x.x.',90,'tss')
# Bass on SID track 3 and FM track 13 from a step string.
def bass(bar, ch, pat='0.0+0.0+0.0+0.0+', sid=True, fm=True, v=2):
    """0 root, + octave, 5 fifth, 7 seventh, . hold, - silence"""
    for b,(r,q) in enumerate(ch):
        r = r if r >= 24 else r+12; ev = []; f = []
        for i,c in enumerate(pat):
            if c == '.': ev[-1][2] += 1; continue
            ev.append([None if c == '-' else r+{'0':0,'+':12,'5':7,'7':10}[c],'',1])
        if sid: t.put(3, bar+b, [(N,None,d,False,0) if n is None else (n,'drive',d,False,0) for n,_,d in ev])
        if fm: t.put(13, bar+b, [(N,None,d,False,0) if n is None else (n,'growl',d,False,v) for n,_,d in ev])
# Four note voicing of a chord, lowest note at or above lo.
def chord4(c, lo=50):
    r = c[0]%12; vo = sorted(((r+i)%12) for i in CQ[c[1]]); o = []
    for p in dict.fromkeys(vo):
        n = p+48
        while n < lo: n += 12
        o.append(n)
    o = sorted(o)
    while len(o) < 4: o.append(o[len(o)-3]+12)
    return sorted(o[:4])
# Chords on the FM voices 9..12, sustained or as stabs (start, length).
def pads(bar, ch, ins='brass', v=5, steps=None):
    for b,c in enumerate(ch):
        for k,n in enumerate(chord4(c)):
            if steps:
                ev = []; p = 0
                for s,d in steps: ev += rest(s-p)+[(n,ins,d,False,v)]; p = s+d
                t.put(9+k, bar+b, ev+rest(16-p))
            else: t.put(9+k, bar+b, [(n,ins,16,False,v+(k==3))])
# Arpeggio on one track.
def arp(bar, ch, ins='dot', trk=6, order=(0,1,2,3,2,1,3,1), up=12, step=2, echo=4, v=0):
    for b,c in enumerate(ch):
        vo = chord4(c); ev = [(vo[order[i%len(order)]]+up+(12 if i%8 == 6 else 0),ins,step,False,v) for i in range(16//step)]; t.put(trk, bar+b, ev)
# Put melody bars on a track.
def tune(ch, bar, src, ins, key=0, v=0, first=0, n=None):
    for b,m in enumerate(src[first:first+(n or len(src))]): t.put(ch, bar+b, mel(m, ins, key, v))
# Filter sweep program: forward, back, loop. Arguments: res/routing, mode/volume,
# cutoff, step per frame, frames.
FL = lambda r,v,a,s,n: ((r,v,a,s,n),(r,v,0,-s,n),('jmp',0))
def filt(bar, *kind):
    for s,k in enumerate(kind): t.filt(s, bar, *k)
OPEN = FL(0x01,0x1f,0x90,60,250); MID = FL(0x71,0x1f,0x3c,90,224); DARKF = FL(0x91,0x1f,0x14,16,250); BP = FL(0x81,0x2f,0x30,40,250)
SWEEP = ((0xa1,0x1f,0x08,44,250),(0xa1,0x1f,0,44,250),(0xa1,0x1f,0,44,250),(0xa1,0x1f,0,20,250),('jmp',3))
# The sections follow the flight: each comment names the bars and the picture.
# 0-8 power on
filt(0, DARKF, SWEEP, DARKF)
t.put(4, 0, [(26,'low',16*8,False,0)]); t.put(13, 0, [(26,'void',16*8,False,0)])
pads(2, CALM[2:4]+CALM[4:8], 'void', 0)
t.put(0, 4, mel('A4:16 | D5:24 ~E5:8 | ~C#5:16','blade')); t.put(7, 4, mel('A4:16 | D5:24 ~E5:8 | ~C#5:16','bladeR',-12))
t.put(16, 0, mel('D6:4 r:28 | A5:4 r:28 | D6:4 r:12 | E6:4 r:12 | A5:4 r:12 | C#6:4 r:12','glass',0,3))  # FM channel "glass"
x(8, 6, 'x.......x...x...x.x.x.x.xxxxxxxx', 90, 'tss', 0, 2)
# 8-24 zero page and stack
filt(8, OPEN, MID, MID)
bass(8, DARK, '0-0-0-0-0-0-0-0+', v=4); bass(16, DARK)
arp(12, DARK[4:]+DARK); t.put(1, 16, [(a,'dot',d,l,w) if a is not N else (a,i,d,l,w) for a,i,d,l,w in delay(sum(([ (chord4(c)[o]+12,'dot',2,False,0) for o in (0,1,2,3,2,1,3,1)] for c in DARK),[]), 3)])
drums(8, 8, k='', s='', h='..x...x...x...x.', fill=False); drums(16, 8)
pads(16, DARK, 'stab', 6, ((0,3),(6,3),(12,3))); tune(16, 20, ['A5:4 r:12','r:16','D6:4 r:4 C#6:4 r:4','E6:8 r:8'], 'bell', 0, 5)
# 24-40 the screen: theme
bass(24, DARK*2); drums(24, 16); arp(24, DARK*2); pads(24, DARK*2, 'stab', 7, ((0,3),(6,3),(12,3)))
# The last tune() call places a part that is removed again at once by the slice
# (dead work); line 96 then writes H_A there.
tune(0, 24, T_A*2, 'neon'); tune(14, 24, T_A*2, 'wire', 0, 3); tune(1, 32, T_A, 'neonR', -5+0); t.t[1] = t.t[1][:-len(sum((mel(m,'neonR',-5) for m in T_A),[]))]
H_A = 'F4:6 A4:6 D5:4 | C5:12 A4:4 | F4:8 F4:8 | G4:6 G4:6 C5:4 | A4:6 A4:6 A4:4 | A4:8 F4:8 | G4:6 G4:6 Bb4:4 | A4:8 A4:4 E4:4'.split(' | ')
tune(1, 32, H_A, 'neonR'); tune(15, 32, H_A, 'wire', 12, 6)
# 40-56 the code: machine
filt(40, OPEN, FL(0xb1,0x1f,0x30,120,200), BP)
bass(40, CODE*2, '00+00+0000+00+07', v=1); drums(40, 16, s='....x.......x..x', h='x.xxx.xxx.xxx.xx')
arp(40, CODE*2, 'dotR', step=1, order=(0,2,1,3,0,1,2,3), up=12)
tune(14, 40, T_B, 'wire', 0, 2); tune(0, 48, T_B, 'neon'); tune(14, 48, T_B, 'wire', 12, 5); tune(1, 48, T_B, 'neonR', -12)
pads(40, CODE*2, 'stab', 7, ((0,2),(3,2),(6,2),(11,2)))
# 56-72 tables: he looks at the sine
filt(56, DARKF, DARKF, FL(0x51,0x1f,0x22,20,250))
pads(56, CALM*2, 'brass', 7); tune(0, 56, T_C*2, 'blade'); tune(7, 58, ['r:4 F5:12','G5:16','r:4 F5:8 E5:4','C5:16','r:4 D5:12','F5:16','r:4 G5:8 E5:4']+T_C, 'bladeR', 0)
t.put(13, 56, [((c[0] if c[0] >= 24 else c[0]+12),'bass',16,False,3) for c in CALM*2]); t.put(4, 56, [((c[0]+12 if c[0] >= 24 else c[0]+24),'low',16,False,0) for c in CALM*2])
arp(64, CALM, 'vibes', trk=16, step=2, up=12, v=4); arp(64, CALM, 'dotR', trk=6, step=4, up=24)
x(2, 64, 'x.......x.......', 30, 'kick', 0, 8); x(17, 64, 'x.......x.......', 26, 'thump', 5, 8); x(8, 68, '....x.......x...', 90, 'tss', 0, 4)
# 72-88 the song looks at itself: kick, bass, arp, chords, then all
# bars 72-88
filt(72, OPEN, MID, MID)
drums(72, 2, s='', h='', fill=False); drums(74, 6, s='', fill=False); bass(74, DARK[2:]); arp(76, DARK[4:]); pads(78, DARK[6:], 'stab', 6, ((0,3),(6,3),(12,3)))
x(5, 78, '....x.......x...x...x...x.x.xxxx', 60, 'clap', 0, 2)
bass(80, DARK, '0.0+0.0+0.5+0.7+', v=0); drums(80, 8, h='x.xxx.xxx.xxx.xx'); arp(80, DARK, step=1); pads(80, DARK, 'stab', 5, ((0,3),(3,3),(6,3),(12,3)))
tune(0, 80, T_A, 'neon', 12); tune(1, 80, T_A, 'neonR'); tune(14, 80, T_A, 'wire', 12, 1); tune(15, 80, H_A, 'wire', 12, 3); arp(80, DARK, 'cel', trk=16, step=2, up=24, order=(3,1,2,0,3,2,1,0), v=5)
t.put(4, 80, delay(sum((mel(m,'neonR',0) for m in T_A),[]), 3))
# 88-104 nothing. then something
filt(88, DARKF, FL(0x44,0x2f,0x20,50,240), DARKF)
t.put(4, 88, [(80,'wind',16*8,False,0)]); t.put(16, 89, mel('F5:8 r:24 | C6:8 r:24','glass',0,2))
t.put(0, 92, mel('C5:8 F5:24 | r:16','hum')); pads(94, HOPE[6:]+HOPE, 'void', 0)
arp(96, HOPE, 'vibes', trk=16, step=2, up=12, v=5); arp(96, HOPE, 'dot', trk=6, step=2, up=12, order=(0,2,1,3,2,3,1,2)); tune(0, 96, T_D, 'blade'); tune(14, 96, T_D, 'brass', 0, 4); tune(7, 100, T_D[4:], 'bladeR', -12)
t.put(13, 96, [((c[0] if c[0] >= 24 else c[0]+12),'bass',16,False,2) for c in HOPE]); x(2, 96, 'x.......x.......', 30, 'kick', 0, 8); x(17, 96, 'x.......x.......', 26, 'thump', 4, 8); x(8, 98, '..x...x...x...x.', 90, 'tss', 0, 6)
# bars 104-112: the same motif on six voices, shifted 2 rows each (echoes)
# 104-112 the mirrors: one motif sixteen times
filt(104, OPEN, MID, BP)
M = 'D5:2 F5:2 A5:2 E5:2'
bass(104, CH('D2:m')*4+CH('Eb2:M')*2+CH('A1:M')*2, '0-------0-----0-', v=0); drums(104, 8, k='x.........x.....', s='', h='x.x.x.x.x.x.x.x.', fill=False)
for i,(ch,ins,v) in enumerate(((0,'dot',0),(6,'dotR',0),(4,'dot',0),(7,'dotR',0),(14,'cel',2),(15,'cel',6))): t.put(ch, 104, delay(sum((mel(M,ins,k)*2 for k in (0,0,0,0,1,1,-5,-1)),[]), i*2, None, 0, 12 if i%2 else 0))
pads(104, CH('D2:m')*4+CH('Eb2:M')*2+CH('A1:M')*2, 'void', 1)
# 112-128 giving it back: voices leave one by one, then the void keeps one bell
filt(112, DARKF, DARKF, DARKF)
bass(112, DARK[:4], '0-------0-------', v=3); drums(112, 4, k='x.......x.......', s='', h='', fill=False)
tune(0, 112, T_A[:7]+['E5:16'], 'blade'); tune(14, 112, T_A[:4], 'brass', 0, 4); pads(112, DARK, 'brass', 8)
t.put(16, 120, mel('A5:16 | D6:16 | r:16 | A5:16 | r:16 | D5:32','glass',0,3)); t.put(13, 120, [(26,'void',16*6,False,3)]); t.put(4, 116, [(26,'low',16*6,False,0)])
if __name__ == '__main__':
    # Compile to build/music.asm.
    asm, np_, nbytes, act = emit(t); open('build/music.asm','w').write(asm)
    s = t.n*16*7/50.1245; print('bars %d patterns %d bytes %d length %d:%05.2f'%(t.n,np_,nbytes,s//60,s%60))
