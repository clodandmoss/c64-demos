"""A language that nobody designed: both invent words, use them, keep what is understood"""
# The invented language. The C64 version of this is word()/talk() in main.c.
START, MID = 'ptkmnlsbdwv', 'aeiou'


class Lexicon:
    def __init__(self, rng, sounds):
        self.rng, self.sounds = rng, sounds
        self.words = {}            # meaning: {word: strength}

    def invent(self):
        a = [c for c in START if c in self.sounds]
        return ''.join(self.rng.choice(a) + self.rng.choice(MID) for _ in range(self.rng.choice((2, 2, 3))))

    def say(self, meaning):
        """Return the best word for a meaning, invent one when there is none"""
        w = self.words.setdefault(meaning, {})
        if not w:
            taken = {x for m in self.words.values() for x in m}
            while True:
                n = self.invent()
                if n not in taken:
                    break
            w[n] = .5
        return max(w, key=w.get)

    def hear(self, word):
        """Return the meaning this word has for me, or None"""
        best = None
        for m, w in self.words.items():
            if word in w and (best is None or w[word] > best[1]):
                best = (m, w[word])
        return best[0] if best else None

    def adapt(self, meaning, word, ok):
        """Strengthen a word that worked and weaken its rivals, or adopt it weakly"""
        w = self.words.setdefault(meaning, {})
        if ok:
            w[word] = min(1.0, w.get(word, .4) + .15)
            for o in list(w):
                if o != word:
                    w[o] -= .25
                    if w[o] <= 0:
                        del w[o]
            for m, ws in self.words.items():
                if m != meaning and word in ws:
                    ws[word] -= .3
                    if ws[word] <= 0:
                        del ws[word]
        else:
            w.setdefault(word, .35)

    def best(self, meaning):
        w = self.words.get(meaning)
        return max(w, key=w.get) if w else None

    def dump(self):
        return {'sounds': self.sounds, 'words': self.words}

    @classmethod
    def load(cls, d, rng):
        x = cls(rng, d['sounds'])
        x.words = d['words']
        return x


def shared(a, b):
    """Return the meanings both call by the same word"""
    return [m for m in a.words if a.best(m) and a.best(m) == b.best(m)]
