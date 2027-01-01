# Writes build/notes.inc (tables for sound.s) and build/fire.inc (addresses of the two fire characters for sys.s).
"""Tones of the five tone scale, letters as sounds, short noises. build/notes.inc, build/fire.inc"""
from tiles import TILE
# index 0 = rest, 1..10 = two octaves of C major pentatonic from MIDI 60 (middle C)
N = [0]+[60+n for n in (0, 2, 4, 7, 9, 12, 14, 16, 19, 21)]
# MIDI note -> SID frequency register: Hz * 2^24 / PAL clock 985248
sid = lambda m: round(440*2**((m-69)/12)*16777216/985248)
# MIDI note -> OPL (FM) value: 10 bit F-number at sample rate 49716 Hz, block (octave) in bits 10-12, bit 13 = key on
def fm(m):
    f = 440*2**((m-69)/12); b = 0
    while f*2**(20-b)/49716 > 1023: b += 1
    return round(f*2**(20-b)/49716) | b << 10 | 0x2000
t = lambda n, v: n+': .byte '+','.join(str(int(x) & 255) for x in v)+'\n'
# pl/ph = SID low/high bytes, pl2/ph2 = one octave up, fl/fh = FM (one octave down), bl_/bh_ = the two FM bell notes
o = t('pl', [sid(m) & 255 for m in N])+t('ph', [sid(m) >> 8 for m in N])+t('pl2', [sid(m+12) & 255 for m in N])+t('ph2', [sid(m+12) >> 8 for m in N])
o += t('fl', [fm(m-12) & 255 for m in N])+t('fh', [fm(m-12) >> 8 for m in N])+t('bl_', [fm(84) & 255, fm(43) & 255])+t('bh_', [fm(84) >> 8, fm(43) >> 8])
# Speech: per letter a SID waveform (lw) and a frequency high byte (lf). Vowels = pulse ($41),
# voiced sounds m n l r w v = sawtooth ($21), all other consonants = noise ($81).
V = dict(a=20, e=26, i=36, o=16, u=12); W = {}; F = {}
for i in range(26):
    c = chr(97+i)
    if c in V: W[i+1], F[i+1] = 0x41, V[c]
    elif c in 'mnlrwv': W[i+1], F[i+1] = 0x21, {'m': 9, 'n': 11, 'l': 15, 'r': 13, 'w': 8, 'v': 12}[c]
    else: W[i+1], F[i+1] = 0x81, {'p': 30, 't': 90, 'k': 60, 's': 140, 'd': 50, 'b': 24}.get(c, 70)
o += t('lw', [W.get(i, 0x40) for i in range(32)])+t('lf', [F.get(i, 0) for i in range(32)])
# 1 tick, 2 boom, 3 splash, 4 crash, 5 hiss, 6 rustle, 7 pop, 8 gulp, 9 sparkle from the sky, 10 cuddle, 11 and 13 birds, 12 crickets
# Effects, one tuple each: waveform, frequency high byte, frequency step per frame, attack/decay,
# sustain/release, length in frames
X = [(0, 0, 0, 0, 0, 1), (0x81, 120, -10, 1, 0x00, 3), (0x11, 14, -1, 0x09, 0x08, 12), (0x81, 60, -2, 0x08, 0x08, 16), (0x81, 100, -4, 0x09, 0x09, 20), (0x81, 160, -3, 0x2a, 0x0a, 30), (0x81, 90, 3, 0x26, 0x06, 9), (0x11, 40, 6, 0x04, 0x04, 5), (0x21, 30, -3, 0x05, 0x05, 7), (0x15, 60, 5, 0x0a, 0x0a, 24), (0x11, 24, 1, 0x48, 0x48, 14), (0x11, 96, 9, 0x90, 0x03, 5), (0x11, 150, 0, 0x70, 0x02, 2), (0x11, 130, -7, 0x90, 0x03, 4)]
o += t('xw', [x[0] for x in X])+t('xf', [x[1] for x in X])+t('xd', [x[2] for x in X])+t('xa', [x[3] for x in X])+t('xs', [x[4] for x in X])+t('xl0', [x[5] for x in X])+'        .segment "DATA"\n'+t('xl_', [x[5] for x in X])+'        .segment "CODE"\n'
# xl_ is the running counter, so it must live in writable DATA
open('build/notes.inc', 'w').write(o); open('build/fire.inc', 'w').write('FIRE1 = $2000+%d\nFIRE2 = $2000+%d\n' % (TILE['fire']*8, TILE['fire2']*8))
