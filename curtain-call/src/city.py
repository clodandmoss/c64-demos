# ============================================================================
# city.py : builds the city. Own 8x8 characters (drawn as ascii art), a 14 row
# map with houses, 192 window positions and 48 star positions, plus the sky
# sprites. Writes build/chars.bin, build/map.inc, build/sprites.bin.
# ============================================================================
"""The city: 14 rows of 40 characters (extended colour mode), 192 windows = hidden layer, 48 stars = second layer. build/chars.bin sprites.bin map.inc. From Small Hours, with a clock that goes on to eight"""
import numpy as np
rng = np.random.default_rng(12); f = np.fromfile('font.bin', 'u1').reshape(96, 8); ch = np.zeros((256, 8), 'u1')  # fixed seed; ch = the 2 KB character set
def G(s): return [int(r.replace('.', '0').replace('#', '1').ljust(8, '0'), 2) for r in (s.split()+['........']*8)[:8]]  # "#." rows -> 8 bytes
C = {}
def add(n, s): C[n] = len(C); ch[C[n]] = G(s)
# glyphs: sky, solid, 3 stars, 3 window styles, antenna, chimney, roof slopes,
# roof edge, water tank, church spire, lamp, kerb, church door
add('sky', ''); add('full', '######## '*8)
add('s1', '........ ........ ........ ...#.... ........'); add('s2', '........ ........ ...##... ...##... ........'); add('s3', '........ ...#.... ...#.... .#####.. ...#.... ...#....')
add('w0', '........ .######. .######. .######. .######. .######. ........ ........'); add('w1', '........ ..####.. ..####.. ..####.. ..####.. ..####.. ..####.. ........'); add('w2', '........ .##.##.. .##.##.. .##.##.. ........ .##.##.. .##.##.. ........')
add('ant', '...#.... ...#.... ..###... ...#.... ...#.... ...#.... ..###... .#####..'); add('chi', '........ ........ .####... .####... ..##.... ..##.... ..##.... ..##....')
add('rl', '.......# ......## .....### ....#### ...##### ..###### .####### ########'); add('rr', '#....... ##...... ###..... ####.... #####... ######.. #######. ########')
add('par', '........ ........ ........ ........ ........ #.#.#.#. ######## ########'); add('tank', '..####.. .######. .######. .######. .######. ..#..#.. ..#..#.. .######.')
add('sp1', '...#.... ..###... ...#.... ...#.... ..###... ..###... .#####.. .#####..'); add('sp2', '.#####.. .#####.. #######. #######. ######## ######## ######## ########')
add('lamp', '..###... .#...... .#...... .#...... .#...... .#...... .#...... ###.....'); add('kerb', '######## ........ ........ ##..##.. ........ ........ ........ ........')
add('arch', '........ ...##... ..####.. ..####.. ..####.. ..####.. ..####.. ..####..')
assert len(C) <= 64                     # ECM allows only 64 glyphs
W, H = 40, 14; m = np.zeros((H, W), int); col = np.zeros((H, W), int); BG1, BG2 = 64, 128  # BG1 = code +64 (black, $d022), BG2 = +128 (grey, $d023)
# the houses
# x, width, first row, layer, roof
T = [(0, 4, 8, 1, 'par'), (4, 3, 5, 2, 'ant'), (7, 5, 7, 1, 'tank'), (12, 3, 9, 1, 'rlr'), (15, 3, 6, 2, 'par'), (18, 3, 6, 3, 'church'), (21, 4, 8, 1, 'chi'), (25, 3, 4, 2, 'ant'), (28, 4, 7, 1, 'par'), (32, 3, 5, 2, 'tank'), (35, 5, 8, 1, 'chi')]
# fill the map, collect window positions; church gets spire and door
win = []
for x, w, top, la, roof in T:
    bg = BG2 if la == 2 else BG1; rc = 11 if la == 2 else 0
    m[top:13, x:x+w] = bg
    if roof == 'church':
        m[top-1, x+1] = C['sp2']; m[top-2, x+1] = C['sp1']; m[top-1, x] = C['rl']; m[top-1, x+2] = C['rr']; m[11, x+1] = m[12, x+1] = BG1+C['arch']; col[11:13, x+1] = 9; m[10, x+1] = BG1+C['w1']; win += [(10, x+1)]; continue
    k = C[('w0', 'w1', 'w2')[x % 3]]
    for r in range(top, 13):
        for q in range(x, x+w): m[r, q] = bg+k; win.append((r, q))
    if roof == 'rlr': m[top-1, x] = C['rl']; m[top-1, x+1] = C['full']; m[top-1, x+2] = C['rr']
    elif roof == 'par': m[top-1, x:x+w] = C['par']
    else: m[top-1, x+(w > 3)] = C[roof]
    col[top-1, x:x+w] = rc
print('window places', len(win))
# keep 192 windows: drop some at random; unused window cells become plain wall
win = [w for w in win if w[0] < 12 or m[w] >= 128 and w[1] % 3 == 1]                                          # street level: walls, a few late shops
extra = len(win)-192; assert extra >= 0, extra
for i in rng.permutation(len(win))[:extra]: win[i] = None
win = [w for w in win if w]
for r, q in np.argwhere(m >= 64):
    if (r, q) not in win and m[r, q] & 63 != C['arch']: m[r, q] &= 192
m[13] = C['kerb']; col[13] = 11         # kerb row and street lamps
for x in (3, 11, 24, 35): m[12, x] = (m[12, x] & 192)+C['lamp']; col[12, x] = 15; assert (12, x) not in win
# 48 stars in the upper 6 rows, none touching
sky = [(r, q) for r in range(0, 6) for q in range(W) if m[r, q] == 0 and not (28 <= q < 38 and r < 5 and False)]
rng.shuffle(sky); stars = []
for r, q in sky:
    if len(stars) < 48 and all(abs(r-a)+abs(q-b) > 1 for a, b in stars): stars.append((r, q))
assert len(stars) == 48; win.sort(key=lambda w: (w[1]//4, w[0], w[1]))  # windows in counting order (4 column groups)
for r, q in win: col[r, q] = 11 if m[r, q] < 128 else 0  # window colour at start: dark
ch[160:256] = f; ch.tofile('build/chars.bin')  # font in characters 160-255, write the set
# map.inc: C_ constants, city, citycol, window and star screen offsets
t = lambda n, v: ''.join((n if i == 0 else '')+'\t.byte '+','.join(str(int(x) & 255) for x in v[i:i+40])+'\n' for i in range(0, len(v), 40))
o = ''.join('C_%s = %d\n' % c for c in C.items())+t('city', list(m.reshape(-1)))+t('citycol', list(col.reshape(-1)))
for n, L in (('win', win), ('star', stars)): o += t(n+'l', [(r*40+q) & 255 for r, q in L])+t(n+'h', [(r*40+q) >> 8 for r, q in L])
open('build/map.inc', 'w').write(o)
# sprites: moon (disc with craters), clock 01-08, cat, cat, eyes, shooting star
# sprites
def disc(r, cut=None):                  # filled circle on 24x21
    y, x = np.mgrid[0:21, 0:24]; d = (x-11.5)**2+(y-10)**2 <= r*r
    if cut is not None: d &= ~cut(x, y)
    return d
S = []
S.append(disc(9.6, lambda x, y: ((x-8)**2+(y-7)**2 < 5) | ((x-15)**2+(y-12)**2 < 7) | ((x-9)**2+(y-14)**2 < 2.5) | ((x-14)**2+(y-5)**2 < 1.5)))      # moon
import math
for h in range(1, 9):                                                                                                                                  # clock, hour hand
    a = h*math.pi/6
    def hands(x, y, a=a):               # two hands and twelve dots cut out of the disc
        o = np.zeros(x.shape, bool)
        for ang, le in ((a, 4.6), (0, 7)):
            for k in np.arange(0, le, .25): o |= (abs(x-11.5-k*math.sin(ang)) < .8) & (abs(y-10+k*math.cos(ang)) < .6)
        for q in range(12): o |= (abs(x-11.5-8.2*math.sin(q*math.pi/6)) < .6) & (abs(y-10+8.2*math.cos(q*math.pi/6)) < .6)
        return o
    S.append(disc(9.4, hands))
def art(s): return np.array([[c == '#' for c in r.ljust(24, '.')] for r in (s.split()+['.'*24]*21)[:21]])
CAT = """......#...#.............
......##.##.............
......#####.............
.....#######............
.....#######............
.....#######............
......#####.............
.....#######............
.....########...........
....##########..........
....##########..........
....###########.........
....###########.........
....###########.........
.....##########%........
.....#########.%........
.....##.##.###%%........"""
A = CAT.replace('%', '#').split(); B = CAT.replace('%', '.').split(); B[13] = '....############........'; B[12] = '....###########.#.......'; B[11] = '....###########.#.......'; B[10] = '....##########..#.......'; B[9] = '....##########.#........'  # two tail positions
S.append(art('\n'.join(A))); S.append(art('\n'.join(B))); S.append(art('\n'.join(['.']*4+['......#...#.....'])))                                  # cat, tail up, eyes
S.append(art('\n'.join(['#', '.##', '...###', '......####', '..........###'])))                                                                      # shooting star
b = b''.join(np.packbits(s, 1).tobytes()+b'\0' for s in S); open('build/sprites.bin', 'wb').write(b); print('characters', len(C), 'sprites', len(S))  # 63 bytes + 1 pad per sprite
