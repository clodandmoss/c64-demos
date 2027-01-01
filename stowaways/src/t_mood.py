"""Needs per five days: do they stay well? t_mood.py days"""
# Test: average needs per 5 island days.
import sys
from sim import Sim
s = Sim(); total = 0; tick = 0; a = [0]*10; n = 0; nxt = 5*3600
while total < int(sys.argv[1])*3600:
    s.frame(); t = s.w("_tick"); t = tick if (t-tick) & 65535 > 999 else t; total += (t-tick) & 65535; tick = t
    if s.n % 400 == 0: a = [x+s.w('_need', i)/65535 for i, x in enumerate(a)]; n += 1
    if total >= nxt: nxt += 5*3600; print('to day %2d  Clod %s   Moss %s' % (total//3600, *(' '.join('%.2f' % (x/n) for x in a[k:k+5]) for k in (0, 5)))); a = [0]*10; n = 0
