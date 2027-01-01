#!/usr/bin/env python3
# (Not used by the C64 build.) The only part that would talk to other machines; off unless enabled.
"""The tide: the only part that talks to other machines. Everything is off until its variable is set.

TIDE_PEER=http://host:8750      carry letters to another island
TIDE_WIKI=https://en.wikipedia.org   bring a letter with a random article now and again
TIDE_MASTODON=https://server + TIDE_TOKEN_FILE=path   post what they say, at most TIDE_PER_DAY (3) a day
TIDE_GO=1                       without it: show what would be sent, send nothing

tide.py once, or tide.py loop"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('DATA', os.path.join(HERE, 'data'))
SEA, MARK = os.path.join(DATA, 'sea'), os.path.join(DATA, 'tide.json')
GO = os.environ.get('TIDE_GO') == '1'
AGENT = {'User-Agent': 'terrarium-tide/1.0'}


def say(*a):
    print(time.strftime('%F %T'), *a, flush=True)


def load():
    try:
        with open(MARK) as f:
            return json.load(f)
    except FileNotFoundError:
        return {'post': 0, 'sent': [], 'wiki': 0}


def keep(m):
    with open(MARK + '.part', 'w') as f:
        json.dump(m, f)
    os.replace(MARK + '.part', MARK)


def ask(url, data=None, head=None):
    with urllib.request.urlopen(urllib.request.Request(url, data, {**AGENT, **(head or {})}), timeout=15) as r:
        return json.loads(r.read(200000))


def peer(base):
    """Carry the letters of today to the other island, rename what is delivered"""
    box = os.path.join(SEA, 'out')
    for n in sorted(x for x in os.listdir(box) if x.endswith('.json'))[:5]:
        p = os.path.join(box, n)
        with open(p) as f:
            m = json.load(f)
        if not GO:
            say('would carry to', base, ':', m['t'])
            continue
        r = ask(base + '/letter', json.dumps({'text': m['t'], 'name': m['a']}).encode(), {'X-Island': '1', 'Content-Type': 'application/json'})
        if r.get('ok'):
            os.replace(p, p[:-5] + '.gone')
            say('carried', n)
        time.sleep(5 if 'loop' in sys.argv else 0)


def wiki(base, m):
    """Bring the first sentence of a random article, every six hours"""
    if time.time() - m['wiki'] < 6 * 3600:
        return
    if not GO:
        return say('would ask', base, 'for a random article')
    a = ask(base + '/api/rest_v1/page/random/summary')
    first = re.split(r'(?<=[a-z)]\.)\s', a.get('extract', ''))[0][:140]
    with open(os.path.join(SEA, 'in', 'wiki-%d.json' % time.time_ns()), 'w') as f:
        json.dump({'t': first, 'a': a.get('title', 'someone')[:24]}, f)
    m['wiki'] = time.time()
    say('brought', a.get('title'))


def mastodon(base, m):
    """Post the liked things they say, marked as automatic, few a day"""
    with open(os.path.join(DATA, 'timeline.jsonl')) as f:
        new = [p for p in map(json.loads, f) if p['id'] > m['post']]
    m['sent'] = [t for t in m['sent'] if time.time() - t < 86400]
    good = [p for p in new if p['likes'] and len(p['text']) > 25]
    if not good or len(m['sent']) >= int(os.environ.get('TIDE_PER_DAY', '3')) or (m['sent'] and time.time() - m['sent'][-1] < 3 * 3600):
        return
    p = good[-1]
    text = '%s: %s\n\n(island day %d, %s. A simulated creature, posts by itself. #terrarium)' % (('Clod', 'Moss')[p['who']], re.sub(r'\[\[(\w+)\|(\w+)\]\]', r'\1 (\2)', p['text']), p['day'], p['season'])
    if not GO:
        return say('would post:', text.replace('\n', ' '))
    with open(os.environ['TIDE_TOKEN_FILE']) as f:
        token = f.read().strip()
    ask(base + '/api/v1/statuses', urllib.parse.urlencode({'status': text, 'visibility': 'unlisted'}).encode(), {'Authorization': 'Bearer ' + token, 'Idempotency-Key': 'terrarium-%d' % p['id']})
    m['post'] = p['id']
    m['sent'].append(time.time())
    say('posted', p['id'])


def turn():
    m, e = load(), os.environ
    jobs = [(k, f) for k, f in (('TIDE_PEER', lambda u: peer(u)), ('TIDE_WIKI', lambda u: wiki(u, m)), ('TIDE_MASTODON', lambda u: mastodon(u, m))) if e.get(k)]
    if not jobs:
        say('nothing switched on')
    for k, f in jobs:
        try:
            f(e[k].rstrip('/'))
        except Exception as x:
            say(k, 'ERROR', type(x).__name__, x)
        keep(m)
    return bool(jobs)


if __name__ == '__main__':
    while turn() and 'loop' in sys.argv:
        time.sleep(600)
