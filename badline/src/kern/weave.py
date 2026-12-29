"""weave.py: one PAL frame as straight code. Timed events stand on their cycle, other work fills the gaps, the rest is nop.
Cycles count 1 to 63 as in the VIC-II article. dma[line] = (first, last) cycle the CPU is stopped"""
# HOW WEAVING WORKS. A demo effect normally runs from a raster interrupt and busy waits. Here the whole
# PAL frame (312 lines x 63 = 19656 cycles) is ONE straight piece of generated code that loops to
# itself. No interrupt, no waiting, no resynchronising: it stays on its cycle only because every
# instruction is counted. The *_frame.py scripts use this class:
#   badline()/sprites()  tell it when the VIC stops the CPU (no code can be placed there)
#   at(line, cycle, ..)  "this code must start exactly here" (colour writes, samples, $d016 tricks)
#   work(..)             "this code must run once per frame, any time" (music player, game logic)
#   emit()               sorts the events by time, pours work into the gaps between them and pads
#                        the rest with nop / bit / burn loops; returns 64tass source.
# Time 0 is cycle 1 of raster line 'org' (16).
LINES, CYC = 312, 63
import re, os
HERE = os.path.dirname(os.path.abspath(__file__))
# collect the symbol names that are zero page addresses (needed for 3 vs 4 cycle counting)
def names(*files):
    """Zero page names: anything defined below 256 or from t0"""
    z = {}
    for f in files:
        for l in open(os.path.join(HERE, f)):
            m = re.match(r'(\w+)\s*=\s*([\w$+]+)', l)
            if m:
                try: v = eval(re.sub(r'\$([0-9a-fA-F]+)', r'0x\1', m[2]), {}, dict(z))
                except Exception: continue
                z[m[1]] = v
    return {k for k, v in z.items() if 0 < v < 256 and k.lower() == k}
ZP = names('zp.inc')
# implied instructions that do not take 2 cycles
IMP = {'pha': 3, 'pla': 4, 'nop': 2}
# a small 6502 cycle counter for the instruction forms used here. Branches and page crossings are
# not modelled: only straight code goes in.
def cycles(code):
    """Count the cycles of straight code, page crossing is not seen"""
    n = 0
    for l in code.split('\n'):
        p = l.split(';')[0]; p = p if p[:1] == ' ' else p[len(p.split(' ')[0]):] if ' ' in p else ''; p = p.split()
        if not p: continue
        o, a = p[0], ''.join(p[1:]); st = o in ('sta', 'stx', 'sty'); rw = o in ('inc', 'dec', 'asl', 'lsr', 'rol', 'ror')
        if not a or a == 'a': n += IMP.get(o, 2)
        # immediate = 2, (zp),y = 5 read / 6 write
        elif a[0] == '#': n += 2
        elif a.endswith('),y'): n += 6 if st else 5
        else:
            # everything else: 3 zero page / 4 absolute; +1 indexed write; read-modify-write +2 more
            b, ix = (a[:-2], 1) if a[-2:] in (',x', ',y') else (a, 0); r = re.split(r'[+-]', b)[0]; z = r in ZP or re.fullmatch(r'\$[0-9a-f]{1,2}', r) is not None
            if z and a[-2:] == ',y' and o != 'ldx' and o != 'stx': z = False
            n += (3+ix+2*rw) if z else (4+(ix if st else 0)+(2+ix if rw else 0))
    return n
class Frame:
    def __init__(s, org=16, asm=None):
        if asm: ZP.update(names('zp.inc', asm))
        s.org, s.ev, s.dma, s.bg = org, [], {}, []
    # an event: (time in cycles from frame start, code, length). The assert catches a wrong hand count.
    def at(s, line, cyc, code, n):
        """Code of n cycles that starts at this cycle, A free"""
        assert cycles(code) == n, ('count', cycles(code), 'not', n, code)
        s.ev.append((((line-s.org) % LINES)*CYC+cyc-1, code, n))
    # a badline: the CPU is stopped from cycle 12 to 54 (43 cycles)
    def badline(s, line): s.dma.setdefault(line, []).append((12, 54))
    # sprite DMA: the CPU is stopped from 3 cycles before the first sprite fetch (cycle 55 for sprite 0,
    # 2 cycles more per sprite) for the 21 lines of the sprite. May run past cycle 63 into the next line.
    def sprites(s, y, first, last):
        """Sprites first to last start at line y: the CPU stops 3 cycles before the first fetch, 21 lines"""
        for l in range(y, y+21): s.dma.setdefault(l % LINES, []).append((55+2*first, 59+2*last))
    # work item: kept in order, placed wherever it fits
    def work(s, code, n=None):
        c = cycles(code); assert n in (None, c), ('count', c, 'not', n, code); s.bg.append((code, c))
    def emit(s, label):
        # all stop windows as (start time, length); merged with the events into one sorted timeline
        stop = sorted((((l-s.org) % LINES)*CYC+a-1, b-a+1) for l, v in s.dma.items() for a, b in v)
        ev = sorted(s.ev+[(t, None, k) for t, k in stop], key=lambda e: e[0]); out = [label]; t = 0; bg = list(s.bg); idle = 0; lost = 0
        # pad n cycles: 'burn' loop from 24 up, else nops (odd counts use one 3 cycle 'bit $ea'). 1 is impossible.
        def pad(n):
            nonlocal idle
            assert n != 1 and n >= 0, ('gap', n, 'line', t//CYC+s.org, 'cycle', t % CYC+1); idle += n
            if n >= 24: out.append(' #burn %d' % n); return
            if n & 1: out.append(' bit $ea'); n -= 3
            out.extend([' nop']*(n//2))
        # fill the gap up to the next event: take work items while they fit exactly or leave 2 or more
        def fill(to):
            nonlocal t
            while bg and (to-t == bg[0][1] or to-t >= bg[0][1]+2): c, n = bg.pop(0); out.append(c); t += n
            pad(to-t); t = to
        for te, code, n in ev:
            assert te >= t, ('overlap line', te//CYC+s.org, 'cycle', te % CYC+1, code, 'busy until', t//CYC+s.org, t % CYC+1)
            fill(te)
            # a stop window emits no code: the CPU is frozen there by the VIC itself
            if code is None: t += n; lost += n
            else: out.append(code); t += n
        # the last 8 cycles: lda left (3) + bne (2) + jmp (3) = loop to the frame start, or leave to partend
        fill(LINES*CYC-8); out.append(' lda left\n bne +\n jmp '+label+'\n+ jmp partend')
        assert not bg, ('work left', len(bg))
        s.free = idle; print(label, 'free cycles', idle, 'taken by the VIC', lost); return '\n'.join(out)+'\n'
# SAMPLE PLAYBACK, 156 samples per frame = one every 2 lines = 126 cycles = 7.8 kHz, 29 cycles each.
# Voice 1 as a DAC: freq high = sample value; $d404 = $11 (triangle on: the level reached since the
# last reset is proportional to the old frequency), $09 (test bit: oscillator back to 0), $01 (no
# waveform: the DAC holds the level while the oscillator runs for the next sample).
def samples(f, put=12):
    """Sample voice on the even lines, 29 cycles from cycle 12. Page number changes after the last one of the frame"""
    for i in range(156):
        l = (f.org+2*i) % LINES
        f.at(l, put, ' ldy #%d\n lda (smp),y\n sta $d401\n lda #$11\n sta $d404\n lda #$09\n sta $d404\n lda #$01\n sta $d404' % i, 29)
    # after the last sample: take the page for the next frame (chosen by the player)
    f.at((f.org-1) % LINES, put, ' lda nsmp\n sta smp+1', 6)
# register per stream 1..9: acid freq lo/hi, control, filter cutoff, voice 3 freq lo/hi, ctrl, AD, SR
REG = [0xd407, 0xd408, 0xd40b, 0xd416, 0xd40e, 0xd40f, 0xd412, 0xd413, 0xd414]
# the music player as woven work items: the same operations as 'play' in core.asm
def player(f):
    """Registers of this frame, then the next position. Always the same time"""
    for k in (7, 8, 0, 1, 2, 3, 4, 5, 6): f.work(' ldy pos\n lda (sng+%d),y\n sta $%04x' % (2*k+2, REG[k]), 12)
    f.work(' ldx pos\n lda carry,x\n clc\n adc bar\n tay\n lda nbar,y\n sta bar', 3+4+2+3+2+4+3)
    f.work(' lda next,x\n sta pos', 7)
    for k in range(10): f.work(' ldx bar\n lda seq+%d,x\n sta sng+%d' % (64*k, 2*k+1), 10)
    f.work(' ldx pos\n lda beatpos,x\n sta fib', 10)
    f.work(' ldx bar\n lda barend,x\n ldy pos\n and poszero,y\n sta left', 17)
    f.work(' ldy pos\n lda (sng),y\n sta nsmp', 11)
# pick a start cycle for n cycles of code near the end of line l (behind the visible picture):
# after a badline, or just before sprite DMA, or at 'late'
def free(f, l, n, late=50):
    """Start cycle for n cycles of code at the end of line l, so that it ends behind the picture"""
    st = f.dma.get(l % LINES, []); end = max([b for a, b in st], default=0)
    if any(a == 12 for a, b in st): return end+1
    if st: return 55-n
    return late
