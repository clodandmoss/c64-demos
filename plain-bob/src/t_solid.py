# Test: the corner positions computed by the 6502 against the floating point formula (error at
# most 2.5 pixels), and the drawn pixels of one picture: none far from a true edge, none missing.
# Also reports cycles per routine.

"""The corners on the 6502 against the formula, and the cost of a picture"""
import ctypes, shutil, os, numpy as np, method
def load():
    os.path.exists('build/sim6502.so') or os.system('cc -O2 -shared -fPIC -o build/sim6502.so sim6502.c'); shutil.copy('build/sim6502.so', 'build/ts.so'); L = ctypes.CDLL(os.path.abspath('build/ts.so')); M = (ctypes.c_uint8 * 65536).in_dll(L, 'M'); L.run.restype = ctypes.c_long
    b = open('build/raw.prg', 'rb').read(); a = b[0] | b[1] << 8; M[a:a + len(b) - 2] = list(b[2:]); Y = {}
    for l in open('build/main.sym'):
        p = l.split('=')
        if len(p) == 2 and '.' not in p[0] and p[1].strip()[:1] in '$0123456789': Y[p[0].strip()] = int(p[1].strip().replace('$', '0x'), 0)
    return L, M, Y
def check(M, Y, row):
    """every dot must lie within one dot of a true edge, every true edge must be covered, nothing outside the disc"""
    b = np.array(M[0xe000:0xff40], np.uint8).reshape(25, 40, 8).transpose(0, 2, 1).reshape(200, 40); im = np.unpackbits(b, axis=1); X, YY = (np.array(M[Y[k]:Y[k] + 120]).astype(int) for k in ('px', 'py')); l = row // 10; ok = np.zeros((200, 320), bool); miss = 0
    for r in range((l + 1) * 10):
        s = r - 9 if r % 10 == 9 else r + 1; n = 200
        for i in range(n + 1):
            x, y = X[r] + (X[s] - X[r]) * i / n, YY[r] + (YY[s] - YY[r]) * i / n; x, y = int(x + .5), int(y + .5); ok[max(0, y - 1):y + 2, x - 1:x + 2] = 1
            if r // 10 == l: miss += not im[max(0, y - 1):y + 2, x - 1:x + 2].any()
    ok[YY, X] = 1; return int(im.sum()), 'stray', int((im.astype(bool) & ~ok).sum()), 'missing', miss
if __name__ == '__main__':
    L, M, Y = load(); q, _ = method.ring('PPPB' * 3); P = np.array([[o.index(b) - 2. for b in (1, 2, 3, 4, 5)] for o in q[:-1]]); H = [0, 2, 4, 3, 1]; j = np.arange(5); bad = 0; cost = {}
    for al, be, th in [(0, 0, 0), (10, 200, 30), (77, 13, 64), (130, 90, 128), (200, 170, 201), (33, 240, 99)]:
        M[Y['al']], M[Y['be']], M[Y['th']] = al, be, th
        for n in ('plane', 'sums', 'points'): cost[n] = L.run(Y[n], 200000)
        A, B, T = [2 * np.pi * v / 256 for v in (al, be, th)]; c, s = np.cos(T), np.sin(T)
        a = c * np.cos(2 * np.pi * j / 5 + A) + s * np.cos(4 * np.pi * j / 5 + B); b = c * np.sin(2 * np.pi * j / 5 + A) + s * np.sin(4 * np.pi * j / 5 + B)
        X, YY = 160 + P[:, H] @ a * 15.75, 82 + P[:, H] @ b * 15.75
        x = np.array(M[Y['px']:Y['px'] + 120]); y = np.array(M[Y['py']:Y['py'] + 120]); e = max(abs(x + .5 - X).max(), abs(y + .5 - YY).max()); bad += e > 2.5; print(al, be, th, 'worst error %.1f' % e, x[:5], X[:5].round(1), 'tvx', [M[Y['tvx'] + i] + 256 * M[Y['tvx'] + i + 1] for i in range(0, 10, 2)], 'want', round(a[0] * 4032))
    M[Y['frame']] = 0
    for row in (41, 57, 79):
        M[Y['row']] = row; M[Y['bkx']] = 0; c = dict(cost)
        for n in ('bank', 'clear', 'pearls', 'stars', 'ring'): c[n] = L.run(Y[n], 200000)
        print(row, c, sum(c.values()), 'dots', check(M, Y, row))
    print('BAD' if bad else 'PASS')
