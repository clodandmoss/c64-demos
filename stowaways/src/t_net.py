"""6502 net against floating point, with the live minds: values, and what one lesson changes"""
# Test: the 6502 net against a floating point copy (values and learning curves, cycle counts).
# NOTE: it needs ztest.s, test.cfg and build/sim6502.so, which are not in this source folder.
import ctypes as C, json, subprocess, sys, numpy as np
import nettab
subprocess.run('ca65 -t none net.s -o build/net.o && ca65 -t none build/nettab.s -o build/nettab.o && ca65 -t none ztest.s -o build/ztest.o && ld65 -C test.cfg -Ln build/net.lbl -o build/net.bin build/net.o build/nettab.o build/ztest.o', shell=True, check=True)
S = C.CDLL('build/sim6502.so'); M = (C.c_ubyte*65536).in_dll(S, 'M'); A = C.c_ubyte.in_dll(S, 'A'); S.run.restype = C.c_long
Y = {l.split()[2][1:]: int(l.split()[1], 16) for l in open('build/net.lbl')}
b = open('build/net.bin', 'rb').read(); M[0x1000:0x1000+len(b)] = list(b)
st = json.load(open('minds.json'))
fix = lambda v: int(max(-32768, min(32767, round(v*4096)))) & 65535
W = []
for i, base in ((0, 0xe000), (1, 0xae00)):
    w, o, bi = st['two'][i]['brain']['value']; w = np.array(w); o = np.array(o)[:, 0]; W.append([w.copy(), o.copy(), bi[0]])
    raw = [fix(v) for v in w.ravel()] + [fix(v) for v in o] + [fix(bi[0])]; assert w.shape == (163, 24)
    by = [x for v in raw for x in (v & 255, v >> 8)]; M[base:base+len(by)] = by
def put(n, v): M[Y[n]] = v
def word(n): v = M[Y[n]] | M[Y[n]+1] << 8; return v - 65536 if v > 32767 else v
r = np.random.default_rng(5)
def rows(h, v, k): return [9+h, 48+v, 60+k, 99+((h*3+v*17+k*7) & 63)]
def q(m, d, ro): h = np.tanh((m[0][:9]*d[:, None]).sum(0)+m[0][ro].sum(0)); return h, float(h @ m[1] + m[2])
err = []; cy = [[], [], []]
for n in range(60):
    who = n & 1; m = W[who]; d8 = r.integers(0, 256, 9); d8[r.random(9) < .3] = 0; h, v, k = [int(r.integers(x)) for x in (39, 12, 39)]
    A.value = who; S.run(Y['_net_who'], 9999); M[Y['_dense']:Y['_dense']+9] = [int(x) for x in d8]; put('_nh', h); put('_nv', v); put('_nk', k)
    cy[0].append(S.run(Y['_net_base'], 10**6)); cy[1].append(S.run(Y['_net_q'], 10**6)); d = d8/256; hd, qq = q(m, d, rows(h, v, k)); err.append(word('_qres')/4096-qq)
print('value: worst error %.4f, mean %.4f; cycles base %d, value %d' % (max(map(abs, err)), np.mean(np.abs(err)), np.mean(cy[0]), np.mean(cy[1])))
assert max(map(abs, err)) < .03
# lessons: the same thing over and over, both must reach the target alike
for who in (0, 1):
    m = W[who]; A.value = who; S.run(Y['_net_who'], 9999); ex = [(r.integers(0, 256, 9), *[int(r.integers(x)) for x in (39, 12, 39)], float(r.normal(0, .4))) for _ in range(12)]; curve = []
    for ep in range(40):
        ea = eb = 0
        for d8, h, v, k, want in ex:
            M[Y['_dense']:Y['_dense']+9] = [int(x) for x in d8]; put('_nh', h); put('_nv', v); put('_nk', k); S.run(Y['_net_base'], 10**6); S.run(Y['_net_q'], 10**6)
            e = max(-1, min(1, want-word('_qres')/4096)); ea += e*e; z = int(round(e*4096)) & 65535; M[Y['_verr']] = z & 255; M[Y['_verr']+1] = z >> 8; cy[2].append(S.run(Y['_net_learn'], 10**6))
            ro = rows(h, v, k); d = d8/256; hd, qq = q(m, d, ro); f = max(-1, min(1, want-qq)); eb += f*f; g = f*m[1]*(1-hd*hd)/16; m[1] += f*hd/16; m[2] += f/16; m[0][:9] += np.outer(d, g); [m[0].__setitem__(i, m[0][i]+g) for i in ro]
        curve.append((round(ea, 4), round(eb, 4)))
    print('lessons', who, '6502 / float:', curve[0], curve[4], curve[14], curve[39]); assert curve[39][0] < .15*curve[0][0]
print('cycles of a lesson %d' % np.mean(cy[2]))
