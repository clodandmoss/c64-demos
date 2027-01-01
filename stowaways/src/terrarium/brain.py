"""A small brain: needs, a model of the world, values, curiosity, dreams. Plain Python, learns while it lives"""
# PC ORIGINAL of the brain. Two nets: 'model' predicts what happens (event + need changes, not on the
# C64), 'value' says how good an idea is (this one became net.s). NB sense inputs, then one-hot held,
# verb, kind and a 64 wide hash. export.py imports KI/NONE from here to keep the numbering.
import math
import random

from world import EVENTS, KIND_LIST, NEEDS, VERBS

V1 = [38, 11, 53]                          # kinds, verbs, events at birth of the first pair, later ones follow behind them

NONE = 'none'
DULL = ('nothing', 'cant_take', 'yuck', 'too_hard')
KI = {k: i for i, k in enumerate(KIND_LIST[:V1[0] - 1] + [NONE] + KIND_LIST[V1[0] - 1:])}
VI = {v: i for i, v in enumerate(VERBS)}
EI = {e: i for i, e in enumerate(EVENTS)}
NB = len(NEEDS) + 4
NK = len(KI)
NIN = NB + NK + len(VERBS) + NK + 64      # last block: hashed held+verb+target pairs
HID = 24


class Net:
    """Two layers, sparse input, plain gradient steps"""

    def __init__(self, nout, rng, scale=.3):
        self.w = [[rng.gauss(0, scale) for _ in range(HID)] for _ in range(NIN)]
        self.o = [[rng.gauss(0, .05) for _ in range(nout)] for _ in range(HID)]
        self.b = [0.0] * nout

    def hidden(self, x):
        h = [0.0] * HID
        for i, v in x:
            wi = self.w[i]
            for j in range(HID):
                h[j] += v * wi[j]
        return [math.tanh(v) for v in h]

    def out(self, h):
        o = self.b[:]
        for j, hj in enumerate(h):
            oj = self.o[j]
            for k in range(len(o)):
                o[k] += hj * oj[k]
        return o

    def learn(self, x, h, grad, lr):
        """Step against grad, the error at the outputs"""
        back = [sum(g * w for g, w in zip(grad, self.o[j])) * (1 - h[j] * h[j]) for j in range(HID)]
        for j in range(HID):
            oj, hj = self.o[j], lr * h[j]
            for k, g in enumerate(grad):
                oj[k] -= hj * g
        for k, g in enumerate(grad):
            self.b[k] -= lr * g
        for i, v in x:
            wi, lv = self.w[i], lr * v
            for j in range(HID):
                wi[j] -= lv * back[j]


def soft(z):
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


class Brain:
    def __init__(self, rng, curiosity=1.0, sociable=1.0, bold=.25):
        self.rng = rng
        self.model = Net(len(EVENTS) + len(NEEDS), rng)
        self.value = Net(1, rng, .2)
        self.curiosity, self.sociable, self.bold = curiosity, sociable, bold
        self.tried = {}            # (held, verb, kind): [count, slow surprise, fast surprise, pointless]
        self.memory = []           # replay
        self.surprise = 3.0
        self.steps = 0

    def look(self, need, ctx, held, verb, kind):
        """Encode a situation and a plan as sparse input"""
        held, kind = held or NONE, kind or NONE
        x = [(i, need[n]) for i, n in enumerate(NEEDS)]
        x += [(len(NEEDS) + i, v) for i, v in enumerate(ctx)]
        p = NB
        x.append((p + KI[held], 1.0))
        p += NK
        x.append((p + VI[verb], 1.0))
        p += len(VERBS)
        x.append((p + KI[kind], 1.0))
        p += NK
        x.append((p + (KI[held] * 131 + VI[verb] * 17 + KI[kind] * 7) % 64, 1.0))
        return x

    def q(self, x):
        return self.value.out(self.value.hidden(x))[0]

    def expect(self, x):
        """Return event chances and expected changes of needs"""
        o = self.model.out(self.model.hidden(x))
        return soft(o[:len(EVENTS)]), o[len(EVENTS):]

    def interest(self, held, verb, kind):
        """Novelty plus learning progress: high for things that still teach something"""
        t = self.tried.get((held or NONE, verb, kind or NONE))
        if not t:
            return 1.0
        return .8 / math.sqrt(1 + t[0]) + max(0.0, min(1.0, (t[1] - t[2]) * .6)) * (t[0] < 60)

    def experience(self, x, key, event, delta, reward, nxt, own=True):
        """Learn from one lived or watched moment. Return surprise in nats"""
        h = self.model.hidden(x)
        o = self.model.out(h)
        s = self._model_step(x, h, o, event, delta, .08)
        t = self.tried.setdefault(key, [0, 3.0, 3.0, 0.0])
        t[0] += 1 if own else .5
        t[3] += .3 * ((event in DULL) - t[3])
        t[1] += .08 * (s - t[1])
        t[2] += .35 * (s - t[2])
        self.surprise += .02 * (s - self.surprise)
        if own:
            self._value_step(x, reward, nxt, .05)
        self.memory.append((x, event, delta, reward if own else None, nxt, s))
        if len(self.memory) > 1500:
            k = min(range(0, 200), key=lambda i: self.memory[i][5] + self.rng.random())
            self.memory.pop(k)
        self.steps += 1
        return s

    def _model_step(self, x, h, o, event, delta, lr):
        ne = len(EVENTS)
        p = soft(o[:ne])
        i = EI[event]
        s = -math.log(max(p[i], 1e-9))
        g = p[:]
        g[i] -= 1
        g += [2 * (o[ne + k] - delta.get(n, 0)) for k, n in enumerate(NEEDS)]
        self.model.learn(x, h, g, lr)
        return s

    def _value_step(self, x, reward, nxt, lr):
        h = self.value.hidden(x)
        q = self.value.out(h)[0]
        best = max((self.q(n) for n in nxt), default=0) if nxt else 0
        err = q - (reward + .85 * best)
        self.value.learn(x, h, [max(-1, min(1, err))], lr)

    def dream(self, n=4):
        """Replay moments, surprising ones more often. Return the last one"""
        m = None
        for _ in range(n):
            if not self.memory:
                return None
            a, b = self.rng.choice(self.memory), self.rng.choice(self.memory)
            m = a if a[5] > b[5] else b
            x, event, delta, reward, nxt, _ = m
            h = self.model.hidden(x)
            self._model_step(x, h, self.model.out(h), event, delta, .04)
            if reward is not None:
                self._value_step(x, reward, nxt, .03)
        return m

    def imagine(self, need, ctx, kinds):
        """Think up something never tried. Return the plan with the most promising expected outcome"""
        best = None
        held = [k for k in kinds if k]
        for _ in range(40):
            if not held:
                break
            h, k = self.rng.choice(held), self.rng.choice(held)
            if h == k and h != 'stone' or (h, 'use', k) in self.tried:
                continue
            p, d = self.expect(self.look(need, ctx, h, 'use', k))
            score = 1 - p[EI['nothing']] - sum(d) + self.rng.random() * .2
            if best is None or score > best[0]:
                best = (score, h, k, EVENTS[max(range(len(p)), key=p.__getitem__)])
        return best

    def choose(self, options, need, ctx, held, temp=.07):
        """Pick from options (verb, kind, cost, bonus). Return index, why, input"""
        best, total = [], 0
        for verb, kind, cost, bonus in options:
            x = self.look(need, ctx, held, verb, kind)
            q = self.q(x)
            c = self.interest(held, verb, kind) * self.curiosity * (.25 + need['wonder'])
            t = self.tried.get((held or NONE, verb, kind or NONE))
            best.append((q + c + bonus - cost - (.3 * t[3] if t else 0), q, c, x))
        m = max(b[0] for b in best)
        w = [math.exp((b[0] - m) / temp) for b in best]
        total = self.rng.random() * sum(w)
        for i, v in enumerate(w):
            total -= v
            if total <= 0:
                break
        why = 'curious' if best[i][2] > max(best[i][1], .15) else 'wants'
        return i, why, best[i][3]

    def grow(self, nk, nv, ne):
        """Make room for things, verbs and events that are new in the world since the last sleep"""
        dk, dv, de = NK - nk, len(VERBS) - nv, len(EVENTS) - ne
        old = [NB + nk, NB + nk + nv, NB + 2 * nk + nv]
        add = [dk, dv, dk]
        self.shift = lambda x: [(i + sum(a for o, a in zip(old, add) if i >= o), v) for i, v in x]
        for net, scale in ((self.model, .3), (self.value, .2)):
            for o, a in sorted(zip(old, add), reverse=True):
                net.w[o:o] = [[self.rng.gauss(0, scale) for _ in range(HID)] for _ in range(a)]
        if de:
            for row in self.model.o:
                row[ne:ne] = [self.rng.gauss(0, .05) for _ in range(de)]
            self.model.b[ne:ne] = [-2.0] * de

    def dump(self):
        r = lambda m: [[round(v, 5) for v in row] for row in m]
        return {'model': [r(self.model.w), r(self.model.o), self.model.b], 'value': [r(self.value.w), r(self.value.o), self.value.b],
                'tried': [[*k, *[round(z, 4) for z in v]] for k, v in self.tried.items()], 'memory': self.memory[-1500:], 'surprise': self.surprise, 'steps': self.steps,
                'traits': [self.curiosity, self.sociable, self.bold], 'dims': [NK, len(VERBS), len(EVENTS)]}

    @classmethod
    def load(cls, d, rng):
        b = cls(rng, *d['traits'])
        for net, k in ((b.model, 'model'), (b.value, 'value')):
            net.w, net.o, net.b = d[k]
        b.grow(*d.get('dims', V1))
        shift = b.shift
        b.tried = {tuple(t[:3]): t[3:] for t in d['tried']}
        b.memory = [(shift(m[0]), m[1], m[2], m[3], m[4] and [shift(n) for n in m[4]], m[5]) for m in d['memory']]
        b.surprise, b.steps = d['surprise'], d['steps']
        return b
