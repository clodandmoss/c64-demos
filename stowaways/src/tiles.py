"""Tiles of the web page as 8 x 8 one colour characters, creatures as sprites. build/tiles.png"""
# Takes the pixel art strings out of the web page (terrarium/web/index.html), turns them into 1 bit
# 8x8 characters and 24x21 sprites. Imported by export.py. Run alone it draws build/tiles.png as a check.
import re, numpy as np
from PIL import Image
src = open('terrarium/web/index.html').read()
S = {m[1]: re.findall(r"'([^']*)'", m[2]) for m in re.finditer(r"^(\w+):\[('.*?')\]", src, re.M)}
# which letters of the source art become 'off' (background) pixels per picture
DARK = {'bush': 'G', 'berrybush': 'G', 'berry': 'wR', 'nut': 'cC', 'kernel': 'c', 'stone': 'hS', 'flower': 'y', 'mushroom': 'w', 'shell': 'c', 'clay': 'C', 'pot': 'C', 'berrypot': 'C', 'waterpot': 'C', 'jam': 'C', 'fish': 'K',
        'grilledfish': 'K', 'melonplant': 'G', 'melon': 'G', 'bell': 'FK', 'drum': 'C', 'mirror': 'a', 'ball': 'w', 'lamp': '', 'book': 'we', 'cube': 'h', 'bottle': 'w', 'frog': 'KG', 'butterfly': 'K', 'cave': 'KS'}
# 1 bit image of a picture: a pixel is on when it is neither '.' nor in the dark set
def bits(n): return [[0 if c == '.' or c in DARK.get(n, 'K') else 1 for c in row] for row in S[n]]
# pictures drawn by hand for the C64 (where the web art did not work in one colour)
HAND = {
 'tree': ['########', '#####.##', '########', '##.#####', '.######.', '...##...', '...##...', '..####..'], 'canopy': ['........', '........', '........', '..###...', '.#####..', '.######.', '######.#', '########'],
 'frog': ['........', '.##..##.', '.##..##.', '.######.', '########', '#.####.#', '##.##.##', '........'], 'cave': ['..####..', '.######.', '########', '###..###', '##....##', '##....##', '##....##', '........'],
 'berrybush': ['........', '..####..', '.##.###.', '######.#', '#.######', '####.###', '######.#', '.######.'],
 'fire': ['...#....', '...##...', '..###.#.', '.####.#.', '.##.###.', '.#...##.', '#.####.#', '.#....#.'], 'fire2': ['....#...', '..#.#...', '..####..', '.#.###..', '.###.##.', '.##..#..', '#.####.#', '.#....#.'],
 'grass': ['........', '........', '........', '........', '........', '........', '........', '........'], 'tuft': ['........', '........', '.#......', '.#.#....', '........', '......#.', '....#.#.', '........'],
 'tuft2': ['........', '......#.', '....#.#.', '........', '.#......', '.#.#....', '........', '........'], 'sand': ['........', '..#.....', '........', '......#.', '........', '.#......', '........', '....#...'],
 'wave': ['........', '.##.....', '#..##...', '........', '........', '.....##.', '...##..#', '........'], 'heart': ['........', '.##.##..', '#######.', '#######.', '.#####..', '..###...', '...#....', '........'],
 'note': ['...###..', '...#..#.', '...#....', '...#....', '.###....', '####....', '.##.....', '........'], 'what': ['..####..', '.##..##.', '....##..', '...##...', '...##...', '........', '...##...', '........'],
 'drawing': ['........', '.#.##.#.', '..####..', '.##..##.', '.#.##.#.', '..#..#..', '.#....#.', '........']}
def hand(n): return [[int(c == '#') for c in r] for r in HAND[n]]
def tile(n): return hand(n) if n in HAND else bits(n)
# all kinds of things, same order as the PC world (export.py asserts this)
KIND = ['bush','berrybush','berry','tree','nut','kernel','stick','stone','flower','mushroom','shell','clay','water','fire','pot','jam','berrypot','waterpot','fish','grilledfish','seed','sprout','melonplant','melon','bell','drum','mirror','ball','lamp','book','cube','frog','butterfly','drawing','friend','cave','sky','none','bottle']
COL = dict(bush=13, berrybush=10, berry=2, tree=0, nut=9, kernel=7, stick=9, stone=15, flower=4, mushroom=2, shell=1, clay=8, fire=7, pot=8, jam=2, berrypot=10, waterpot=3, fish=15, grilledfish=8, seed=7, sprout=13, melonplant=13, melon=7, bell=7, drum=2, mirror=3, ball=10, lamp=1, book=4, cube=3, frog=13, butterfly=7, drawing=9, cave=11, bottle=1)
LET = 'abdeiklmnoprstuvw'
font = open('font.bin', 'rb').read()
# ORDER = character numbers. At most 64 in total: extended colour mode only has 64 character codes.
ORDER = ['grass','tuft','tuft2','sand','wave','canopy','fire2','heart','note','what'] + [k for k in KIND if k not in ('water','friend','sky','none')]
TILE = {n: i for i, n in enumerate(ORDER)}
chars = [bytes(int(''.join(map(str, r)), 2) for r in tile(n)) for n in ORDER] + [font[(ord(c)-32)*8:(ord(c)-32)*8+8] for c in LET]
assert len(chars) <= 64, len(chars)
# convert a picture to a 63 byte sprite (+1 pad byte = 64 byte sprite slot), placed 6 px from the edges
def sprite(n, keys, flip=0):
    a = np.zeros((21, 24), np.uint8)
    for j, r in enumerate(S[n]):
        for i, c in enumerate(r[::-1] if flip else r):
            if c != '.' and (c in keys): a[j+6, i+6] = 1
    return np.packbits(a, 1).tobytes()+b'\0'
# 18 sprites: Clod (frame a, frame b, asleep) x (body, dark parts), then Moss facing both directions
SPR = []                                    # body and dark parts per pose: clod a b sleep, moss a b sleep a' b' sleep'
for n in ('clod', 'clod2', 'clodz'): SPR += [sprite(n, 'oOK'), sprite(n, 'K')]
for f in (0, 1):
    for n in ('moss', 'moss2', 'mossz'): SPR += [sprite(n, 'mMKp', f), sprite(n, 'K', f)]
# a tile centred in the top of a sprite: used for held things and feelings above a head
def thing(n):
    a = np.zeros((21, 24), np.uint8); a[:8, 8:16] = np.array(tile(n)); return np.packbits(a, 1).tobytes()+b'\0'
if __name__ == '__main__':
    print(len(ORDER), 'tiles', len(chars), 'chars', len(SPR), 'sprites')
    PAL = [(0,0,0),(255,255,255),(0x81,0x33,0x38),(0x75,0xce,0xc8),(0x8e,0x3c,0x97),(0x56,0xac,0x4d),(0x2e,0x2c,0x9b),(0xed,0xf1,0x71),(0x8e,0x50,0x29),(0x55,0x38,0),(0xc4,0x6c,0x71),(0x4a,0x4a,0x4a),(0x7b,0x7b,0x7b),(0xa9,0xff,0x9f),(0x70,0x6d,0xeb),(0xb2,0xb2,0xb2)]
    w = Image.new('RGB', (16*10, 4*10)); 
    for i, n in enumerate(ORDER):
        t = tile(n)
        for y in range(8):
            for x in range(8): w.putpixel((i%16*10+x+1, i//16*10+y+1), PAL[COL.get(n, 0)] if t[y][x] else PAL[5])
    for k in range(12):
        s = np.unpackbits(np.frombuffer(SPR[k][:63], np.uint8)).reshape(21, 24)
        for y in range(4, 16):
            for x in range(6, 18):
                if s[y, x]: w.putpixel((min(159, k*13+x-6), 28+y-4 if y-4 < 12 else 39), PAL[8 if k < 6 else 15] if k%2 == 0 else (0, 0, 0))
    w.resize((160*8, 40*8), 0).save('build/tiles.png')
