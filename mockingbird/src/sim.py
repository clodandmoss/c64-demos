# sim.py : test harness around sim6502.c: loads a prg, runs boot until the
# interrupt is on, then one interrupt per frame(). Shared with another piece
# t_sing.py passes mock.prg.
"""The whole program in the simulator, with a picture of the screen. sim.py pictures out.png every"""
import ctypes, sys, re
import numpy as np
from PIL import Image
PAL = [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141), (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120), (148, 224, 137), (120, 105, 196), (159, 159, 159)]
class Sim:
    def __init__(s, prg='build/mock.prg', sym='build/main.sym'):
        c = s.c = ctypes.CDLL('./build/sim6502.so'); c.run.argtypes = [ctypes.c_uint16, ctypes.c_long]; c.run.restype = c.frame.restype = ctypes.c_long; c.frame.argtypes = [ctypes.c_long]
        s.M = (ctypes.c_ubyte*65536).in_dll(c, 'M'); s.IO = (ctypes.c_ubyte*4096).in_dll(c, 'IO'); s.K = (ctypes.c_ubyte*8).in_dll(c, 'K'); s.PC = ctypes.c_uint16.in_dll(c, 'PC'); s.P = ctypes.c_ubyte.in_dll(c, 'P'); s.BAD = ctypes.c_int.in_dll(c, 'BAD'); s.irqc = ctypes.c_long.in_dll(c, 'IRQC')
        s.L = {k: int(v[1:], 16) if v[0] == '$' else int(v) for k, v in re.findall(r'^(\w+)\s*= (\$[0-9a-f]+|\d+)', open(sym).read(), re.M)}
        ctypes.memset(s.M, 0, 65536); d = open(prg, 'rb').read(); s.M[1] = 0x37
        for i, v in enumerate(d[2:]): s.M[0x801+i] = v  # BASIC area load at $0801, entry 2061
        for i in range(8): s.K[i] = 0
        s.joy = 0xff; s.P.value = 0x24; s.PC.value = 2061; s.boot = 0; s.n = 0; s.worst = 0
        while s.P.value & 4:                       # until interrupts are allowed
            s.boot += c.frame(20000)
            if s.BAD.value: raise SystemExit('illegal code %02x at %04x' % (s.BAD.value, s.PC.value))
            if s.boot > 60e6: raise SystemExit('hangs at %04x' % s.PC.value)
    def frame(s):                       # joystick in $dc00
        s.IO[0xc00] = s.joy; s.c.frame(18200); s.worst = max(s.worst, s.irqc.value); s.n += 1
        if s.BAD.value: raise SystemExit('illegal code %02x at %04x, picture %d' % (s.BAD.value, s.PC.value, s.n))
    def b(s, n, i=0): return s.M[s.L[n]+i]
    def w(s, n): return s.M[s.L[n]] | s.M[s.L[n]+1] << 8 | s.M[s.L[n]+2] << 16
    def cave(s): return bytes(s.M[s.L['map']:s.L['map']+220])
# pic: render the character screen (hires / multicolour)
    def pic(s):
        M, IO = s.M, s.IO; o = np.zeros((200, 320), 'u1'); mc = np.array([IO[0x21], IO[0x22], IO[0x23], 0], 'u1') & 15
        for r in range(25):
            for x in range(40):
                c = M[0x400+r*40+x]; k = IO[0x800+r*40+x] & 15; q = np.array(M[0x2000+c*8:0x2008+c*8], 'u1')
                if k & 8 and IO[0x16] & 16: mc[3] = k & 7; o[r*8:r*8+8, x*8:x*8+8] = np.repeat(mc[np.stack([q >> 6 & 3, q >> 4 & 3, q >> 2 & 3, q & 3], 1)], 2, 1)
                else: o[r*8:r*8+8, x*8:x*8+8] = np.where(np.unpackbits(q[:, None], 1), k, mc[0])
        return Image.fromarray(np.array(PAL, 'u1')[o])
def sheet(ps, out, cols=3):
    o = Image.new('RGB', (330*cols, 210*-(-len(ps)//cols)), (60, 0, 60))
    for i, p in enumerate(ps): o.paste(p, (i % cols*330, i//cols*210))
    o.save(out)
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; out = sys.argv[2] if len(sys.argv) > 2 else 'rec/s.png'; ev = int(sys.argv[3]) if len(sys.argv) > 3 else n
    s = Sim(); print('starts after %.1f s' % (s.boot/985248)); ps = []
    for i in range(n):
        s.frame()
        if (i+1) % ev == 0: ps.append(s.pic())
    sheet(ps, out); print('interrupt at most', s.worst, 'asked', s.w('asked'), 'knew', s.w('knew'), 'dreams', s.b('dreams'))
