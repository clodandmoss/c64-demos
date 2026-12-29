# ============================================================================
# score.py : the song of the choir. Words as phonemes, four voice harmony,
# formant data per sound. Writes build/score.inc (read by sing.asm, stage.asm)
# and prints the text. vowels.py and t_show.py import compile_() and PH.
# Times are in PAL frames (1/50 s).
# ============================================================================
"""Words, notes, sounds of the choir. build/score.inc"""
import numpy as np
N = 'C C# D D# E F F# G G# A A# B'.split(); midi = lambda s: 12*(int(s[-1])+1)+N.index(s[:-1]); hz = lambda n: 440*2**((n-69)/12)  # note names, "C4" -> MIDI number, MIDI number -> Hz
Q = 29                                                                       # frames in a quarter  # quarter note = 29 frames
# sound: formants, their strength, noise and its colour, mouth (0 shut, 1 narrow, 2 half, 3 open, 4 round), frames
# per sound: formant 1, 2, 3 (Hz), their volumes 0..15, hiss volume, hiss
# frequency byte, mouth shape, default length in frames (consonants)
PH = {'_': (400, 1300, 2500, 0, 0, 0, 0, 0, 0, 8),
 'AA': (740, 1100, 2450, 14, 14, 8, 0, 0, 3, 0), 'AH': (620, 1200, 2450, 13, 14, 7, 0, 0, 2, 0), 'AE': (670, 1700, 2500, 12, 15, 9, 0, 0, 3, 0), 'EH': (540, 1840, 2550, 11, 15, 10, 0, 0, 2, 0),
 'ER': (480, 1350, 1700, 12, 15, 9, 0, 0, 1, 0), 'IH': (400, 1990, 2600, 9, 15, 11, 0, 0, 1, 0), 'IY': (280, 2280, 3000, 8, 15, 12, 0, 0, 1, 0), 'AO': (560, 850, 2450, 15, 13, 5, 0, 0, 4, 0),
 'UW': (310, 870, 2250, 15, 11, 4, 0, 0, 4, 0), 'OH': (470, 900, 2400, 15, 13, 5, 0, 0, 4, 0), 'EE': (450, 2050, 2650, 9, 15, 11, 0, 0, 2, 0),
 'L': (350, 1050, 2700, 11, 7, 4, 0, 0, 2, 5), 'R': (330, 1100, 1600, 11, 9, 5, 0, 0, 1, 5), 'W': (290, 680, 2200, 11, 7, 2, 0, 0, 4, 5), 'Y': (270, 2250, 3000, 7, 11, 8, 0, 0, 1, 4),
 'M': (250, 1100, 2200, 9, 4, 2, 0, 0, 0, 6), 'N': (250, 1500, 2500, 9, 5, 3, 0, 0, 1, 5), 'NG': (250, 2000, 2600, 9, 5, 3, 0, 0, 1, 7),
 'S': (300, 1500, 2600, 0, 0, 0, 10, 255, 1, 6), 'Z': (260, 1500, 2600, 8, 3, 2, 7, 255, 1, 5), 'SH': (300, 1800, 2500, 0, 0, 0, 10, 96, 4, 6), 'F': (300, 1100, 2400, 0, 0, 0, 5, 200, 0, 5), 'V': (260, 1100, 2400, 8, 3, 2, 3, 200, 0, 4), 'TH': (300, 1400, 2500, 0, 0, 0, 4, 220, 1, 5), 'DH': (270, 1400, 2500, 8, 4, 2, 2, 220, 1, 3),
 'H': (500, 1500, 2500, 0, 3, 2, 5, 80, 2, 4), 't': (300, 1700, 2600, 0, 0, 0, 0, 0, 1, 3), 'T': (350, 1700, 2600, 0, 0, 0, 12, 230, 1, 2), 'k': (300, 1800, 2400, 0, 0, 0, 0, 0, 1, 3), 'K': (400, 1700, 2400, 0, 2, 2, 11, 70, 2, 2), 'p': (300, 900, 2300, 0, 0, 0, 0, 0, 0, 3), 'P': (400, 900, 2300, 0, 0, 0, 9, 36, 1, 2),
 'D': (260, 1700, 2600, 6, 1, 0, 0, 0, 1, 3), 'B': (250, 850, 2200, 6, 0, 0, 0, 0, 0, 3)}
IX = {k: i for i, k in enumerate(PH)}
# diphthongs = two vowels; stops = silent closure (lower case) then burst
DI = {'AY': ('AA', 'IH'), 'AW': ('AA', 'UW'), 'EY': ('EH', 'IY'), 'OW': ('OH', 'UW')}; STOP = {'T': 't', 'K': 'k', 'P': 'p'}
# syllables: text | sounds
# syllables "text|sounds"; a leading "-" glues to the previous syllable
A1 = "Night|N AY T, walks|W AO K S, a|AH, -long|L AO NG, on|AA N, tip|T IH P, -toe|T OW"
V1 = [A1, "past|P AE S T, ev|EH V, -'ry|R IY, si|S AY, -lent|L AH N T, door|D AO R", "Lamps|L AE M P S, are|AA R, a|AH, -wake|W EY K, and|AE N D, sing|S IH NG, -ing|IH NG", "as|AE Z, no|N OW, one|W AH N, heard|H ER D, be|B IY, -fore|F AO R",
 "One|W AH N, small|S M AO L, ma|M AH, -chine|SH IY N, a|AH, -wake|W EY K", "count|K AW N T, -ed|IH D, up|AH P, ev|EH V, -'ry|R IY, win|W IH N, -dow|D OW", "and|AE N D, lit|L IH T, one|W AH N, for|F AO R, your|Y AO R, sake|S EY K"]
V2 = ["Morn|M AO R N, -ing|IH NG, comes|K AH M Z, in|IH N, on|AA N, snow|S N OW, -shoes|SH UW Z", "and|AE N D, no|N OW, -bo|B AA, -dy|D IY, was|W AA Z, cold|K OW L D", "Bread|B R EH D, is|IH Z, in|IH N, ev|EH V, -'ry|R IY, win|W IH N, -dow|D OW", "the|DH AH, sto|S T AO, -ry|R IY, has|H AE Z, been|B IH N, told|T OW L D",
 "Sleep|S L IY P, for|F AO R, a|AH, lit|L IH, -tle|T AH L, more|M AO R", "Day|D EY, will|W IH L, not|N AA T, start|S T AA R T, with|W IH TH, -out|AW T, you|Y UW", "it|IH T, waits|W EY T S, out|AW T, -side|S AY D, your|Y AO R, door|D AO R"]
# phrases: (lengths in quarters, soprano, alto, tenor, bass)
P1 = ((2, 1, 1, 1, 1, 2, 2), 'G4 G4 G4 A4 G4 G4 E4', 'E4 E4 D4 F4 E4 D4 C4', 'C4 C4 B3 C4 C4 B3 A3', 'C3 C3 G2 F2 C3 G2 A2')
P2 = ((2, 1, 2, 2, 1, 3), 'F4 E4 D4 C4 B3 C4', 'C4 C4 B3 A3 G3 G3', 'A3 G3 G3 E3 F3 E3', 'F2 C3 G2 A2 G2 C3')
P3 = ((1, 1, 1, 1, 1, 3), 'E4 D4 B3 C4 A3 G3', 'C4 B3 G3 A3 F#3 D3', 'E3 D3 E3 E3 D3 B2', 'A2 G2 E2 A2 D3 G2')
P4 = ((2, 1, 2, 2, 1, 4), 'F4 E4 D4 C4 B3 C4', 'C4 C4 A3 A3 G3 G3', 'A3 G3 F3 E3 F3 E3', 'F2 C3 D3 A2 G2 C2')
TUNE = [P1, P2, P1, P2, P3, P1, P4]     # the seven lines of a verse
def compile_():
    """Consonants in front of a vowel come before the beat, the pitch changes with them"""
    syl = []; t = 40                    # start frame of the first syllable
    for v in (V1, V2):
        for text, (dur, *voices) in zip(v, TUNE):
            S = [x.strip().split('|') for x in text.split(',')]; assert len(S) == len(dur), text; ch = list(zip(*[[midi(n) for n in p.split()] for p in voices])); assert len(ch) == len(dur)
            for k, ((w, p), d) in enumerate(zip(S, dur)): syl.append(dict(w=w, p=p.split(), t=t, d=d*Q, ch=ch[k], first=k == 0, last=k == len(S)-1)); t += d*Q  # one dict per syllable: word, sounds, start, length, its 4 notes
            t += 6                      # breath after each line
        t += 3*Q                        # pause between the verses
    ev = []; vow = lambda s: next(i for i, x in enumerate(s['p']) if x in DI or (len(x) == 2 and x[0] in 'AEIOU'))  # vow: index of the vowel of a syllable
    ex = lambda c: sum(([(STOP[x], PH[STOP[x]][9]), (x, PH[x][9])] if x in STOP else [(x, PH[x][9])] for x in c), [])  # ex: (sound, length) list of consonants, stops get their closure
    now = 0
# lay out events: consonants before the vowel start early so the vowel falls
# on the beat; the vowel fills the rest; coda consonants end it.
    for i, s in enumerate(syl):
        v = vow(s); on = ex(s['p'][:v]); co = ex(s['p'][v+1:]); o = sum(d for _, d in on); st = max(now, s['t']-o)
        if st > now: ev.append(('_', st-now, None)); now = st
        nx = syl[i+1] if i+1 < len(syl) else None; end = s['t']+s['d']-(10 if s['last'] else 0)  # a line's last syllable stops 10 frames early
        if nx and not s['last']: end = nx['t']-sum(d for _, d in ex(nx['p'][:vow(nx)]))  # inside a word line: end where the next onset begins
        f = True
        for x, d in on: ev.append((x, d, i if f else None)); f = False; now += d
        room = end-now-sum(d for _, d in co); assert room > 5, (s, room); q = s['p'][v]
        if q in DI: k = min(11, room//2); parts = [(DI[q][0], room-k), (DI[q][1], k)]  # diphthong: second vowel only at the end (max 11 frames)
        else: parts = [(q, room)]
        for x, d in parts: ev.append((x, d, i if f else None)); f = False; now += d
        for x, d in co: ev.append((x, d, None)); now += d
    ev.append(('_', 100, None)); return syl, ev
# main: write the include file. t() formats a label with .byte lines.
def main():
    syl, ev = compile_(); t = lambda n, v: ''.join((n if i == 0 else '')+'\t.byte '+','.join(str(int(x) & 255) for x in v[i:i+40])+'\n' for i in range(0, len(v), 40))
    raw = []                            # events: (sound | $80 on a new syllable, frames), 255 ends
    for p, d, s in ev:
        f = 128 if s is not None else 0
        while d > 0: k = min(d, 255); raw += [IX[p] | f, k]; d -= k; f = 0
    o = t('events', raw+[255, 0]); notes = sorted({n for s in syl for n in s['ch']}); nx = {n: i for i, n in enumerate(notes)}
    o += ''.join(t('chord%d' % v, [nx[s['ch'][v]] for s in syl]) for v in range(4)); sid = [round(hz(n)*16777216/985248) for n in notes]; o += t('sfl', sid)+t('sfh', [x >> 8 for x in sid])  # chords as indices into the note list; SID frequency = f * 2^24 / 985248
# OPL: block in bits 10-12, f-number = f * 2^(20-block) / 49716
    def fn(n):
        f = hz(n); b = 0
        while f*2**(20-b)/49716 > 1023: b += 1
        return round(f*2**(20-b)/49716) | b << 10
    F = [fn(n) for n in notes]; o += t('ffl', F)+t('ffh', [(x >> 8) | 0x20 for x in F]); P = list(PH.values()); MU = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15]  # ffh already contains key-on ($20); multiples the chip has
    cut = lambda f: max(1, min(255, round(f/46))); o += t('pf1', [cut(p[0]) for p in P])+t('pf2', [cut(p[1]) for p in P])+t('pf3', [cut(p[2]) for p in P])  # filter cutoff byte = f / 46 Hz (see cal.asm)
    for k, n in ((3, 'pa1'), (4, 'pa2'), (5, 'pa3'), (6, 'pno'), (7, 'pnf'), (8, 'pmo')): o += t(n, [p[k] for p in P])
    for k, n in ((0, 'mul1'), (1, 'mul2')): o += t(n, [min(MU, key=lambda m: abs(m*hz(nt)-p[k])) for p in P for nt in notes])  # per sound and note: the multiple closest to formant 1 and formant 2
# screen layout: for every syllable its line, column and length
    L = []; W = []; sl = []; sc = []; sn = []                                    # lines of text, place of each syllable
    for s in syl:
        if s['first']: L.append(''); W.append([])
        w = s['w']; w = w[1:] if w[0] == '-' else (' ' if L[-1] else '')+w; a = len(L[-1])+(w[0] == ' '); L[-1] += w; W[-1].append((a, len(L[-1])-a))
    for i, l in enumerate(L):
        x = (40-len(l))//2; assert len(l) < 40  # centred
        for a, n in W[i]: sl.append(i); sc.append(x+a); sn.append(n)
    o += t('sline', sl)+t('scol', sc)+t('slen', sn)+t('lcol', [(40-len(l))//2 for l in L])+'ltext\n'+''.join('_l%d\t.null "%s"\n' % (i, l) for i, l in enumerate(L))+'ltl\t.byte '+','.join('<_l%d' % i for i in range(len(L)))+'\nlth\t.byte '+','.join('>_l%d' % i for i in range(len(L)))+'\n'; print('\n'.join(L))
    o += 'NOTES = %d\nSYL = %d\n' % (len(notes), len(syl)); open('build/score.inc', 'w').write(o); T = sum(d for _, d, _ in ev); print(len(syl), 'syllables', len(raw)//2, 'events', len(notes), 'notes', len(P), 'sounds, %.1f s,' % (T/50), len(o), 'text'); return syl, ev  # labels, text, counts
if __name__ == '__main__': main()
