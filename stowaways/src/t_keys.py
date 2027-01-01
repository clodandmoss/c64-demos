"""Every key once: a gift near one of them, F1 the view of their minds"""
# Test: press every key once (matrix positions in R) and check that the gift appeared.
from sim import Sim
from tiles import KIND
from PIL import Image
s = Sim(); R = [(7, 0), (7, 3), (1, 0), (1, 3), (2, 0), (2, 3), (3, 0), (3, 3), (4, 0)]; want = 'ball bell mirror lamp book cube drum melon flower'.split(); ok = 1
for _ in range(900): s.frame()
cnt = lambda k: sum(s.b('_tk', i) == KIND.index(k) for i in range(100))
for (r, b), k in zip(R, want):
    a = cnt(k); s.K[r] = 1 << b
    for _ in range(12): s.frame()
    s.K[r] = 0
    for _ in range(20): s.frame()
    n = cnt(k); ok &= n in (a+1,) ; print(k, a, n)
p = s.pic(); s.K[0] = 16
for _ in range(9): s.frame()
s.K[0] = 0; q = []
for i in range(400):
    s.frame()
    if i % 130 == 129: q.append(s.pic())
im = Image.new('RGB', (324*4, 204))
for i, x in enumerate([p]+q): im.paste(x, (i*324, 0))
im.save('rec/keys.png'); print('PASS' if ok and s.b('_mode') else 'FAIL')
