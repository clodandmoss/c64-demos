# Test (simulator): every key 1-8 plays its note, changes the air and bumps
# aircnt. K[line] = column bits of the pressed key.
"""Keys 1 to 8 ring a bell and change the air"""
from sim import *
s = Sim(seed=4); s.frame(132*6)
KEYS = [(7, 0), (7, 3), (1, 0), (1, 3), (2, 0), (2, 3), (3, 0), (3, 3)]  # (keyboard line, column bit) of keys 1..8
import numpy as np
for i, (l, b) in enumerate(KEYS):
    c = s.z('aircnt'); s.K[l] = 1 << b; s.frame(10); s.K[l] = 0; s.frame(10)
    n = s.M[s.Y['note'] + 17]; assert n == [60,62,64,65,67,69,71,72][i], (i, n); assert s.z('airi') == (i + s.z('off')) & 7, i; assert s.z('aircnt') != c  # track 17 is the key bell
print('ok eight keys')
