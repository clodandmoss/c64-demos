#!/usr/bin/env python3
"""Night Shift: a waltz from 23:00 to 08:00. One hour = 16 bars of 3/4, swing"""
from lib2 import *
# Chord types as semitones above the root (3rd, 5th, 7th, 9th in places 1..4).
CQ = {'M7':(0,4,7,11,14),'m7':(0,3,7,10,14),'7':(0,4,10,14,7),'h':(0,3,6,10,12),'m6':(0,3,7,9,14),'69':(0,4,7,9,14),'sus':(0,5,10,14,7),'dim':(0,3,6,9,12),'7b9':(0,4,10,13,7)}
# "Root:quality" text to (note number, quality) list.
def CH(s): return [(nn(a),q) for a,q in (c.split(':') for c in s.split())]
# C1 = the 16 bar progression in F major, C2 = the night section in D flat.
C1 = CH('F2:M7 E2:h A1:7b9 D2:m7 C2:m7 F2:7 Bb1:M7 Bb1:m6 A1:m7 D2:7b9 G1:m7 C2:7 F2:M7 D2:m7 G1:m7 C2:sus')
# T1 = main melody, one string per bar (18 rows per bar, 6 rows per beat).
T1 = 'C5:12 A4:6 | Bb4:12 G4:6 | E4:6 A4:6 C#5:6 | F5:12 ~E5:4 D5:2 | Eb5:12 C5:6 | A4:6 C5:6 Eb5:6 | D5:14 ~C5:4 | Db5:12 Bb4:6'.split(' | ')
T1 += 'C5:12 A4:6 | F#4:6 A4:6 C5:6 | Bb4:6 D5:6 F5:6 | E5:12 ~D5:6 | C5:12 A4:6 | F5:12 D5:6 | Bb4:6 A4:6 G4:6 | G4:12 Bb4:6'.split(' | ')
C2 = CH('Db2:M7 Db2:M7 Bb1:m7 Bb1:m7 Gb1:M7 Gb1:M7 Ab1:sus Ab1:7 Db2:M7 F1:m7 Gb1:M7 Gb1:m6 Db2:M7 Eb2:m7 C2:sus C2:7b9')
T2 = 'Ab5:36 | F5:36 | Db5:18 F5:18 | C6:36 | Bb5:27 ~Ab5:9 | Gb5:18 | Eb5:18 | Db5:36 | Ab5:18 | C6:18 | Bb5:18 | A5:18 | Ab5:18 | Gb5:18 ~F5:0'.split(' | ')  # overwritten by the next line, never used
T2 = 'Ab5:24 F5:12 | Db5:12 F5:12 C6:12 | Bb5:24 ~Ab5:12 | Gb5:12 Eb5:12 Db5:12 | Ab5:18 ~C6:18 | Db6:18 ~Eb6:18 | Db6:12 ~C6:6 ~Bb5:18 | G5:12 ~F5:6 E5:18'
# V remembers the last chord voicing so the next one moves as little as possible.
V = [None]
def voic(c, n=4, lo=48, hi=66, st=V):
    """Rootless voicing, nearest to the last one"""
    pcs = [(c[0]+i)%12 for i in (CQ[c[1]][1:5] if n==4 else CQ[c[1]][1:4])]
    best = None
    import itertools
    # Try every octave placement; keep the one with least movement and no half step clashes.
    for os in itertools.product(range(3,7), repeat=n):
        v = sorted(p+12*o for p,o in zip(pcs,os))
        if v[0] < lo or v[-1] > hi or v[-1]-v[0] > 14: continue
        cost = sum(abs(a-b) for a,b in zip(v,st[0])) if st[0] and len(st[0])==n else abs(sum(v)/n-(lo+hi)/2)
        cost += 6*sum(b-a<2 for a,b in zip(v,v[1:]))
        if best is None or cost < best[0]: best = (cost, v)
    st[0] = best[1]; return best[1]
# Length: 4 bars intro + 10 hours of 16 bars + 2 bars. H(h) = first bar of hour h,
# h = 0 is 23:00.
t = Tune(4+10*16+2); H = lambda h: 4+16*h      # hour index 0 = 23:00
# Piano chords: 4 FM voices (tracks 9..12), rhythm chosen from table P as (row, length).
# v = attenuation: higher is quieter.
def comp(bar, chords, ins='ep', v=3, pats=(0,1,2,1)):
    P = {0:[(6,4),(12,5)], 1:[(4,8),(12,6)], 2:[(6,10),(16,2)], 3:[(0,17)], 4:[(6,3),(10,2),(12,3)], 5:[(0,6),(6,5),(12,5)]}
    for b,c in enumerate(chords):
        vo = voic(c)
        for ch in range(4):
            ev = []; p = 0
            for k,(s,d) in enumerate(P[pats[b%len(pats)]]):
                ev += rest(s-p)+[(vo[ch],ins,d,False,min(15,v+(0 if ch==3 else 2)+(k%2)))]; p = s+d
            t.put(9+ch, bar+b, ev+rest(18-p))
# Bass (FM track 13 by default), three styles: two (root, fifth), one (whole bar), walk.
# sub=True doubles the root on SID track 2.
def bass(bar, chords, style='two', ch=13, ins='bass', v=2, sub=True):
    for b,c in enumerate(chords):
        r = c[0]; r = r+12 if r < 20 else r; nx = chords[(b+1)%len(chords)][0]; nx = nx+12 if nx < 20 else nx; f = r+CQ[c[1]][2] if c[1] not in ('7','sus','7b9') else r+7
        if style=='two': ev = [(r,ins,11,False,v),(N,0,1,False,0),(f,ins,5,False,v+2),(N,0,1,False,0)]
        elif style=='one': ev = [(r,ins,17,False,v),(N,0,1,False,0)]
        elif style=='walk':
            ap = nx+1 if (b%2 or nx > r) else nx-1
            ev = [(r,ins,6,False,v),(r+CQ[c[1]][1] if b%2 else f,ins,6,False,v+1),(ap,ins,4,False,v+1),(ap,ins,2,False,v+4)] if b%4==3 else [(r,ins,6,False,v),(r+CQ[c[1]][1] if b%2 else f,ins,6,False,v+1),(ap,ins,6,False,v+1)]
        t.put(ch, bar+b, ev)
        if sub: t.put(2, bar+b, [(r+12 if r < 24 else r,'sub2',11 if style!='one' else 16,False,0)])
# Brush pattern on SID track 3: noise 'brush' and 'ride', swung 4+2 rows per beat.
def brushes(bar, n, full=False, fill=False):
    for b in range(n):
        ev = [('b',6),('b',4),('t',2),('b',6)] if not full else [('b',4),('t',2),('b',4),('t',2),('b',4),('t',2)]
        if fill and b==n-1: ev = [('b',2),('b',2),('b',2)]*3
        t.put(3, bar+b, [((93,'brush',d,False,0) if k=='b' else (90,'ride',d,False,0)) for k,d in ev])
PV = [None]
# Sustained three note pads on SID voices; a common tone is tied by lengthening it.
def pads(bar, chords, trk=((4,'p1'),(5,'p2'),(7,'p3')), lo=48, hi=68, tie=True):
    last = {}
    for b,c in enumerate(chords):
        vo = voic(c, 3, lo, hi, PV)
        for (ch,i),n in zip(trk,vo):
            if tie and last.get(ch)==n and t.t[ch]: # hold common tones
                a = t.t[ch].pop(); t.t[ch].append((a[0],a[1],a[2]+18)+a[3:])
            else: t.put(ch, bar+b, [(n,i,18,False,0)])
            last[ch] = n
# Put a melody, bar by bar, from a list of bar strings.
def song(ch, bar, bars, ins, key=0, v=0, src=T1, first=0):
    for b in range(bars): t.put(ch, bar+b, mel(src[first+b], ins, key, v))
# Arpeggiated chords over the four FM keyboard voices.
def arp(bar, chords, ins='ep', v=4, up=0):
    """Rolling eighths over four voices, notes ring"""
    for b,c in enumerate(chords):
        vo = [x+up for x in voic(c)]; seq = [0,1,2,3,2,1] if b%2==0 else [0,2,1,3,2,1]
        for ch in range(4):
            ev = []; p = 0
            for k,s in enumerate((0,4,6,10,12,16)):
                if seq[k]==ch and (ch not in (1,2) or k<4 or 1):
                    if p > s: continue
                    d = 9 if ch in (0,3) else 5; d = min(d,18-s); ev += rest(s-p)+[(vo[ch],ins,d,False,v+(2 if k%2 else 0))]; p = s+d
            t.put(9+ch, bar+b, ev+rest(18-p))
# Tower clock: n strikes, one per 12 rows (two beats), on FM tracks 16 and 17.
# main.asm makes the tower and clock windows flash from these two tracks.
def strike(bar, n):
    """Tower bell, one strike every two beats"""
    for k in range(n):
        b, r = divmod(k*12, 18)
        for ch,ins,nt in ((16,'bell',24+0),(17,'hum',48)):
            cur = rows(t.t[ch]); at = (bar+b)*18+r
            t.t[ch] += rest(at-cur)+[(nt,ins,12 if k<n-1 else 60,False,0 if k in (0,n-1) else 1+k%2)]
# Filter sweep: lowpass, cutoff from a by s per frame (16 bit, 1/256 of the cutoff
# high byte) for n frames, back again, loop.
FLT = lambda r,v,a,s,n: ((r,0x10|v,a,s,n),(r,0x10|v,0,-s,n),('jmp',0))
# Arguments of filt(sid, bar, steps...): step = (res/routing, mode/volume, cutoff, step, frames).
# --- intro: the piano finds the first bars
for ch in range(3): t.filt(ch,0,*{0:FLT(0x33,13,0x48,14,250),1:FLT(0x36,10,0x28,16,250),2:FLT(0x36,14,0x2c,14,250)}[ch])
arp(0, C1[12:16], v=5)
t.put(15, 1, mel('r:12 C6:6 | A5:18 | r:6 G5:6 Bb5:6','cel',0,3))
bass(2, C1[14:16], 'one', v=4)
# Each hour below is one block of 16 bars.
# --- 23: everybody still up
h = H(0); strike(h, 11); comp(h, C1); bass(h, C1); brushes(h, 16); pads(h, C1)
song(0, h, 16, 'song'); song(6, h+8, 8, 'songR', 0, 0, T1, 8)
t.put(14, h+1, mel('r:6 D6:4 C6:2 Bb5:6 | r:18 | r:6 A5:4 C6:2 F5:6 | r:18 | r:6 G5:4 Eb5:2 C6:6 | r:18 | r:6 Bb5:4 Db6:2 G5:6','vibes',0,5))
t.put(14, h+8, mel('A5:18 | A5:12 F#5:6 | F5:18 | E5:12 Bb5:6 | A5:18 | A5:12 C6:6 | D6:18 | C6:12 r:6','vibes',0,6))
# --- 00: twelve, snow. The tune climbs up to the celesta
h = H(1); strike(h, 12); comp(h, C1[:12], v=4, pats=(1,0,2,0)); arp(h+12, C1[12:], v=5); bass(h, C1); brushes(h, 10); pads(h, C1[:14])
song(15, h, 16, 'cel', 12, 1); song(14, h, 16, 'vibes', 0, 5); t.put(6, h, delay(sum((mel(x,'mboxR',12) for x in T1),[]), 4))
t.put(1, h+4, mel('G4:18 | F4:18 | F4:18 | F4:18 | E4:18 | D4:18 | D4:18 | C4:18','hum'))
# --- 01: vibraphone alone over rolling piano, bass once a bar
h = H(2); strike(h, 1); arp(h, C1, v=5); bass(h, C1, 'one', v=4, sub=False); pads(h, C1[:8], ((4,'p1'),(7,'p3')), 50, 66)
song(14, h, 16, 'vibes', 0, 2); t.put(0, h+4, delay(sum((mel(x,'mbox',0) for x in T1[4:16]),[]), 8)); t.put(2, h+8, [(c[0]+12 if c[0]<24 else c[0],'sub2',17,False,0) if k==0 else (N,0,1,False,0) for c in C1[8:] for k in (0,1)]); t.put(6, h+8, delay(sum((mel(x,'mboxR',12) for x in T1[8:14]),[]), 6))
# --- 02: chords fall apart, someone hums
h = H(3); strike(h, 2)
for b in range(0,16,2):
    vo = voic(C1[b])
    for ch in range(4): t.put(9+ch, h+b, rest(ch*2)+[(vo[ch],'epb',34-ch*2,False,5+ch%2+(b>8)*2)])
    if b < 12: t.put(13, h+b, [(C1[b][0]+(12 if C1[b][0]<20 else 0),'bass',30,False,6)])
for b in (0,4,8): song(0, h+b, 2, 'hum', -12 if b==4 else 0, 0, T1, b)
# Low held chord under the humming.
t.put(7, h, [(53,'p3',18*4,False,0),(51,'p3',18*4,False,0),(48,'p3',18*4,False,0)])
# --- 03: one window. One voice does everything
h = H(4)
# One voice plays bass, chord tones and melody by switching pitch every row group.
for b,c in enumerate(C1):
    r = c[0]+12 if c[0] >= 20 else c[0]+24; q = CQ[c[1]]; m = [e for e in mel(T1[b],'one')]; top = m[0][0]; end = m[-1][0]
    r = r if r < 30 else r-12
    s = [r+0, r+12+q[2] if r+12+q[2]<56 else r+q[2], top, r+12+q[1], end, r+12+q[1]]
    if b==15: s = [r,r+12,r+17,r+22,r+26,r+29]
    t.put(0, h+b, [(x,'one',d,False,0) for x,d in zip(s,(4,2,4,2,4,2))])
strike(h, 3)
# the cat, on marimba
t.put(15, h+6, mel('r:12 F4:4 r:2 | F#4:4 r:2 G4:4 r:8 | r:6 A4:4 r:2 C5:2 r:4 | r:18 | r:6 G4:4 r:2 G#4:4 r:2 | A4:4 r:2 Bb4:4 r:2 D5:4 r:2 | F5:2 r:16 | r:18 | r:12 ','mar',0,2)[:-1])
# falling star
# Falling star: 18 one row notes going down, each a bit quieter.
t.put(15, h+15, [(x,'cel',1,False,1+i//3) for i,x in enumerate([96-1-j for j in (0,2,3,5,7,8,10,12,14,15,17,19,20,22,24,26,27,29)])])
# --- 04: nobody sees it: the sky dances
h = H(5); strike(h, 4)
# Six SID voices of pads. PV is reset so the voicing starts fresh.
PV[0] = None; pads(h, C2, ((4,'p1'),(5,'p2'),(1,'p3')), 49, 67); PV[0] = None; pads(h, C2, ((6,'p3'),(7,'p1'),(8,'p2')), 56, 75)
# Slow filter sweeps on all three SIDs; ('jmp',1) loops back to the second step.
for s in (0,1,2): t.filt(s, h, (0x57 if s else 0x56,0x1f,0x10+s*4,26,250),(0x57 if s else 0x56,0x1f,0,30,250),(0x57 if s else 0x56,0x1f,0,-34,250),(0x57 if s else 0x56,0x1f,0,40,250),(0x57 if s else 0x56,0x1f,0,-50,250),('jmp',1))
t.put(0, h, mel(T2,'song',0)); t.put(14, h, mel(T2,'glass',0,0))
t.put(13, h, sum(([(c[0]+(12 if c[0]<20 else 0),'bass',36,False,1)] for c in C2[0:8:2]),[])+[(x,'bass',18,False,1) for x in (25,29,30,30,25,27,24,24)])
t.put(2, h, sum(([(c[0]+12,'sub2',34,False,0),(N,0,2,False,0)] for c in C2[0:8:2]),[]))
for b,c in enumerate(C2):
    vo = [x+12 for x in voic(c,4,50,68)]
    for ch in range(4): t.put(9+ch, h+b, [(vo[ch],'glass',18,False,5)] if b<8 else (rest([0,4,6,10][ch])+[(vo[ch]+(12 if ch==0 else 0),'epb',18-[0,4,6,10][ch],False,4)]))
t.put(15, h+8, sum(([(voic(c,4,60,78)[k],'cel',d,False,4) for k,d in zip((3,2,1,3,2,0),(4,2,4,2,4,2))] for c in C2[8:16]),[]))
for s in (0,1,2): t.filt(s, H(6), *{0:FLT(0x33,13,0x48,14,250),1:FLT(0x36,10,0x28,16,250),2:FLT(0x36,15,0x2c,14,250)}[s])
# --- 05: the baker
h = H(6); strike(h, 5); C3 = CH('F2:69 D2:m7 G1:m7 C2:7')*4
m1 = 'C5:4 A4:2 F4:4 A4:2 C5:4 D5:2 | F5:4 D5:2 A4:4 F4:2 A4:6 | Bb4:4 G4:2 D4:4 G4:2 Bb4:4 D5:2 | C5:4 Bb4:2 G4:4 E4:2 G4:4 Bb4:2'
t.put(15, h, mel(m1,'mar',0,2)*4)
bass(h+2, C3[2:], 'two', ins='pizz', v=1); brushes(h+4, 12)
for b,ins,ch,k in ((4,'song',0,0),(8,'song',0,0),(12,'song',0,0)): t.put(ch, h+b, mel('C5:12 A4:6 | D5:14 r:4',ins,k))
for b in (6,10,14): t.put(14, h+b, mel('Bb5:12 G5:6 | E5:14 r:4' if b<14 else 'Bb5:12 G5:6 | C6:18','vibes',0,2))
comp(h+8, C3[8:], v=5, pats=(4,1))
# --- 06: windows wake up one after the other, two bars each
h = H(7); strike(h, 6); bass(h, C1, 'two'); comp(h+2, C1[2:], v=4, pats=(1,0,4,0)); brushes(h, 16, fill=True); pads(h+6, C1[6:])
# NOTE: T1[1].join('  ') joins the two space string with the bar text as
# separator. The result is ' ' + T1[1] + ' ', so this reads as bars 0 and 1.
t.put(15, h, mel(T1[0]+T1[1].join('  '),'cel',12,1)); song(14, h+2, 2, 'vibes', 0, 0, T1, 2); song(0, h+4, 2, 'song', 0, 0, T1, 4); song(14, h+6, 2, 'flug', 0, 1, T1, 6)
song(6, h+8, 2, 'songR', 0, 0, T1, 8); song(15, h+10, 2, 'mar', 12, 0, T1, 10); song(0, h+10, 6, 'song', 0, 0, T1, 10); song(14, h+12, 4, 'flug', 0, 1, T1, 12); song(6, h+12, 4, 'songR', 12, 0, T1, 12)
# --- 07: everybody
h = H(8); strike(h, 7); comp(h, C1, v=3, pats=(0,4,1,4)); bass(h, C1, 'walk', v=0); brushes(h, 16, True, True); pads(h, C1, ((4,'p1'),(5,'p2'),(7,'p3')), 52, 70)
song(0, h, 16, 'song', 0); song(14, h, 16, 'flug', 0, 0); song(6, h, 16, 'songR', 12)
t.put(1, h, mel('E4:18 | D4:18 | C#4:18 | C4:18 | G4:18 | F4:18 | F4:18 | F4:18 | E4:18 | Eb4:18 | D4:18 | G4:18 | E4:18 | F4:18 | D4:18 | F4:18','song'))
t.put(8, h, delay(sum((mel(x,'mboxR',12) for x in T1),[]), 4))
fills = ['r:6 G5:2 A5:2 C6:2 E6:6','r:18','r:6 A5:2 C#6:2 E6:2 G6:6','r:18']  # not used
t.put(15, h, sum((mel(x,'cel',0,2) for x in ['r:6 G5:4 A5:2 C6:4 E6:2','r:18','r:6 G5:4 Bb5:2 C#6:4 E6:2','r:18','r:6 G5:4 Bb5:2 D6:4 Eb6:2','r:18','r:6 F5:4 A5:2 D6:4 F6:2','G6:18','r:6 E5:4 G5:2 C6:4 E6:2','r:18','r:6 F5:4 A5:2 D6:4 F6:2','r:18','r:6 A5:4 C6:2 E6:4 G6:2','r:18','r:6 D6:4 Bb5:2 A5:4 G5:2','F5:4 G5:2 Bb5:4 C6:2 D6:4 E6:2']),[]))
# --- 08: day
h = H(9); strike(h, 8); C4 = CH('F2:M7 D2:m7 G1:m7 C2:7 Bb1:M7 Bb1:m6 A1:m7 Ab1:dim G1:m7 C2:sus F2:69 F2:69')
arp(h, C4[:10], v=3); bass(h, C4[:10], 'one', v=1); pads(h, C4[:11], ((4,'p1'),(5,'p2'),(7,'p3')), 50, 68)
T4 = 'C5:12 A4:6 | F5:12 D5:6 | Bb4:6 A4:6 G4:6 | E5:12 ~D5:6 | D5:12 C5:6 | Db5:12 Bb4:6 | C5:12 A4:6 | B4:12 G#4:6 | Bb4:6 D5:6 F5:6 | G5:18'.split(' | ')
song(14, h, 10, 'vibes', 0, 0, T4); song(0, h, 10, 'hum', 0, 0, T4); song(6, h+4, 6, 'mboxR', 12, 0, T4, 4)
vo = [53,57,62,67]
for ch in range(4): t.put(9+ch, h+10, rest(ch*2)+[(vo[ch],'ep',90,False,3)])
t.put(13, h+10, [(29,'bass',18*5,False,2)]); t.put(14, h+10, mel('A5:36 | r:12 C6:6 | A5:36','vibes',0,1)); t.put(15, h+13, mel('r:12 C6:6 | A5:36','cel',0,4))
# Bird call shorthand "note:rows", long ones use the 'chirp' instrument.
B = lambda s: [(int(x),'chirp' if int(d)>2 else 'bird',int(d),False,0) if x!='r' else (N,0,int(d),False,0) for x,d in (y.split(':') for y in s.split())]
t.put(8, h+9, B('r:9 88:3 90:3 r:3 | r:4 86:1 86:1 86:1 91:3 r:8 | r:12 88:3 r:3 | 90:3 88:3 r:12 | r:5 86:1 86:1 86:1 86:1 91:3 r:6 | r:18 | r:8 88:3 90:3 r:4'.replace('|','')))
t.put(3, h+10, B('r:14 84:1 84:1 r:2 | r:3 89:3 87:3 r:9 | r:18 | r:10 84:1 84:1 84:1 89:3 r:2 | r:6 87:3 r:9 | r:3 89:3 r:12'.replace('|','')))
if __name__ == '__main__':
    # Compile the score. act[track][bar] = 1 if the track plays in that bar.
    asm, np_, nbytes, act = emit(t)
    open('build/music.asm','w').write(asm)
    # lights.asm drives the windows of main.asm: a lit window = its voice has notes in
    # that bar. A single silent bar between two active ones keeps the light on.
    # lights: bit per track and bar, 1 bar gaps closed
    with open('build/lights.asm','w') as f:
        for c in range(NCH):
            a = act[c]; a = [1 if a[b] or (0<b<len(a)-1 and a[b-1] and any(a[b+1:b+2])) else 0 for b in range(len(a))]
            f.write('lit%-5d.byte %s\n'%(c, ','.join(map(str,a))))
    # 90 frames per bar at 50.1245 Hz.
    s = t.n*90/50.1245; print('bars %d patterns %d bytes %d length %d:%05.2f'%(t.n,np_,nbytes,s//60,s%60))
