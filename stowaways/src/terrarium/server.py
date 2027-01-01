#!/usr/bin/env python3
# (Not used by the C64 build.) Small web server: runs Life at SPEED ticks per second, serves web/index.html,
# pushes each tick as server-sent events, accepts gifts, words and letters from visitors.
"""Run the island and show it: python3 server.py. HOST, PORT, DATA, SPEED (ticks per second) come from the environment"""
import collections
import json
import os
import re
import signal
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from life import Life
from words import shared
from world import GIFTS

HERE = os.path.dirname(os.path.abspath(__file__))
HOST, PORT = os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', '8750'))
DATA, SPEED = os.environ.get('DATA', os.path.join(HERE, 'data')), float(os.environ.get('SPEED', '2'))
SEA = os.path.join(DATA, 'sea')
STATE, POSTS = os.path.join(DATA, 'state.json'), os.path.join(DATA, 'timeline.jsonl')
lock, tock = threading.RLock(), threading.Condition()
frame, minds, last_visit, stop = '{}', {}, collections.deque(maxlen=30), threading.Event()


def snapshot(s):
    """Return the visible world as one short text"""
    w, t = s.world, s.world.tick
    c = [{'x': o.x, 'y': o.y, 'flip': o.flip, 'asleep': o.asleep, 'held': o.held, 'need': {k: round(v, 3) for k, v in o.need.items()}, 'mood': round(o.mood, 2),
          'bubble': o.bubble[0] if o.bubble and o.bubble[1] > t else None, 'say': o.say if getattr(o, 'say', None) and o.say[3] > t else None, 'dream': o.dreaming, 'song': o.song,
          'plan': [o.plan['verb'], o.plan['kind'], o.plan['held'], o.plan['why']] if o.plan else None, 'wish': o.wish} for o in s.two]
    return json.dumps({'t': t, 'day': w.day, 'hour': round(w.hour, 2), 'season': w.season, 'light': round(w.light, 3), 'rain': round(w.rain, 2), 'cloud': round(w.cloud, 2), 'wind': round(w.wind, 2),
                       'things': [[x.id, x.kind, x.x, x.y, x.data] for x in w.things.values()], 'two': c, 'sounds': w.sounds, 'post': s.pid - 1}, separators=(',', ':'))


def mind(s):
    """Return what both know, think and call things"""
    a, b = s.two
    return {'names': [c.name for c in s.two], 'shared': shared(a.lex, b.lex), 'curve': s.curve[-400:], 'seed': s.seed,
            'two': [{'beliefs': s.beliefs(c), 'words': {m: c.lex.best(m) for m in c.lex.words if c.lex.best(m)}, 'bond': round(c.bond, 2), 'songs': c.songs.works[:3], 'drawings': c.drawings.works[:3], 'steps': c.brain.steps, 'surprise': round(c.brain.surprise, 2),
                     'tried': len(c.brain.tried), 'known': len(c.known), 'stats': {k: v for k, v in c.stats.items() if not k.startswith('w_')}} for c in s.two]}


def sea_out(m):
    """Leave a letter where tide.py can find it. Nothing leaves this machine from here"""
    with open(os.path.join(SEA, 'out', '%d.json' % time.time_ns()), 'w') as f:
        json.dump({k: m[k] for k in ('t', 'a', 'd', 'song')}, f)


def sung(m):
    """Keep every song they ever sing"""
    with open(os.path.join(DATA, 'songs.jsonl'), 'a') as f:
        f.write(json.dumps(m) + '\n')


def sea_in(s):
    """Take letters that arrived from outside, one per look, rename them when read"""
    box = os.path.join(SEA, 'in')
    for n in sorted(os.listdir(box))[:200]:
        if n.endswith('.json'):
            p = os.path.join(box, n)
            try:
                if os.path.getsize(p) < 4000:
                    with open(p) as f:
                        m = json.load(f)
                    s.ashore(str(m['t']), str(m['a']), m.get('song'))
            except (ValueError, KeyError, TypeError, OSError) as e:
                print(time.strftime('%F %T'), 'letter', n, 'is unreadable:', type(e).__name__, flush=True)
            os.replace(p, p[:-5] + '.read')
            return


def live(s):
    """Tick, save, survive"""
    global frame, minds
    due, saved, errors = time.monotonic(), time.monotonic(), 0
    while not stop.is_set():
        try:
            with lock:
                s.step()
                if s.world.tick % 60 == 0:
                    sea_in(s)
                f = snapshot(s)
                if s.world.tick % 12 == 0 or not minds:
                    minds = mind(s)
                if time.monotonic() - saved > 120:
                    s.save(STATE)
                    saved = time.monotonic()
            with tock:
                frame = f
                tock.notify_all()
        except Exception:
            errors += 1
            print(time.strftime('%F %T'), 'ERROR', traceback.format_exc(), file=sys.stderr, flush=True)
            if errors > 50:
                os._exit(1)
        due = max(due + 1 / SPEED, time.monotonic() - 1)
        stop.wait(max(0, due - time.monotonic()))
    with lock:
        s.save(STATE)


class Page(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    life = None

    def log_message(self, *a):
        pass

    def reply(self, code, body, kind='application/json'):
        body = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        for k, v in (('Content-Type', kind + '; charset=utf-8'), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'),
                     ('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; img-src 'self' data:")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, _, q = self.path.partition('?')
        if path == '/':
            with open(os.path.join(HERE, 'web', 'index.html'), 'rb') as f:
                return self.reply(200, f.read(), 'text/html')
        if path == '/world':
            with lock:
                return self.reply(200, {'ground': self.life.world.ground, 'gifts': GIFTS})
        if path == '/mind':
            return self.reply(200, minds)
        if path == '/posts':
            m = re.fullmatch(r'before=(\d{1,9})', q)
            before = int(m[1]) if m else 1 << 30
            with lock:
                return self.reply(200, [p for p in self.life.posts if p['id'] < before][-40:][::-1])
        if path == '/health':
            return self.reply(200, {'tick': self.life.world.tick})
        if path == '/live':
            return self.stream()
        self.reply(404, {'error': 'not here'})

    def stream(self):
        """Send every tick as a server-sent event"""
        self.send_response(200)
        for k, v in (('Content-Type', 'text/event-stream'), ('Cache-Control', 'no-store'), ('X-Accel-Buffering', 'no'), ('Connection', 'close')):
            self.send_header(k, v)
        self.end_headers()
        self.close_connection = True
        try:
            while not stop.is_set():
                with tock:
                    tock.wait(5)
                    f = frame
                self.wfile.write(('data: %s\n\n' % f).encode())
                self.wfile.flush()
        except OSError:
            pass

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        if self.headers.get('X-Island') != '1' or n > 1000:
            self.close_connection = True
            return self.reply(400, {'error': 'no'})
        try:
            d = json.loads(self.rfile.read(n) or b'{}')
            now = time.monotonic()
            with lock:
                if self.path == '/like':
                    return self.reply(200, {'ok': self.life.like(int(d['id']))})
                if last_visit and now - last_visit[-1] < 4:
                    return self.reply(429, {'error': 'one thing at a time'})
                if self.path == '/letter':
                    t = str(d['text'])
                    last_visit.append(now)
                    return self.reply(200, {'ok': self.life.ashore(t, str(d.get('name', '')))})
                x, y = int(d['x']), int(d['y'])
                if self.path == '/gift':
                    kind = str(d['kind'])
                    last_visit.append(now)
                    return self.reply(200, {'ok': self.life.gift(kind, x, y)})
                if self.path == '/say':
                    w = str(d['word']).lower()
                    if not re.fullmatch('[a-z]{2,10}', w):
                        return self.reply(400, {'error': 'a word has 2 to 10 letters'})
                    last_visit.append(now)
                    return self.reply(200, {'heard': self.life.teach(w, x, y)})
            self.reply(404, {'error': 'not here'})
        except (KeyError, ValueError, TypeError):
            self.reply(400, {'error': 'no'})


if __name__ == '__main__':
    for d in ('in', 'out'):
        os.makedirs(os.path.join(SEA, d), exist_ok=True)
    Page.life = Life.load(STATE, POSTS) if os.path.exists(STATE) else Life(int(os.environ['SEED']) if 'SEED' in os.environ else None, posts_file=POSTS)
    Page.life.sent, Page.life.sung = sea_out, sung
    http = ThreadingHTTPServer((HOST, PORT), Page)
    http.daemon_threads = True
    signal.signal(signal.SIGTERM, lambda *a: stop.set())
    signal.signal(signal.SIGINT, lambda *a: stop.set())
    threading.Thread(target=http.serve_forever, daemon=True).start()
    print(time.strftime('%F %T'), 'island %d on http://%s:%d' % (Page.life.seed, HOST, PORT), flush=True)
    live(Page.life)
    print(time.strftime('%F %T'), 'saved, asleep', flush=True)
