"""The world: a small island with weather, seasons, things and hidden rules"""
# PC world: map shape, things, growth, weather and all rules of nature. main.c (grow, nature, act) and
# the rule table in export.py are the C64 translation. export.py reuses _shape/add to make the small island.
import math
import random

W, H = 48, 27
DAY = 3600                    # ticks per day
SEASON_DAYS = 8
SEASONS = ('spring', 'summer', 'autumn', 'winter')

# kind: portable, blocks the way
KINDS = {
    'bush': (0, 1), 'berrybush': (0, 1), 'berry': (1, 0), 'tree': (0, 1), 'nut': (1, 0), 'kernel': (1, 0),
    'stick': (1, 0), 'stone': (1, 0), 'flower': (1, 0), 'mushroom': (1, 0), 'shell': (1, 0), 'clay': (1, 0),
    'water': (0, 1), 'fire': (0, 1), 'pot': (1, 0), 'jam': (1, 0), 'berrypot': (1, 0), 'waterpot': (1, 0),
    'fish': (1, 0), 'grilledfish': (1, 0), 'seed': (1, 0), 'sprout': (0, 0), 'melonplant': (0, 1), 'melon': (1, 0),
    'bell': (1, 0), 'drum': (0, 1), 'mirror': (0, 1), 'ball': (1, 0), 'lamp': (1, 0), 'book': (1, 0), 'cube': (1, 0),
    'frog': (0, 0), 'butterfly': (0, 0), 'drawing': (0, 0), 'friend': (0, 0), 'cave': (0, 0), 'sky': (0, 0),
    'bottle': (1, 0),
}
KIND_LIST = list(KINDS)
VERBS = ('eat', 'touch', 'take', 'use', 'give', 'drop', 'watch', 'sleep', 'wander', 'follow', 'talk', 'sing')
NEEDS = ('food', 'rest', 'warmth', 'company', 'wonder')
FLOTSAM = ('ball', 'bell', 'mirror', 'lamp', 'book', 'cube', 'drum', 'bottle')
GIFTS = ('ball', 'bell', 'mirror', 'lamp', 'book', 'cube', 'drum', 'berry', 'flower', 'melon', 'shell')

EVENTS = [
    'nothing', 'tasty', 'very_tasty', 'feast', 'too_hard', 'yuck', 'sick', 'ouch', 'hot', 'wet', 'got_it', 'cant_take',
    'nut_fell', 'leaves', 'hop', 'flutter', 'myself', 'ring', 'boom', 'music', 'rolled', 'light', 'sea_sound', 'smells_nice',
    'cuddle', 'gift_welcome', 'gift_ignored', 'nut_open', 'fire_born', 'fire_fed', 'pot_made', 'pot_filled', 'jam_made',
    'fish_caught', 'ripples', 'grilled', 'planted', 'watered', 'drew', 'sparks', 'broke', 'stars', 'pretty', 'rain_song',
    'slept', 'walked', 'together', 'talked', 'pictures', 'hums', 'put_down', 'fire_out', 'picked',
    'sang', 'duet', 'letter', 'sent', 'empty']


class Thing:
    __slots__ = ('id', 'kind', 'x', 'y', 'age', 'data')

    def __init__(self, tid, kind, x, y, age=0, data=None):
        self.id, self.kind, self.x, self.y, self.age, self.data = tid, kind, x, y, age, data

    def dump(self):
        return [self.id, self.kind, self.x, self.y, self.age, self.data]


class World:
    def __init__(self, seed=1):
        self.rng = random.Random(seed)
        self.tick = int(DAY * .28)
        self.things = {}
        self.at = {}
        self.nid = 1
        self.rain = 0.0
        self.cloud = 0.3
        self.wind = 0.2
        self.sounds = []
        self.sea = []
        self.ground = []
        self._shape()
        self._fill()

    # --- island outline: a wobbly ellipse with a pond and a brook; 'w' water, 's' sand, 'g' grass
    # --- shape -------------------------------------------------------------
    def _shape(self):
        r = self.rng
        px, py = r.randint(13, 17), r.randint(8, 12)
        ph = [r.random() * 6.28 for _ in range(6)]
        g = []
        for y in range(H):
            row = ''
            for x in range(W):
                a = math.atan2(y - H / 2, (x - W / 2) * H / W)
                d = math.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2))
                coast = .93 + .05 * math.sin(3 * a + ph[0]) + .04 * math.sin(7 * a + ph[1])
                pond = math.hypot((x - px) / 5.2, (y - py) / 3.1) + .12 * math.sin(4 * a + ph[2])
                brook = x > px and abs(y - py - 2.2 * math.sin((x - px) * .22) * ((x - px) / 30)) < .6 and x < W - 1
                if d > coast or pond < 1 or (brook and x > W * .62):
                    row += 'w'
                elif d > coast - .11 or pond < 1.35:
                    row += 's'
                else:
                    row += 'g'
            g.append(row)
        self.ground = g

    # find a free tile, optionally near a point and on certain ground
    def _free(self, near=None, on='g', tries=400):
        for _ in range(tries):
            if near:
                x = near[0] + self.rng.randint(-4, 4)
                y = near[1] + self.rng.randint(-3, 3)
            else:
                x, y = self.rng.randrange(W), self.rng.randrange(H)
            if 0 <= x < W and 0 <= y < H and self.ground[y][x] in on and (x, y) not in self.at:
                return x, y
        return None

    def add(self, kind, pos=None, near=None, on='g', data=None):
        if pos is None:
            pos = self._free(near, on)
        if pos is None or pos in self.at:
            pos = self._free(pos or near, 'gs')
        if pos is None:
            return None
        t = Thing(self.nid, kind, pos[0], pos[1], 0, data)
        self.nid += 1
        self.things[t.id] = t
        self.at[pos] = t.id
        return t

    def remove(self, t):
        self.things.pop(t.id, None)
        if self.at.get((t.x, t.y)) == t.id:
            del self.at[(t.x, t.y)]

    def turn(self, t, kind, data=None):
        t.kind, t.age, t.data = kind, 0, data

    def move(self, t, x, y):
        if 0 <= x < W and 0 <= y < H and self.ground[y][x] != 'w' and (x, y) not in self.at:
            del self.at[(t.x, t.y)]
            t.x, t.y = x, y
            self.at[(x, y)] = t.id
            return True
        return False

    def _fill(self):
        for kind, n, on in (('tree', 34, 'g'), ('berrybush', 13, 'g'), ('bush', 6, 'g'), ('stone', 12, 'gs'), ('stick', 12, 'g'), ('flower', 16, 'g'),
                            ('mushroom', 5, 'g'), ('nut', 6, 'g'), ('shell', 7, 's'), ('clay', 6, 's'), ('frog', 2, 's'), ('butterfly', 4, 'g'), ('cave', 1, 'g'), ('seed', 2, 'g')):
            for _ in range(n):
                self.add(kind, on=on)

    # --- time: 3600 ticks = one day, 8 days = one season
    # --- time --------------------------------------------------------------
    @property
    def day(self):
        return self.tick // DAY + 1

    @property
    def hour(self):
        return self.tick % DAY / DAY * 24

    @property
    def season(self):
        return SEASONS[(self.tick // DAY // SEASON_DAYS) % 4]

    @property
    def light(self):
        """Return 0 at night to 1 at noon"""
        return max(0.0, min(1.0, .5 + 1.4 * math.sin((self.hour - 6.5) / 24 * 2 * math.pi)))

    @property
    def cold(self):
        base = {'spring': .3, 'summer': .1, 'autumn': .4, 'winter': .75}[self.season]
        return min(1.0, base + .3 * (1 - self.light) + .2 * (self.rain > .1))

    def count(self, kind):
        return sum(t.kind == kind for t in self.things.values())

    # one world tick: weather every 60, growth every 20, restock and tide every 240
    def step(self, busy=()):
        """Advance one tick. busy = occupied creature positions"""
        self.tick += 1
        self.sounds = [(k, x, y, n - 1) for k, x, y, n in self.sounds if n > 1]
        r = self.rng
        if self.tick % 60 == 0:
            self.cloud = min(1, max(0, self.cloud + r.uniform(-.09, .09) + (.35 - self.cloud) * .02))
            self.wind = min(1, max(0, self.wind + r.uniform(-.1, .1)))
            self.rain = min(1.0, self.rain + .15) if self.cloud > .68 else max(0.0, self.rain - .12)
        if self.tick % 20 == 0:
            for t in list(self.things.values()):
                self._grow(t, busy)
        if self.tick % 240 == 0:
            self._balance()
            self._tide()

    def _grow(self, t, busy):
        r = self.rng
        t.age += 20
        warm = self.season != 'winter'
        if t.kind == 'bush' and warm and t.age > 800 and r.random() < .018 * (1 + 2 * (self.rain > .1)):
            self.turn(t, 'berrybush')
        elif t.kind == 'fire':
            t.data = (t.data or 900) - 20 * (1 + (self.rain > .3))
            if t.data <= 0:
                self.remove(t)
                self.sounds.append(('hiss', t.x, t.y, 6))
        elif t.kind == 'sprout':
            t.data = (t.data or 0) + (2 if self.rain > .1 else 1)
            if t.data > 260 and warm:
                self.turn(t, 'melonplant')
        elif t.kind in ('frog', 'butterfly') and r.random() < (.5 if t.kind == 'butterfly' else .15) * (.2 + self.light):
            x, y = t.x + r.randint(-1, 1), t.y + r.randint(-1, 1)
            if (x, y) not in busy:
                self.move(t, x, y)
        elif t.kind == 'drawing' and (t.age > 2 * DAY or self.rain > .5 and r.random() < .02):
            self.remove(t)
        elif t.kind in ('berry', 'fish', 'melon', 'mushroom', 'flower') and t.age > 2.5 * DAY and r.random() < .02:
            self.remove(t)

    def coast(self):
        """Return a free beach tile at the open sea"""
        spots = [(x, y) for y in range(1, H - 1) for x in range(1, W - 1) if self.ground[y][x] == 's' and (x, y) not in self.at and any(self.ground[y + b][x + a] == 'w' for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
        edge = [p for p in spots if math.hypot((p[0] - W / 2) / (W / 2), (p[1] - H / 2) / (H / 2)) > .75]
        return self.rng.choice(edge or spots) if spots else None

    def _tide(self):
        """Wash things ashore: letters that are due, now and again a find"""
        due = [m for m in self.sea if m['due'] <= self.tick]
        if due and self.count('bottle') < 4 and (p := self.coast()):
            self.sea.remove(due[0])
            self.add('bottle', pos=p, on='s', data=due[0])
        elif self.rng.random() < .035 * (1 + self.rain) and (p := self.coast()):
            k = self.rng.choice(FLOTSAM)
            if self.count(k) < 2:
                self.add(k, pos=p, on='s')

    def _balance(self):
        """Keep nature stocked"""
        r, s = self.rng, self.season
        want = {'flower': {'spring': 20, 'summer': 16, 'autumn': 7, 'winter': 1}[s], 'mushroom': {'spring': 2, 'summer': 2, 'autumn': 9, 'winter': 0}[s],
                'nut': {'spring': 5, 'summer': 5, 'autumn': 14, 'winter': 9}[s], 'stick': 12, 'stone': 10, 'shell': 6, 'clay': 5, 'butterfly': 4 if s in ('spring', 'summer') else 0,
                'frog': 2 if s != 'winter' else 0, 'seed': 2}
        for k, n in want.items():
            c = self.count(k)
            if c < n and r.random() < .6:
                trees = [t for t in self.things.values() if t.kind == 'tree']
                near = r.choice(trees) if k in ('nut', 'stick', 'mushroom') and trees else None
                self.add(k, near=(near.x, near.y) if near else None, on='s' if k in ('shell', 'clay', 'frog') else 'g')
            elif c > n + 6 and k in ('flower', 'butterfly', 'frog', 'mushroom'):
                self.remove(r.choice([t for t in self.things.values() if t.kind == k]))

    # --- rules -------------------------------------------------------------
    # the rules: returns (event, need changes); negative change = need gets better
    def act(self, c, verb, t, friend):
        """Do verb with thing t. Return event and changes of needs, negative = better"""
        r, held = self.rng, c.held
        k = t.kind if isinstance(t, Thing) else t
        d = {}
        if verb == 'eat':
            food = {'berry': ('tasty', .3), 'kernel': ('very_tasty', .42), 'melon': ('feast', .75), 'jam': ('feast', .8), 'grilledfish': ('feast', .85), 'fish': ('yuck', .12)}
            src = k if isinstance(t, Thing) else held
            if src == 'berrybush':
                self.turn(t, 'bush')
                return 'tasty', {'food': -.34}
            if src == 'melonplant':
                self.turn(t, 'sprout')
                return 'feast', {'food': -.75}
            if src in food:
                e, v = food[src]
                self._consume(c, t)
                if src == 'jam':
                    self.add('pot', near=(c.x, c.y), on='gs')
                    d['warmth'] = -.25
                if src == 'melon':
                    self.add('seed', near=(c.x, c.y))
                return e, {'food': -v, **d}
            if src == 'mushroom':
                self._consume(c, t)
                return 'sick', {'rest': .3, 'food': .05}
            if src == 'nut':
                return 'too_hard', {}
            return 'yuck', {'food': .01}
        if verb == 'touch':
            if k == 'friend':
                friend.need['company'] = max(0, friend.need['company'] - .3)
                return 'cuddle', {'company': -.45, 'warmth': -.08}
            if k == 'fire':
                return 'hot', {'rest': .12, 'warmth': -.15}
            if k == 'water':
                return 'wet', {'warmth': .12 if self.cold > .3 else -.04}
            if k == 'tree':
                if r.random() < (.35 if self.season != 'spring' else .12):
                    self.add('nut', near=(t.x, t.y), on='gs')
                    return 'nut_fell', {}
                return 'leaves', {}
            if k == 'frog':
                for _ in range(6):
                    if self.move(t, t.x + r.randint(-3, 3), t.y + r.randint(-2, 2)):
                        break
                return 'hop', {}
            if k == 'butterfly':
                for _ in range(6):
                    if self.move(t, t.x + r.randint(-4, 4), t.y + r.randint(-3, 3)):
                        break
                return 'flutter', {}
            if k == 'mirror':
                return 'myself', {'company': -.05}
            if k == 'bell':
                self.sounds.append(('ding', t.x, t.y, 8))
                return 'ring', {}
            if k == 'drum':
                self.sounds.append(('boom', t.x, t.y, 8))
                return 'boom', {}
            if k == 'ball':
                dx, dy = t.x - c.x, t.y - c.y
                for n in (3, 2, 1):
                    if self.move(t, t.x + (dx or r.choice((-1, 1))) * n, t.y + dy * n):
                        break
                return 'rolled', {}
            if k == 'lamp':
                t.data = 0 if t.data else 1
                return 'light', {}
            if k == 'shell':
                return 'sea_sound', {}
            if k == 'flower':
                return 'smells_nice', {}
            if k == 'book':
                return 'pictures', {}
            if k == 'bottle':
                if not t.data:
                    return 'empty', {}
                c.letter, t.data = t.data, None
                return 'letter', {'company': -.3}
            if k == 'cube':
                self.sounds.append(('hum', t.x, t.y, 8))
                return 'hums', {}
            return 'nothing', {}
        if verb == 'take':
            if k in ('berrybush', 'melonplant') and held is None:
                self.turn(t, 'bush' if k == 'berrybush' else 'sprout')
                c.held = 'berry' if k == 'berrybush' else 'melon'
                return 'picked', {}
            if isinstance(t, Thing) and KINDS[k][0] and held is None:
                self.remove(t)
                c.held, c.load = k, t.data
                return 'got_it', {}
            return 'cant_take', {}
        if verb == 'drop':
            if held:
                self.add(held, pos=(c.x, c.y), on='gs', data=c.load)
                c.held = c.load = None
                return 'put_down', {}
            return 'nothing', {}
        if verb == 'give':
            if not held:
                return 'nothing', {}
            good = {'berry': 'food', 'kernel': 'food', 'jam': 'food', 'melon': 'food', 'grilledfish': 'food'}.get(held)
            c.held, gift = None, held
            if good and friend.need['food'] > .25:
                friend.need['food'] = max(0, friend.need['food'] - .35)
            elif friend.held is None:
                friend.held = gift
            else:
                self.add(gift, near=(friend.x, friend.y), on='gs')
            liked = bool(good) or gift in ('flower', 'ball', 'shell', 'bell', 'lamp', 'book', 'cube')
            friend.need['company'] = max(0, friend.need['company'] - (.35 if liked else .1))
            return ('gift_welcome', {'company': -.4}) if liked else ('gift_ignored', {'company': -.1})
        if verb == 'use':
            return self._use(c, held, t, k)
        if verb == 'watch':
            if k == 'sky':
                if self.rain > .1:
                    return 'rain_song', {}
                return ('stars', {}) if self.light < .2 and self.cloud < .6 else ('pretty', {}) if .1 < self.light < .55 else ('nothing', {})
            return ('pretty', {}) if k in ('butterfly', 'flower', 'drawing', 'fire', 'frog', 'fish') else ('nothing', {})
        return 'nothing', {}

    def _consume(self, c, t):
        if isinstance(t, Thing):
            self.remove(t)
        else:
            c.held = None

    # 'use held on thing' rules
    def _use(self, c, held, t, k):
        r = self.rng
        pair = (held, k)
        if pair == ('stone', 'nut'):
            self.turn(t, 'kernel')
            return 'nut_open', {}
        if pair == ('stone', 'stone'):
            self.sounds.append(('tick', t.x, t.y, 4))
            return 'sparks', {}
        if pair == ('stone', 'stick') and self.rain < .4:
            self.turn(t, 'fire', 1500)
            return 'fire_born', {'warmth': -.2}
        if pair == ('stick', 'fire'):
            t.data = min(4000, (t.data or 0) + 1200)
            c.held = None
            return 'fire_fed', {'warmth': -.1}
        if pair == ('waterpot', 'fire'):
            self.remove(t)
            c.held = 'pot'
            return 'fire_out', {}
        if pair == ('clay', 'fire'):
            c.held = 'pot'
            return 'pot_made', {}
        if pair == ('pot', 'water'):
            c.held = 'waterpot'
            return 'pot_filled', {}
        if pair == ('pot', 'berrybush'):
            self.turn(t, 'bush')
            c.held = 'berrypot'
            return 'pot_filled', {}
        if pair == ('berrypot', 'fire'):
            c.held = 'jam'
            return 'jam_made', {}
        if pair == ('fish', 'fire'):
            c.held = 'grilledfish'
            return 'grilled', {}
        if pair == ('bottle', 'water'):
            c.held = c.load = None
            return 'sent', {'company': -.15}
        if pair == ('stick', 'water'):
            if r.random() < .3:
                self.add('fish', near=(c.x, c.y), on='gs')
                return 'fish_caught', {}
            return 'ripples', {}
        if pair == ('stick', 'drum') or pair == ('stick', 'bell') or pair == ('stick', 'pot'):
            self.sounds.append(('song', t.x, t.y, 14))
            return 'music', {}
        if held == 'waterpot' and k in ('sprout', 'bush', 'flower'):
            if k == 'sprout':
                t.data = (t.data or 0) + 90
            elif k == 'bush':
                t.age += 1200
            c.held = 'pot'
            return 'watered', {}
        if held == 'stone' and k in ('mirror', 'pot', 'lamp'):
            self.turn(t, 'shell') if k == 'mirror' else self.remove(t)
            self.sounds.append(('crash', t.x, t.y, 8))
            return 'broke', {'company': .05}
        return 'nothing', {}

    def ground_use(self, c):
        """Use the held thing on the ground: plant a seed, draw in sand"""
        g = self.ground[c.y][c.x]
        spot = next(((c.x + dx, c.y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= c.x + dx < W and 0 <= c.y + dy < H
                     and (c.x + dx, c.y + dy) not in self.at and self.ground[c.y + dy][c.x + dx] in 'gs'), None)
        if c.held == 'seed' and g == 'g' and spot:
            self.add('sprout', pos=spot)
            c.held = None
            return 'planted', {}
        if c.held == 'stick' and spot and self.ground[spot[1]][spot[0]] == 's':
            d = c.drawings.make(c.name)
            half = [d[i * 3:i * 3 + 3] for i in range(6)]
            self.add('drawing', pos=spot, on='s', data=''.join(''.join('#' if v else '.' for v in row + row[::-1]) for row in half))
            return 'drew', {}
        return 'nothing', {}

    # save/load as JSON
    # --- storage -----------------------------------------------------------
    def dump(self):
        return {'tick': self.tick, 'things': [t.dump() for t in self.things.values()], 'nid': self.nid, 'rain': self.rain, 'cloud': self.cloud,
                'wind': self.wind, 'sea': self.sea, 'ground': self.ground, 'rng': self.rng.getstate()}

    @classmethod
    def load(cls, d):
        w = cls.__new__(cls)
        w.rng = random.Random()
        st = d['rng']
        w.rng.setstate((st[0], tuple(st[1]), st[2]))
        w.tick, w.nid, w.rain, w.cloud, w.wind, w.ground = d['tick'], d['nid'], d['rain'], d['cloud'], d['wind'], d['ground']
        w.things, w.at, w.sounds, w.sea = {}, {}, [], d.get('sea', [])
        for a in d['things']:
            t = Thing(*a)
            w.things[t.id] = t
            w.at[(t.x, t.y)] = t.id
        return w
