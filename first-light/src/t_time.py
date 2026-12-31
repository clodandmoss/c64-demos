# Run by hand: python3 t_time.py after mk.sh and after compiling sim6502.c.
# Reads the symbol file, calls s_play, move, heaven/water/disc for up to 9000
# frames, records the longest cycle count of each, checks that nothing runs
# away, and saves all SID register states to build/regs.npy.
"""How long does the work of a picture take? The beam gives 111 lines"""
import sys, re; from see import Sim
import ctypes, numpy as np
# Symbol table: from main.sym, plus zero page names from vars.inc and main.asm.
L = {k.strip(): int(v.strip().lstrip('$'), 16) for k, v in (l.split('=') for l in open('build/main.sym') if '=' in l and '$' in l)}; Z = re.findall(r'^(\w+) = z(?:\+(\d+))?', open('vars.inc').read(), re.M); L.update({n: 0xa0+int(o or 0) for n, o in Z}); L.update({n: int(v, 16) for n, v in re.findall(r'^(\w+) = \$(e\w)\b', open('main.asm').read(), re.M)})
s = Sim('build/first-light.prg'); c = s.c; c.run.argtypes = [ctypes.c_uint16, ctypes.c_long]; c.run.restype = ctypes.c_long; M = s.M; M[1] = 0x35
def call(n):
    k = c.run(L[n], 200000)
    if k < 0 or s.BAD.value: raise SystemExit('stuck in '+n)
    return k
# Set the picture variables as "night" in main.asm does.
call('s_init'); M[L['top']] = 50+135; M[L['lift']] = 1
M[L['bright']] = 0; M[L['open']] = 40; M[L['dim']] = 128
mx = {}; reg = []; at = {}
for f in range(9000):
    k = {'play': call('s_play')}
    if M[L['over']]: break
    k['move'] = call('move')
    n = ('heaven', 'water', 'heaven', 'disc')[M[L['t']] & 3]; k[n] = call(n)
    k['all'] = sum(k.values())
    for a, b in k.items():
        if b > mx.get(a, 0): mx[a] = b; at[a] = f
    reg.append([[s.IO[o+i] for i in range(25)] for o in (0x400, 0x420, 0x440)]); 
    if f in (300, 900, 3000, 6000, 6400, 7000, 7430, 7900): print(f, 'top', M[L['top']], 'bright', M[L['bright']], 'open', M[L['open']], 'dim', M[L['dim']], 'cut', M[L['cut']], 'rise', M[L['rise']+2]*256+M[L['rise']+1])
print('pictures', f, mx, at, 'may take', (312-251+44-3)*63); np.save('build/regs.npy', np.array(reg, 'u1'))
