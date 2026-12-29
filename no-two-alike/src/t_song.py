# Test: play verses in the simulator, print for each the size reached, the song
# read back from the live voice, and how many ticks the main loop ran late.
"""Steps behind the clock, sizes, and the song of every flake: t_song.py seed verses"""
import sys
from sim import *
s = Sim(seed=int(sys.argv[1])); N = 'C C# D D# E F F# G G# A A# B'.split(); nm = lambda n: N[n % 12] + str(n // 12)  # note names
s.frame(132*4+20); size = []            # skip the night (4 bars of 132 frames)
for v in range(int(sys.argv[2])):
    late = 0
    while s.z('phase') == 1: s.frame(5); late = max(late, s.z('sclk') - s.z('lastt') & 255)  # while growing: late = sclk - lastt
    size.append(s.z('tip')); o = []; last = -1
    while s.z('phase') == 2:
        s.frame()
        if s.z('row') != last and s.z('frame') == 3:  # frame 3 of a row: the note has been started
            last = s.z('row'); k = s.z('vrow'); n = s.M[s.Y['song'] + k]
            o.append(nm(s.M[s.Y['note'] + 2]) if n else '.')
    if v < 3: print('verse', v+1, 'tip', size[-1], 'late', late, ' '.join(o))
    s.frame(3)
print('sizes', *size, 'late', late, 'worst irq', s.worst)
