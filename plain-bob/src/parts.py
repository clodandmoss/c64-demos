# Level of bells, floor, line and drums separately: run the player in the simulator up to a row,
# freeze player and SID registers into a small SID file, render it with sidplayfp with all other
# voices muted (-u), and measure.

"""Levels of bells, floor, line and drums apart. parts.py row,row.. seconds [mono]. Renders from a state made by the simulator"""
import subprocess, sys, wave, struct, numpy as np, concurrent.futures as F, msim
rows = [int(x) for x in sys.argv[1].split(',')]; ln = float(sys.argv[2]); n = 1 if len(sys.argv) > 3 else 3
s32 = lambda t: t.encode().ljust(32, b'\0')
def states():
    m = msim.M(n); f = 0; end = max(v for k, v in m.Y.items() if v < 0x4000 and k in ('ick', 'dstr')) + 0x40
    for r in sorted(rows):
        while f < r * 48: m.play(); f += 1
        code = bytes(m.M[0x1000:end]); regs = bytes(m.M[0xd400:0xd459])
        stub = bytes([0xa2, 0x58, 0xbd, 0x10, end >> 8 & 255 if 0 else 0, 0, 0]) ; org = 0x1000; at = org + len(code)
        d = at + 12; stub = bytes([0xa2, 0x58 if n == 3 else 0x18, 0xbd, d & 255, d >> 8, 0x9d, 0x00, 0xd4, 0xca, 0x10, 0xf7, 0x60])
        h = struct.pack('>4sHHHHHHHI', b'PSID', 4 if n == 3 else 2, 0x7c, 0, at, 0x1003, 1, 1, 0) + s32('x') * 3 + struct.pack('>HBBBB', 4 | 0x20 | (0x280 if n == 3 else 0), 0, 0, 0x42 if n == 3 else 0, 0x44 if n == 3 else 0)
        open('build/st%d.sid' % r, 'wb').write(h + struct.pack('<H', org) + code + stub + regs)
def r(k):
    row, name, mute = k; o = 'build/part_%d%s.wav' % (row, name)
    subprocess.run(['nice', 'sidplayfp', '-q', '-w' + o, '-t%g' % ln, '-mnf'] + ['-u%d' % v for v in mute] + ['build/st%d.sid' % row], capture_output=True)
    w = wave.open(o); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()) / 32768; a = a - a.mean(0)
    S = np.abs(np.fft.rfft(a.mean(1))) ** 2; f = np.fft.rfftfreq(len(a), 1 / w.getframerate()); hi = S[f > 60].sum() / S.sum()
    return row, name, 10 * np.log10((a ** 2).mean() * hi + 1e-12), abs(a).max()
if __name__ == '__main__':
    states(); al = set(range(1, 10))
    P = [('all', []), ('bells', al - {1, 3, 4, 6, 7, 9}), ('floor', al - {2}), ('line', al - {5}), ('drums', al - {8})] if n == 3 else [('all', []), ('bells', [2]), ('rest', [1, 3])]
    R = list(F.ThreadPoolExecutor(6).map(r, [(t, a, m) for t in rows for a, m in P]))
    for t in rows: print('row %3d ' % t, '  '.join('%s %.1f (%.2f)' % (a, l, p) for q, a, l, p in R if q == t))
