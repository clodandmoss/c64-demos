# Test: run the program in the simulator and save pictures of given frames.
"""Contact sheet: t_see.py out seed frame,frame,... [columns]"""
import sys, time
from sim import *
s = Sim(seed=int(sys.argv[2])); fr = [int(v) for v in sys.argv[3].split(',')]; c = int(sys.argv[4]) if len(sys.argv) > 4 else 3; o = []; t = time.time()  # argv: output png, seed, comma separated frame numbers, columns
for f in fr:
    s.frame(f - s.n); o.append(s.pic()); print(f, 'bar', s.z('bar'), 'row', s.z('row'), 'phase', s.z('phase'), 'tip', s.z('tip'), 'flakes', s.z('flno'), 'worst irq', s.worst, '%.0f s' % (time.time()-t))
w = Image.new('RGB', (320*c, 200*-(-len(o)//c)))
for i, x in enumerate(o): w.paste(x, (i%c*320, i//c*200))
w.save(sys.argv[1])
