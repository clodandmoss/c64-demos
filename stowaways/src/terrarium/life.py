"""Two lives on one island: Clod, a curious lump of clay, and Moss, a cat"""
# PC life loop: two creatures with needs, memory, decisions, movement, learning, speech and visitors.
# This is the program minds.json was saved from; main.c is its C64 counterpart.
import collections
import json
import math
import os
import random
import re

import voices
from art import Taste, closeness
from brain import NONE, Brain
from words import Lexicon, shared
from world import DAY, EVENTS, GIFTS, H, KINDS, NEEDS, W, Thing, World

WEIGHT = {'food': 1.3, 'rest': 1.1, 'warmth': .9, 'company': .8, 'wonder': .7}
FOOD = ('berry', 'berrybush', 'kernel', 'melon', 'melonplant', 'jam', 'grilledfish')
JOY = {'music': .3, 'stars': .3, 'pretty': .16, 'rain_song': .2, 'smells_nice': .14, 'sea_sound': .2, 'ring': .14, 'boom': .14, 'rolled': .2, 'light': .12, 'hums': .2,
       'pictures': .25, 'drew': .3, 'myself': .2, 'hop': .15, 'flutter': .15, 'ripples': .1, 'fish_caught': .3, 'fire_born': .3, 'jam_made': .3, 'nut_open': .15, 'sparks': .12, 'planted': .2, 'watered': .12, 'pot_made': .3, 'sang': .16, 'duet': .35, 'letter': .5, 'sent': .3}
BIG = {'nut_open', 'fire_born', 'pot_made', 'jam_made', 'fish_caught', 'grilled', 'planted', 'drew', 'music', 'feast', 'duet', 'sent'}


def plain(text):
    """Return a post without the marks around own words"""
    return re.sub(r'\[\[(\w+)\|\w+\]\]', r'\1', text)


# comfort: the same cost curve as the C64 cost_ tables
def comfort(need):
    return -sum(WEIGHT[n] * need[n] ** 1.6 for n in NEEDS)


# one creature: needs (0 = fine, 1 = desperate), brain, lexicon, memory of seen things, current plan
class Creature:
    def __init__(self, name, who, x, y, rng, traits, sounds, line):
        self.name, self.who, self.x, self.y, self.rng, self.line = name, who, x, y, rng, line
        self.need = {'food': .35, 'rest': .2, 'warmth': .2, 'company': .4, 'wonder': .5}
        self.held = None
        self.brain = Brain(rng, *traits)
        self.lex = Lexicon(rng, sounds)
        self.seen = {}
        self.kinds = set()
        self.known = collections.Counter()
        self.plan = None
        self.asleep = False
        self.bubble = None
        self.wish = None
        self.bond = .1
        self.mood = 0.0
        self.last_post = -9999
        self.flip = False
        self.dreaming = None
        self.load = None
        self.letter = self.song = None
        self.songs, self.drawings = Taste(rng, 'song', .24 if who else .3), Taste(rng, 'drawing', .36 if who else .42)
        self.stats = collections.Counter()

    def dump(self):
        d = {k: getattr(self, k) for k in ('name', 'who', 'x', 'y', 'line', 'need', 'held', 'asleep', 'wish', 'bond', 'mood', 'last_post', 'flip')}
        return {**d, 'seen': [[k, *v] for k, v in self.seen.items()], 'kinds': sorted(self.kinds), 'known': dict(self.known), 'stats': dict(self.stats),
                'brain': self.brain.dump(), 'lex': self.lex.dump(), 'songs': self.songs.dump(), 'drawings': self.drawings.dump(), 'load': self.load}

    @classmethod
    def load(cls, d, rng):
        c = cls(d['name'], d['who'], d['x'], d['y'], rng, d['brain']['traits'], d['lex']['sounds'], d['line'])
        for k in ('need', 'held', 'asleep', 'wish', 'bond', 'mood', 'last_post', 'flip'):
            setattr(c, k, d[k])
        c.seen = {s[0]: tuple(s[1:]) for s in d['seen']}
        c.kinds, c.known, c.stats = set(d['kinds']), collections.Counter(d['known']), collections.Counter(d['stats'])
        if 'songs' in d:
            c.songs, c.drawings, c.load = Taste.load(d['songs'], rng), Taste.load(d['drawings'], rng), d['load']
        c.brain, c.lex = Brain.load(d['brain'], rng), Lexicon.load(d['lex'], rng)
        return c


# the whole simulation
class Life:
    def __init__(self, seed=None, learn=True, posts_file=None):
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.world = World(self.seed)
        self.learn = learn
        a, b = self.world._free((W // 2 - 4, H // 2)), self.world._free((W // 2 + 4, H // 2))
        self.two = [Creature('Clod', 0, *a, random.Random(self.seed + 1), (1.25, .8, .3), 'ptkmndb', .42),
                    Creature('Moss', 1, *b, random.Random(self.seed + 2), (.85, 1.0, .5), 'mnlsrwp', .6)]
        self.posts = collections.deque(maxlen=4000)
        self.posts_file = posts_file
        self.sent = self.sung = None
        self.pid = 1
        self.log = collections.deque(maxlen=60)
        self.curve = []
        self._acc = [0.0, 0, 0.0]
        self.season = self.world.season
        for c in self.two:
            self.post(c, voices.BIRTH, force=True)

    # --- sensing -----------------------------------------------------------
    def friend(self, c):
        return self.two[1 - c.who]

    def dist(self, a, b):
        return max(abs(a.x - b.x), abs(a.y - b.y))

    def ctx(self, c):
        w = self.world
        return (1 - w.light, min(1, w.rain), w.cold, 1.0 if self.dist(c, self.friend(c)) <= 4 else 0.0)

    # look: update the memory of things in sight
    def look(self, c):
        """Refresh what is in sight, forget what is gone"""
        w = self.world
        r = 5 + round(3 * w.light)
        for t in w.things.values():
            if abs(t.x - c.x) <= r and abs(t.y - c.y) <= r:
                c.seen[t.id] = (t.kind, t.x, t.y)
                if t.kind not in c.kinds:
                    c.kinds.add(t.kind)
                    c.need['wonder'] = max(0, c.need['wonder'] - .12)
                    if w.tick > DAY // 6 and t.kind not in ('sprout', 'berry'):
                        self.post(c, voices.SEE, x=t.kind)
        for i, (k, x, y) in list(c.seen.items()):
            if abs(x - c.x) <= r and abs(y - c.y) <= r:
                t = w.things.get(i)
                if not t or (t.x, t.y) != (x, y) or t.kind != k:
                    del c.seen[i]
        if len(c.seen) > 260:
            for i in self.rng.sample(sorted(c.seen), 20):
                del c.seen[i]

    # --- deciding ----------------------------------------------------------
    # options: all (verb, kind, walking cost, bonus) candidates
    def options(self, c):
        near = {}
        for i, (k, x, y) in c.seen.items():
            d = abs(x - c.x) + abs(y - c.y)
            if k not in near or d < near[k][0]:
                near[k] = (d, i, x, y)
        wx = min(((abs(x - c.x) + abs(y - c.y), x, y) for y in range(max(0, c.y - 9), min(H, c.y + 10)) for x in range(max(0, c.x - 9), min(W, c.x + 10)) if self.world.ground[y][x] == 'w'), default=None)
        if wx:
            near['water'] = (wx[0], None, wx[1], wx[2])
        out = []
        wish = c.wish
        for k, (d, i, x, y) in near.items():
            cost = .02 + .006 * d
            for v in ('eat', 'touch', 'watch', 'take' if not c.held else 'use'):
                bonus = 0
                if wish:
                    if v == 'use' and c.held == wish[0] and k == wish[1]:
                        bonus = .9
                    elif v == 'take' and k == wish[0]:
                        bonus = .5
                out.append((v, k, cost, bonus, (i, x, y)))
        f = self.friend(c)
        d = abs(f.x - c.x) + abs(f.y - c.y)
        cost = .02 + .005 * d
        out.append(('follow', 'friend', cost, 0, None))
        out.append(('touch', 'friend', cost, 0, None))
        if not f.asleep:
            out.append(('talk', 'friend', cost, 0, None))
            if c.held:
                out.append(('give', 'friend', cost, 0, None))
        if c.need['rest'] > .3:
            out.append(('sleep', None, .02, 0, None))
        out += [('wander', None, .03, 0, None), ('watch', 'sky', .02, 0, None), ('sing', None, .02, 0, None)]
        if c.held:
            if wish and wish[0] != c.held:
                out.append(('drop', None, .02, .45, None))
            out += [('drop', None, .02, 0, None), ('eat', None, .02, 0, None), ('use', None, .02, 0, None)]
        return out

    # idea: dream up an untried 'use' combination
    def idea(self, c):
        """Imagine something never tried, with things that can be carried or are around"""
        kinds = sorted({v[0] for v in c.seen.values() if KINDS[v[0]][0]} | {k for k in ('fire', 'water', 'drum', 'mirror', 'sprout', 'tree', 'bush') if k in c.kinds} | ({c.held} if c.held else set()))
        wish = c.brain.imagine(c.need, self.ctx(c), kinds)
        c.wish = [wish[1], wish[2], wish[3], self.world.tick] if wish else None
        return c.wish

    # decide: let the brain pick one option
    def decide(self, c):
        if self.learn and not c.wish and c.need['wonder'] > .5 and self.rng.random() < .15:
            self.idea(c)
        if c.wish and self.world.tick - c.wish[3] > DAY:
            c.wish = None
        opts = self.options(c)
        if not self.learn:
            i = self.rng.randrange(len(opts))
            why, x = 'random', None
        else:
            i, why, x = c.brain.choose([o[:4] for o in opts], c.need, self.ctx(c), c.held)
        v, k, cost, bonus, at = opts[i]
        if bonus:
            why = 'dream'
        c.plan = {'verb': v, 'kind': k, 'at': at, 'x': x, 'why': why, 'held': c.held, 't': self.world.tick, 'path': None, 'tries': 0}

    # --- moving ------------------------------------------------------------
    # walking: breadth first search (sys.s _bfs on the C64)
    def walkable(self, c, x, y):
        w = self.world
        if not (0 <= x < W and 0 <= y < H) or w.ground[y][x] == 'w':
            return False
        i = w.at.get((x, y))
        if i and KINDS[w.things[i].kind][1]:
            return False
        f = self.friend(c)
        return (x, y) != (f.x, f.y)

    def path(self, c, goal, reach=1):
        """Breadth first search to a tile within reach of goal"""
        start = (c.x, c.y)
        ok = lambda p: max(abs(p[0] - goal[0]), abs(p[1] - goal[1])) <= reach
        if ok(start):
            return []
        prev, q = {start: None}, collections.deque([start])
        while q:
            p = q.popleft()
            if ok(p):
                out = []
                while p != start:
                    out.append(p)
                    p = prev[p]
                return out[::-1]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (p[0] + dx, p[1] + dy)
                if n not in prev and self.walkable(c, *n):
                    prev[n] = p
                    q.append(n)
        return None

    def goal(self, c):
        p = c.plan
        f = self.friend(c)
        if p['kind'] == 'friend':
            return (f.x, f.y), 2 if p['verb'] in ('follow', 'talk') else 1
        if p['verb'] == 'wander':
            if 'to' not in p:
                for _ in range(30):
                    x, y = c.x + self.rng.randint(-12, 12), c.y + self.rng.randint(-9, 9)
                    if self.walkable(c, x, y):
                        p['to'] = (x, y)
                        break
                else:
                    p['to'] = (c.x, c.y)
            return p['to'], 0
        if p['at']:
            return p['at'][1:], 1
        return None, 0

    # --- doing -------------------------------------------------------------
    # run: walk towards the goal of the plan, then do()
    def run(self, c):
        p = c.plan
        g, reach = self.goal(c)
        if g and max(abs(c.x - g[0]), abs(c.y - g[1])) > reach:
            if not p['path'] or p['kind'] == 'friend' and self.world.tick % 6 == 0:
                p['path'] = self.path(c, g, reach)
                if p['path'] is None:
                    p['tries'] += 1
                    if p['at'] and p['at'][0]:
                        c.seen.pop(p['at'][0], None)
                    return self.finish(c, None, 'cant_take' if p['verb'] == 'take' else 'nothing', {})
            if self.world.tick - p['t'] > 90:
                c.plan = None
                return
            if c.need['rest'] > .85 and self.world.tick % 2:
                return
            if p['path']:
                x, y = p['path'][0]
                if self.walkable(c, x, y):
                    c.flip = x < c.x if x != c.x else c.flip
                    c.x, c.y = x, y
                    p['path'].pop(0)
                else:
                    p['path'] = None
            return
        self.do(c)

    # do: carry out the verb when in reach
    def do(self, c):
        p, f, w = c.plan, self.friend(c), self.world
        v, k = p['verb'], p['kind']
        if g := p['at']:
            c.flip = g[1] < c.x if g[1] != c.x else c.flip
        if v == 'sleep':
            c.asleep = True
            p['need'] = dict(c.need)
            c.bubble = None
            return
        if v == 'wander':
            return self.finish(c, None, 'walked', {})
        if v == 'sing':
            return self.sing(c, f)
        if v == 'follow':
            return self.finish(c, f, 'together', {'company': -.12})
        if v == 'talk':
            if f.asleep:
                c.plan = None
                return
            return self.talk(c, f)
        t = None
        if k == 'friend':
            t = 'friend'
        elif k in ('water', 'sky'):
            t = k
        elif p['at']:
            t = w.things.get(p['at'][0])
            if not t or t.kind != k or max(abs(t.x - c.x), abs(t.y - c.y)) > 1:
                c.seen.pop(p['at'][0], None)
                c.plan = None
                return
        if v == 'use' and k is None:
            e, d = w.ground_use(c)
        elif v in ('eat', 'drop') and k is None:
            e, d = w.act(c, v, None, f)
        else:
            e, d = w.act(c, v, t, f)
        if e == 'music':
            self.perform(c, f, 'drum')
        elif e == 'drew':
            c.stats['drawings'] += 1
        elif e == 'letter':
            return self.read(c, f, t, d)
        elif e == 'sent':
            self.write(c)
        elif e == 'pretty' and k == 'drawing':
            c.drawings.know([int(ch == '#') for i, ch in enumerate(t.data) if i % 6 < 3], f.name if t.data else None)
        self.finish(c, t, e, d)

    # --- songs and letters -------------------------------------------------
    # songs and letters (letters in bottles did not fit on the C64)
    def perform(self, c, f, how):
        """Make a song and let it be heard. Return how much the friend likes it, None when out of earshot"""
        s = c.songs.make(c.name)
        c.song = [self.world.tick, s, how]
        c.stats['songs'] += 1
        self.world.sounds.append(('song', c.x, c.y, 10))
        if self.sung:
            self.sung({'tick': self.world.tick, 'day': self.world.day, 'who': c.who, 'how': how, 'song': s})
        if f.asleep or self.dist(c, f) > 9:
            return None
        own = f.songs.works[0][1] if f.songs.works else None
        like = f.songs.know(s, c.name)
        for o in c.songs.works:
            if o[1] == s:
                o[0] = min(1, o[0] + .1 * like)
        if own and closeness(s, own) > .86 and f.rng.random() < .3:
            self.post(f if f.rng.random() < .5 else c, voices.STYLE)
        elif like > .75 and c.rng.random() < .3:
            self.post(c, voices.SONG)
        return like

    def sing(self, c, f):
        like = self.perform(c, f, 'voice')
        if like is None:
            return self.finish(c, None, 'sang', {})
        other = f.song and self.world.tick - f.song[0] < 60
        f.need['company'] = max(0, f.need['company'] - .15 * like)
        f.need['wonder'] = max(0, f.need['wonder'] - .1 * like)
        self.finish(c, None, 'duet' if other else 'sang', {'company': -.1 - .2 * like, 'wonder': -.15 * like})

    def write(self, c):
        """Put own words in the bottle. They come back some day, unless somebody else finds them"""
        mine = [p for p in self.posts if p['who'] == c.who and len(p['text']) < 160]
        t = plain(c.rng.choice(mine[-12:])['text']) if mine else 'hello'
        m = {'t': t, 'a': c.name, 'd': self.world.day, 'due': self.world.tick + c.rng.randint(DAY, 5 * DAY), 'song': c.songs.works[0][1] if c.songs.works else None}
        self.world.sea.append(m)
        if self.sent:
            self.sent(m)

    def ashore(self, text, author, song=None):
        """Hand a letter from outside to the sea"""
        text, author = ''.join(ch for ch in text if ch.isprintable())[:140].strip(), ''.join(ch for ch in author if ch.isalnum() or ch in ' .-_')[:24].strip() or 'someone'
        if not text or len(self.world.sea) > 40:
            return False
        song = song if isinstance(song, list) and len(song) == 16 and all(isinstance(n, int) and 0 <= n <= 10 for n in song) else None
        self.world.sea.insert(0, {'t': text, 'a': author, 'd': 0, 'due': 0, 'song': song})
        return True

    def read(self, c, f, t, delta):
        """Read a letter: keep the song, and keep a word for something that has no shared name"""
        m, c.letter = c.letter, None
        if m.get('song'):
            c.songs.know(m['song'], m['a'])
        outside = m['a'] not in (c.name, f.name)
        if outside:
            new = [w for w in re.findall('[a-z]{3,9}', m['t'].lower()) if not c.lex.hear(w)]
            things = [k for k, *_ in c.seen.values() if c.lex.best(k) is None or c.lex.best(k) != f.lex.best(k)]
            if new and things:
                c.lex.words.setdefault(c.rng.choice(things), {})[c.rng.choice(new)] = .8
        c.stats['letters'] += 1
        self.post(c, voices.LETTER if outside else voices.BACK if m['a'] == c.name else voices.FROM_FRIEND, force=True, n=m['d'], t=m['t'].replace('[[', '').replace(']]', ''), a=m['a'])
        self.finish(c, t, 'letter', delta)

    def finish(self, c, t, event, delta):
        """Feel, learn, tell"""
        p, w, f = c.plan, self.world, self.friend(c)
        key = (p['held'] or NONE, p['verb'], p['kind'] or NONE)
        first = event not in c.known
        c.known[event] += 1
        c.stats['acts'] += 1
        before = comfort(p.get('need', c.need))
        n = c.known[event]
        joy = JOY.get(event, 0) / math.sqrt(1 + n / 12)
        delta = dict(delta)
        if event != 'nothing' or joy:
            tried = c.brain.tried.get(key)
            joy += .2 / math.sqrt(1 + (tried[0] if tried else 0))
        if joy:
            delta['wonder'] = delta.get('wonder', 0) - joy
        if 'need' not in p:
            for k, v in delta.items():
                c.need[k] = max(0, min(1, c.need[k] + v))
        reward = 3 * (comfort(c.need) - before) - .01 - .0006 * (w.tick - p['t'])
        c.mood += .1 * (max(-1, min(1, reward * 1.5)) - c.mood)
        s = 0
        if self.learn and p['x']:
            nxt = [c.brain.look(c.need, self.ctx(c), c.held, o[0], o[1]) for o in self.rng.sample(self.options(c), 8)]
            old = c.brain.tried.get(key, [0, 3, 3, 0])[2]
            s = c.brain.experience(p['x'], key, event, delta, reward, nxt)
            self._acc[2] += s
            tr = c.brain.tried[key]
            if tr[0] == 12 and tr[2] < .25 and p['verb'] == 'use' and event != 'nothing':
                self.post(c, voices.LEARNED, x=p['kind'], h=p['held'])
            elif p['kind'] and s > 2.6 and old < .8 and tr[0] > 6 and event != 'nothing':
                self.post(c, voices.SURPRISE, x=p['kind'])
            if not f.asleep and self.dist(c, f) <= 6:
                self.watch_other(f, key, event, delta, reward)
        if c.wish and p['verb'] == 'use' and (p['held'], p['kind']) == tuple(c.wish[:2]):
            c.stats['wishes'] += 1
            c.wish = None
        words = {'x': p['kind'], 'h': p['held']}
        if first and event in voices.FIRST:
            self.post(c, voices.FIRST[event], force=event in BIG, **words)
        elif event in voices.AGAIN and self.rng.random() < .22:
            self.post(c, voices.AGAIN[event], **words)
        self.log.appendleft([w.tick, c.who, p['verb'], p['kind'], p['held'], event, round(s, 2), p['why']])
        c.bubble = [event, w.tick + 6]
        c.plan = None

    def watch_other(self, o, key, event, delta, reward):
        """Learn from what the friend does in sight, value good ideas"""
        held, verb, kind = key
        x = o.brain.look(o.need, self.ctx(o), None if held == NONE else held, verb, None if kind == NONE else kind)
        o.brain.experience(x, key, event, {k: v for k, v in delta.items() if k != 'wonder'}, reward, None, own=False)
        if reward > .1:
            o.brain._value_step(x, reward * .6, None, .03)
        o.stats['watched'] += 1

    def talk(self, c, f):
        """Name a thing. Understanding brings knowledge, misunderstanding brings a new word"""
        need = max(('food', 'warmth', 'wonder'), key=f.need.get)
        want = FOOD if need == 'food' else ('fire',) if need == 'warmth' else ()
        mine = [(i, v) for i, v in c.seen.items()]
        good = [m for m in mine if m[1][0] in want] or [m for m in mine if abs(m[1][1] - c.x) <= 6 and abs(m[1][2] - c.y) <= 6] or mine
        if not good:
            return self.finish(c, f, 'talked', {'company': -.1})
        i, (k, x, y) = self.rng.choice(good)
        word = c.lex.say(k)
        heard = f.lex.hear(word)
        was = f.lex.best(k) == c.lex.best(k)
        ok = heard == k
        c.lex.adapt(k, word, True) if ok else None
        f.lex.adapt(k, word, ok)
        if not ok:
            c.lex.words[k][word] = max(.1, c.lex.words[k][word] - .04)
        f.seen[i] = (k, x, y)
        for a, b in ((c, f), (f, c)):
            a.stats['talks'] += 1
            a.stats['understood'] += ok
        f.need['company'] = max(0, f.need['company'] - .2)
        c.say = [word, k, ok, self.world.tick + 10]
        self.finish(c, f, 'talked', {'company': -.25, 'wonder': -.25} if ok else {'company': -.12, 'wonder': -.05})
        if ok and not was or ok and c.stats['w_' + k] == 0:
            c.stats['w_' + k] += 1
            self.post(self.rng.choice((c, f)), voices.WORD, x=k)
        elif heard and not ok:
            self.post(self.rng.choice((c, f)), voices.MISHEARD, x=k)

    # --- time --------------------------------------------------------------
    # body: needs drift per tick
    def body(self, c):
        """Let needs drift"""
        w, n, f = self.world, c.need, self.friend(c)
        fire = any(t.kind in ('fire', 'cave') and abs(t.x - c.x) <= 2 and abs(t.y - c.y) <= 2 for t in w.things.values()) if w.tick % 4 == 0 else getattr(c, 'by_fire', False)
        c.by_fire = fire
        close = self.dist(c, f) <= 3
        up = {'food': 1 / 1900 * (.45 if c.asleep else 1), 'rest': -1 / 650 if c.asleep else 1 / 2600 * (1.35 - .5 * w.light),
              'warmth': -1 / 90 if fire else (w.cold - .43) / 600 - (1 / 1500 if close and c.asleep else 0),
              'company': (-1 / 900 if close else 1 / 1500 * c.brain.sociable) * (.3 if c.asleep else 1), 'wonder': (1 / 380) * (0 if c.asleep else 1)}
        for k, v in up.items():
            n[k] = max(0, min(1, n[k] + v))
        if n['food'] >= 1 and not c.asleep:
            n['rest'] = min(1, n['rest'] + 1 / 900)

    # sleep: dream (experience replay), wake up, maybe wake with a new wish
    def sleep(self, c):
        w = self.world
        if self.learn:
            m = c.brain.dream(2)
            if m and w.tick % 12 == 0:
                c.dreaming = m[1]
        woke = c.need['rest'] <= .02 and (w.light > .25 or c.need['food'] > .75 or c.plan and w.tick - c.plan['t'] > 1500) or c.need['food'] > .97 and c.need['rest'] < .6
        if woke:
            c.asleep, c.dreaming = False, None
            c.stats['nights'] += w.light < .5
            if self.learn and c.plan and c.plan.get('need', {}).get('rest', 0) > .45:
                wish = self.idea(c)
                if wish:
                    self.post(c, voices.WISH, x=wish[1], h=wish[0])
            if c.plan:
                d = c.need['rest'] - c.plan['need']['rest']
                self.finish(c, None, 'slept', {'rest': d})

    # step: one tick for the world and both creatures
    def step(self):
        """Advance the world and both lives one tick"""
        w = self.world
        w.step({(c.x, c.y) for c in self.two})
        for c in self.two if w.tick % 2 else self.two[::-1]:
            self.body(c)
            if c.asleep:
                self.sleep(c)
                continue
            if w.tick % 3 == c.who:
                self.look(c)
            if c.need['rest'] >= .999 and not (c.plan and c.plan['verb'] == 'sleep'):
                c.plan = {'verb': 'sleep', 'kind': None, 'at': None, 'x': c.brain.look(c.need, self.ctx(c), c.held, 'sleep', None), 'why': 'exhausted', 'held': c.held, 't': w.tick, 'path': None, 'tries': 0}
            if not c.plan:
                if w.tick % 2 == 0:
                    self.decide(c)
            else:
                self.run(c)
            self._acc[0] += comfort(c.need)
            self._acc[1] += 1
        if w.season != self.season:
            self.season = w.season
            for c in self.two:
                self.post(c, voices.SEASON[w.season], force=True)
        if w.tick % DAY == int(DAY * .86):
            c = self.two[w.day % 2]
            self.post(c, voices.EVENING, force=True, n=sum(1 for t in c.brain.tried.values() if t[0] > 5 and t[2] < .5))
        if w.tick % 700 == 350:
            for c in self.two:
                if c.need['company'] > .85 and not c.asleep:
                    self.post(c, voices.LONELY)
        if w.tick % (DAY // 4) == 0:
            a, n, s = self._acc
            acts = sum(c.stats['acts'] for c in self.two) - (self.curve[-1][4] if self.curve else 0)
            self.curve.append([round(w.tick / DAY, 2), round(a / max(n, 1), 3), round(s / max(acts, 1), 3), len(shared(self.two[0].lex, self.two[1].lex)), sum(c.stats['acts'] for c in self.two)])
            self._acc = [0.0, 0, 0.0]

    # --- timeline ----------------------------------------------------------
    def word(self, c, kind):
        """Return own word and meaning as a marked piece of text"""
        if not kind or kind == 'friend':
            return self.friend(c).name if kind else 'nothing'
        if kind in ('sky',):
            return 'the sky'
        return '[[%s|%s]]' % (c.lex.say(kind), kind)

    # post: pick a sentence from voices.py and add it to the timeline
    def post(self, c, bank, force=False, x=None, h=None, n=None, t=None, a=None):
        gap = self.world.tick - c.last_post
        if gap < (40 if force else 200):
            return
        c.last_post = self.world.tick
        recent = {p['raw'] for p in list(self.posts)[-60:]}
        choices = [t for t in bank[c.who] if t not in recent] or (bank[c.who] if force else [])
        if not choices:
            return
        raw = c.rng.choice(choices)
        text = raw.format(x=self.word(c, x), h=self.word(c, h), f=self.friend(c).name, d=self.world.day, n=n, t=t, a=a)
        w = self.world
        r = (5, 3)
        x0, y0 = min(max(c.x - r[0], 0), W - 11), min(max(c.y - r[1], 0), H - 7)
        snap = {'g': [w.ground[y][x0:x0 + 11] for y in range(y0, y0 + 7)], 't': [[t.kind, t.x - x0, t.y - y0, t.data if t.kind in ('drawing', 'lamp') else None] for t in w.things.values() if x0 <= t.x < x0 + 11 and y0 <= t.y < y0 + 7],
                'c': [[o.who, o.x - x0, o.y - y0, o.asleep, o.held, o.flip] for o in self.two if x0 <= o.x < x0 + 11 and y0 <= o.y < y0 + 7], 'l': round(w.light, 2), 'r': w.rain > .1, 's': w.season}
        p = {'id': self.pid, 'who': c.who, 'tick': w.tick, 'day': w.day, 'hour': round(w.hour, 2), 'season': w.season, 'text': text, 'raw': raw, 'snap': snap, 'likes': []}
        self.pid += 1
        f = self.friend(c)
        if c.rng.random() < .25 + .5 * f.bond and not f.asleep:
            p['likes'].append(f.name)
        self.posts.append(p)
        if self.posts_file:
            with open(self.posts_file, 'a') as o:
                o.write(json.dumps(p) + '\n')

    def beliefs(self, c, n=7):
        """Return what is learned about things, best known first"""
        out = []
        for (h, v, k), t in c.brain.tried.items():
            if t[0] > 3 and t[3] < .5 and k != NONE and v not in ('follow', 'take', 'talk'):
                p, _ = c.brain.expect(c.brain.look(c.need, self.ctx(c), None if h == NONE else h, v, k))
                i = max(range(len(p)), key=p.__getitem__)
                out.append([None if h == NONE else h, v, k, EVENTS[i], round(p[i], 2), round(t[0])])
        rank = lambda b: (b[1] == 'use') * .5 + b[4] * .3 + min(b[5], 30) / 60
        best = {}
        for b in sorted(out, key=rank, reverse=True):
            best.setdefault((b[0] if b[1] == 'use' else None, *b[1:4]), b)
        return list(best.values())[:n]

    # --- visitors ----------------------------------------------------------
    def gift(self, kind, x, y):
        """Drop a thing from the sky"""
        if kind not in GIFTS or not (0 <= x < W and 0 <= y < H):
            return False
        t = self.world.add(kind, near=(x, y), on='gs')
        if not t:
            return False
        self.world.sounds.append(('pling', t.x, t.y, 8))
        c = min(self.two, key=lambda c: abs(c.x - t.x) + abs(c.y - t.y))
        c.seen[t.id] = (kind, t.x, t.y)
        c.kinds.add(kind)
        for o in self.two:
            o.need['wonder'] = min(1, o.need['wonder'] + .15)
        self.post(c, voices.SKY, x=kind, force=True)
        return True

    def teach(self, word, x, y):
        """Say a word at the thing nearest to a tile, whoever is awake and near keeps it"""
        near = [t for t in self.world.things.values() if abs(t.x - x) <= 1 and abs(t.y - y) <= 1]
        if not near:
            return None
        t = min(near, key=lambda t: abs(t.x - x) + abs(t.y - y))
        ears = [c for c in self.two if not c.asleep and max(abs(c.x - t.x), abs(c.y - t.y)) <= 12]
        for c in ears:
            c.lex.words.setdefault(t.kind, {})[word] = .8
            c.need['company'] = max(0, c.need['company'] - .1)
        if ears:
            self.post(self.rng.choice(ears), voices.TAUGHT, x=t.kind, force=True)
        return [t.kind, [c.name for c in ears]]

    def like(self, pid):
        for p in self.posts:
            if p['id'] == pid and p['likes'].count('you') < 1:
                p['likes'].append('you')
                c = self.two[p['who']]
                c.need['company'] = max(0, c.need['company'] - .15)
                c.stats['liked'] += 1
                if c.stats['liked'] in (1, 5, 20):
                    self.post(c, voices.LIKED, force=True)
                return True
        return False

    # --- save and load the complete state
    # --- storage -----------------------------------------------------------
    def save(self, path):
        """Write the whole life to one file, replace the old one at once"""
        d = {'seed': self.seed, 'world': self.world.dump(), 'two': [c.dump() for c in self.two], 'pid': self.pid, 'posts': list(self.posts)[-400:], 'curve': self.curve, 'season': self.season}
        tmp = path + '.part'
        with open(tmp, 'w') as f:
            json.dump(d, f)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path, posts_file=None):
        with open(path) as f:
            d = json.load(f)
        s = cls.__new__(cls)
        s.seed, s.rng, s.learn, s.posts_file, s.sent = d['seed'], random.Random(), True, posts_file, None
        s.sung = None
        s.world = World.load(d['world'])
        s.two = [Creature.load(c, random.Random()) for c in d['two']]
        s.posts, s.pid, s.curve, s.season = collections.deque(d['posts'], maxlen=4000), d['pid'], d['curve'], d['season']
        s.log, s._acc = collections.deque(maxlen=60), [0.0, 0, 0.0]
        return s
