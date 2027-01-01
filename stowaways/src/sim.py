"""The whole program in the simulator, with a picture of the screen. sim.py [frames] [out.png] [every]"""
# Harness around sim6502.so: loads the .prg and the label file, runs frames with two interrupts each
# (lines 217 and 250), renders the screen (chars + sprites) to an image. Used by all t_*.py tests.
import ctypes, sys, re
import numpy as np
from PIL import Image
PAL = [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141), (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120), (148, 224, 137), (120, 105, 196), (159, 159, 159)]
class Sim:
    def __init__(s, prg=None, lib='./build/sim6502.so', lbl=None):
        import os; prg = prg or os.environ.get('PRG', 'build/stowaways.prg'); lbl = lbl or os.environ.get('LBL', 'build/main.lbl')
        c = s.c = ctypes.CDLL(lib); c.run.argtypes = [ctypes.c_uint16, ctypes.c_long]; c.run.restype = c.frame.restype = ctypes.c_long; c.frame.argtypes = [ctypes.c_long]
        s.M = (ctypes.c_ubyte*65536).in_dll(c, 'M'); s.IO = (ctypes.c_ubyte*4096).in_dll(c, 'IO'); s.K = (ctypes.c_ubyte*8).in_dll(c, 'K'); s.PC = ctypes.c_uint16.in_dll(c, 'PC'); s.P = ctypes.c_ubyte.in_dll(c, 'P'); s.BAD = ctypes.c_int.in_dll(c, 'BAD'); s.irqc = ctypes.c_long.in_dll(c, 'IRQC')
        s.L = {}
        for l in open(lbl): _, a, n = l.split(); s.L[n[1:]] = int(a, 16)
        ctypes.memset(s.M, 0, 65536); d = open(prg, 'rb').read(); s.M[1] = 0x37
        for i, v in enumerate(d[2:]): s.M[0x801+i] = v
        for i in range(8): s.K[i] = 0
        # 2061 = the SYS address of the unpacker
        s.P.value = 0x24; s.PC.value = 2061; s.boot = 0; s.n = 0; s.worst = [0, 0]
        # run until the program enables interrupts: unpacking is finished
        while s.P.value & 4:                       # until interrupts are allowed
            s.boot += c.frame(20000)
            if s.BAD.value: raise SystemExit('illegal code %02x at %04x' % (s.BAD.value, s.PC.value))
            if s.boot > 60e6: raise SystemExit('hangs at %04x' % s.PC.value)
    def frame(s):
        for i, line in enumerate((217, 250)):
            s.IO[0x12] = line; s.c.frame(17000 if i else 1900); s.worst[i] = max(s.worst[i], s.irqc.value)
            if i == 0: s.low = (s.IO[0x11], s.IO[0x18])
            if s.BAD.value: raise SystemExit('illegal code %02x at %04x, picture %d' % (s.BAD.value, s.PC.value, s.n))
        s.n += 1
    def b(s, n, i=0): return s.M[s.L[n]+i]
    def w(s, n, i=0): return s.M[s.L[n]+2*i] | s.M[s.L[n]+2*i+1] << 8
    def pic(s):
        M, IO = s.M, s.IO; o = np.zeros((200, 320), 'u1')
        for r in range(25):
            for x in range(40):
                c = M[0x400+r*40+x]; col = IO[0x800+r*40+x] & 15
                if r < 21: bg = IO[0x21+(c >> 6)] & 15; g = 0x2000+(c & 63)*8
                else: bg = 0; g = 0x2800+c*8
                bits = np.unpackbits(np.array(M[g:g+8], 'u1')[:, None], 1); o[r*8:r*8+8, x*8:x*8+8] = np.where(bits, col, bg)
        for i in range(7, -1, -1):
            if IO[0x15] >> i & 1:
                x = (IO[i*2] | (IO[0x10] >> i & 1) << 8)-24; y = IO[i*2+1]-50; q = M[0x7f8+i]*64
                for r in range(21):
                    for k in range(24):
                        if M[q+r*3+k//8] >> (7-k % 8) & 1 and 0 <= y+r < 200 and 0 <= x+k < 320: o[y+r, x+k] = IO[0x27+i] & 15
        return Image.fromarray(np.array(PAL, 'u1')[o])
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; out = sys.argv[2] if len(sys.argv) > 2 else 'rec/s.png'; ev = int(sys.argv[3]) if len(sys.argv) > 3 else n
    s = Sim(); print('unpacked in %.1f s' % (s.boot/985248)); ps = []
    for i in range(n):
        s.frame()
        if i % ev == ev-1: ps.append(s.pic())
    c = min(3, len(ps)); im = Image.new('RGB', (c*324, -(-len(ps)//c)*204))
    for i, p in enumerate(ps): im.paste(p, (i % c*324, i//c*204))
    im.save(out); print('interrupts at most', s.worst, 'tick', s.w('_tick'), 'words above', s.L['_tick'])
