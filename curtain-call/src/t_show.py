# Test: runs the whole program in the simulator (two full rounds), reads words
# and window colours from memory and checks them. Needs build/sim6502.so (from
# this folder's sim6502.c: it keeps I/O separate from RAM).
"""The whole show twice in the simulator: phases, words, windows, sun, time of the interrupt. t_show.py"""
import ctypes, re
from score import compile_
c = ctypes.CDLL('./build/sim6502.so'); c.frame.argtypes = [ctypes.c_long]; c.frame.restype = ctypes.c_long
M = (ctypes.c_ubyte*65536).in_dll(c, 'M'); IO = (ctypes.c_ubyte*4096).in_dll(c, 'IO'); PC = ctypes.c_uint16.in_dll(c, 'PC'); P = ctypes.c_ubyte.in_dll(c, 'P'); BAD = ctypes.c_int.in_dll(c, 'BAD'); IRQC = ctypes.c_long.in_dll(c, 'IRQC')
L = {k: int(v[1:], 16) if v[0] == '$' else int(v) for k, v in re.findall(r'^(\w+)\s*= (\$[0-9a-f]+|\d+)', open('build/main.sym').read(), re.M)}  # labels from the 64tass symbol file
d = open('build/curtain-call.prg', 'rb').read(); M[1] = 0x37
for i, v in enumerate(d[2:]): M[0x801+i] = v
P.value = 0x24; PC.value = 2061; n = 0
while P.value & 4: n += c.frame(20000); assert not BAD.value and n < 6e7  # run boot until interrupts are enabled
ok = 1; top = []; seen = []; lit = {}; suns = []; rounds = 0; last = 0; t = 0
def check(n, x):
    global ok; ok &= bool(x); print('ok  ' if x else 'FAIL', n)
row = lambda r: ''.join(chr(max(32, M[0xc000+r*40+x] & 127)) for x in range(40)).strip()  # text of a screen row
win = [M[L['winl']+i]+256*M[L['winh']+i] for i in range(192)]; light = lambda: sum(IO[0x800+w] & 15 not in (0, 11) for w in win); syl, ev = compile_()  # lit window = colour RAM not black and not dark grey
while rounds < 2 and t < 20000:
    for _ in range(10): c.frame(1700); assert not BAD.value, hex(PC.value); top.append((IRQC.value, t, M[L['syl']], M[L['phase']]))  # one frame = 1 IRQ + 1700 cycles, ten times (10 bands)
    t += 1; x = row(22); p = M[L['phase']]
    if not seen or seen[-1][1] != x: seen.append((t, x))
    lit[x] = light(); suns.append(M[L['suny']])
    if p == 0 and last == 2: rounds += 1; first = t if rounds == 1 else first  # a round ends when phase goes from 2 back to 0
    last = p
top.sort(reverse=True); worst = top[0][0]; print('longest interrupts (cycles, picture, syllable, phase)', top[:6]); print('\n'.join('%6.1f s  %-34s %3d windows' % (a/50.12, x, lit[x]) for a, x in seen[:22]))
check('two rounds, %.1f s each' % (first/50.12), rounds == 2 and abs(t-2*first) < 3); check('same words both times', [x for _, x in seen[:len(seen)//2]] == [x for _, x in seen[len(seen)//2:len(seen)//2*2]])
check('counted up all: %d' % lit["counted up ev'ry window"], lit["counted up ev'ry window"] == 192); check('one left: %d' % lit['and lit one for your sake'], lit['and lit one for your sake'] == 1); check('bread in all: %d' % lit["Bread is in ev'ry window"], lit["Bread is in ev'ry window"] > 180)
check('the sun rises and sets for the next night', min(suns) < 82 and suns[-1] == 122); check('interrupt at most %d cycles' % worst, worst < 8600); print('PASS' if ok else 'FAIL')
