# The ringing method "Plain Bob Doubles". A change swaps neighbouring places. A lead is
# 5 1 5 1 5 1 5 1 5 plus a lead end (P plain or B bob). ring(calls) gives all rows.
# Run alone it searches all 4096 call sequences for those that ring all 120 orders once.

"""Plain Bob Doubles: which calls ring all 120 orders once"""
import itertools
CH = {'5': (0, 2), '1': (1, 3), 'P': (2,), 'B': (1,)}   # left place of each swap
def step(r, c):
    r = list(r)
    for i in CH[c]: r[i], r[i + 1] = r[i + 1], r[i]
    return tuple(r)
def ring(calls):
    r = (1, 2, 3, 4, 5); rows = [r]; ch = []
    for c in calls:
        for x in '515151515' + c: ch.append(x); r = step(r, x); rows.append(r)
    return rows, ch
if __name__ == '__main__':
    good = [''.join(c) for c in itertools.product('PB', repeat=12) if (lambda q: q[-1] == (1, 2, 3, 4, 5) and len(set(q[:-1])) == 120)(ring(c)[0])]
    print(len(good), good[:20])
    q, ch = ring('PPPB' * 3); print(len(set(q[:-1])), q[-1]); print([''.join(map(str, x)) for x in q[::10]])
