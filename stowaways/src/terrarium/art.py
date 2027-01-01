"""Taste: likes what is a little new. Two of them near each other make a style, and styles wander"""
# Songs and drawings with a simple taste model. sing() in main.c is the small C64 version.
import math

STEPS = 16                                  # song = 16 steps, 0 = rest, 1 to 10 = note of a five tone scale
CELLS = 18                                  # drawing = left half of 6 x 6 dots


def song_vector(s):
    """Return rhythm and melody as numbers from 0 to 1"""
    last, line = 5, []
    for n in s:
        last = n or last
        line.append(last / 10)
    return [1.0 if n else 0.0 for n in s] + line


def drawing_vector(d):
    return [float(b) for b in d]


class Taste:
    def __init__(self, rng, kind, wish):
        self.rng, self.kind, self.wish = rng, kind, wish
        self.mean = None
        self.works = []                     # [liking, work, maker], best first

    def vector(self, w):
        return song_vector(w) if self.kind == 'song' else drawing_vector(w)

    def liking(self, w):
        """Return 0 to 1: best at the wished distance from everything known so far"""
        v = self.vector(w)
        if self.mean is None:
            return .5
        d = sum(abs(a - b) for a, b in zip(v, self.mean)) / len(v)
        return math.exp(-((d - self.wish) / .1) ** 2) * self.shape(w)

    def shape(self, w):
        """Prefer works that repeat a little and are not empty or full"""
        fill = sum(1 for n in w if n) / len(w)
        s = 1 - min(1, abs(fill - .55) * 1.8)
        if self.kind == 'song':
            same = sum(w[i] == w[i + 8] for i in range(8)) / 8
            jumps = [abs(a - b) for a, b in zip([n for n in w if n], [n for n in w if n][1:])]
            s *= (.4 + .6 * math.exp(-((same - .6) / .3) ** 2)) * (1 if not jumps else 1 / (1 + .15 * max(0, sum(jumps) / len(jumps) - 2)))
        return s

    def know(self, w, maker):
        """Hear or see a work: get used to it, keep it when it is good"""
        like = self.liking(w)
        v = self.vector(w)
        self.mean = v if self.mean is None else [m + .12 * (x - m) for m, x in zip(self.mean, v)]
        self.works = [[l * .985, x, m] for l, x, m in self.works if x != w]
        twin = next((o for o in self.works if self.alike(o[1], v) > .9), None)
        if not twin or twin[0] < like:
            self.works = [o for o in self.works if o is not twin] + [[like, list(w), maker]]
        self.works = sorted(self.works, key=lambda x: -x[0])[:12]
        return like

    def alike(self, w, v):
        return 1 - sum(abs(a - b) for a, b in zip(self.vector(w), v)) / len(v)

    def fresh(self):
        r = self.rng
        if self.kind == 'song':
            n, out = r.randint(3, 7), []
            for _ in range(8):
                n = max(1, min(10, n + r.choice((-2, -1, -1, 0, 1, 1, 2))))
                out.append(n if r.random() < .62 else 0)
            return out + out[:4] + [x if r.random() < .5 else 0 for x in out[4:]]
        return [int(r.random() < .5) for _ in range(CELLS)]

    def change(self, w):
        r, w = self.rng, list(w)
        for _ in range(r.randint(1, 3)):
            i = r.randrange(len(w))
            if self.kind == 'song':
                what = r.random()
                if what < .35:
                    w[i] = 0 if w[i] else r.randint(2, 9)
                elif what < .75 and w[i]:
                    w[i] = max(1, min(10, w[i] + r.choice((-1, 1, 2, -2))))
                else:
                    w = w[-1:] + w[:-1]
            else:
                w[i] ^= 1
        return w

    def make(self, name):
        """Try a dozen things in the head, keep the one that feels best"""
        tries = [self.fresh() for _ in range(3)]
        for _ in range(12):
            if self.works:
                a = self.rng.choice(self.works[:5])[1]
                if len(self.works) > 1 and self.rng.random() < .4:
                    b, cut = self.rng.choice(self.works[:5])[1], self.rng.randrange(1, len(a))
                    a = a[:cut] + b[cut:]
                tries.append(self.change(a))
        best = max(tries, key=lambda w: self.liking(w) + self.rng.random() * .08)
        self.know(best, name)
        return list(best)

    def dump(self):
        return {'kind': self.kind, 'wish': self.wish, 'mean': self.mean, 'works': self.works}

    @classmethod
    def load(cls, d, rng):
        t = cls(rng, d['kind'], d['wish'])
        t.mean, t.works = d['mean'], d['works']
        return t


def closeness(a, b):
    """Return how alike two songs are, 0 to 1"""
    va, vb = song_vector(a), song_vector(b)
    return 1 - sum(abs(x - y) for x, y in zip(va, vb)) / len(va)
