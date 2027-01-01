# Writes build/nettab.s: lookup tables for net.s.
# sq1/sq2 = quarter squares. a*b = (a+b)^2/4 - (a-b)^2/4, so one 8x8 multiply is two table reads and a subtract.
# tanh_ = |tanh| for inputs -4..4 in 256 steps (127 = 1.0). dtan_ = derivative 1 - h^2 (255 = 1.0).
# rtab = a shuffled 0..255, used as cheap random numbers.
"""Tables for the net: products, tanh, noise. build/nettab.s"""
import numpy as np
r = np.random.default_rng(1)
def tab(n, v, al=False): return ('        .align 256\n' if al else '')+n+':\n'+''.join('        .byte '+','.join('$%02x' % (int(x) & 255) for x in v[i:i+16])+'\n' for i in range(0, len(v), 16))
# s2 is offset by 255 so that the second pointer can be 255-a: (y + 255 - a - 255)^2/4 = (y-a)^2/4
s1 = [x*x//4 for x in range(512)]; s2 = [(x-255)**2//4 for x in range(512)]
o = '        .export tanh_, dtan_, sq1l, sq1h, sq2l, sq2h, rtab\n        .segment "TABLES"\n'
# tables are page aligned: the low byte of the pointer can then be used directly as an index offset
for n, s in (('sq1', s1), ('sq2', s2)): o += tab(n+'l', [x & 255 for x in s], 1)+tab(n+'h', [x >> 8 for x in s], 1)
o += tab('tanh_', [min(127, round(128*abs(np.tanh((i-128+.5)/32)))) for i in range(256)], 1)
p = list(range(256)); r.shuffle(p); o += tab('rtab', p, 1)
o += tab('dtan_', [round(255*(1-(i/128)**2)) for i in range(128)])
open('build/nettab.s', 'w').write(o)
