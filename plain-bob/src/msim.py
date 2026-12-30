# Runs the SID file version of the player in the 6502 simulator and reads registers, variables
# and cycles per frame.

"""Music in the simulator: registers per frame"""
import ctypes, shutil, os
class M:
    def __init__(s, n=3):
        so = 'build/msim%d.so' % n; os.path.exists('build/sim6502.so') or os.system('cc -O2 -shared -fPIC -o build/sim6502.so sim6502.c'); shutil.copy('build/sim6502.so', so); s.L = ctypes.CDLL(os.path.abspath(so)); s.M = (ctypes.c_uint8 * 65536).in_dll(s.L, 'M'); s.L.run.restype = ctypes.c_long
        b = open('build/tune%d.prg' % n, 'rb').read(); s.M[0x1000:0x1000 + len(b) - 2] = list(b[2:]); s.Y = {}
        for l in open('build/tune%d.sym' % n):
            p = l.split('=')
            if len(p) == 2 and '.' not in p[0] and p[1].strip()[:1] in '$0123456789': s.Y[p[0].strip()] = int(p[1].strip().replace('$', '0x'), 0)
        s.L.run(0x1000, 100000)
    def play(s): return s.L.run(0x1003, 100000)
    def v(s, n, i=0): return s.M[s.Y[n] + i]
if __name__ == '__main__':
    m = M(); w = 0
    for f in range(50 * 48 + 60):
        c = m.play(); w = max(w, c)
        if f >= 50 * 48 - 2: print(f, 'row', m.v('trow'), 'blow', m.v('blow'), m.v('mfr'), 'struck', m.v('struck'), 'drum', ' '.join('%02x' % m.M[0xd447 + i] for i in range(7)), 'bell1', ' '.join('%02x' % m.M[0xd400 + i] for i in range(7)), 'cyc', c)
    print('worst', w)
