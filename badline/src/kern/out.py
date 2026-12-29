"""out.py OUT: scenes of 8 x 13 sprites for the part without borders. Cells that look the same are stored once"""
# Part 4 graphics. Draws all "scenes" (big letters, skulls, patterns), cuts them into 48x21 sprite
# cells, stores each different cell once, and writes out.inc (tables) plus out_lo/mi/hi.bin (sprites).
import sys
from PIL import Image, ImageDraw
d = sys.argv[1]; font = open(d+'/chargen', 'rb').read(); W, H = 384, 273
# sprite block numbers usable in bank 3 ($c000-$ffbf), skipping the two screen pointer pages
BLOCKS = [i for i in range(64) if i not in (15, 63)]+list(range(128, 255))     # $c000-$cfff without the two pointer blocks, $e000-$ffbf
cell = {}; scenes = []
# one cell: 24 bits wide, every second pixel (X expansion doubles them again)
def tile(im):                                           # picture 48 x 21, two dots a bit
    p = im.load(); return bytes(sum((p[(c*8+b)*2, y] > 0) << (7-b) for b in range(8)) for y in range(21) for c in range(3))
def num(k): return cell.setdefault(k, len(cell))
# the empty and the full cell
E, F = num(bytes(63)), num(b'\xff'*63)
def cut(im): return [[num(tile(im.crop((c*48, r*21, c*48+48, r*21+21)))) for c in range(8)] for r in range(im.height//21)]
def new(h=H): im = Image.new('L', (W, h)); return im, ImageDraw.Draw(im)
# the big letters are made of bars with cut corners (and polygons for N M K V)
# letters: 96 x 84, bars 24 wide and 18 high
T, M, B, L1, L2, R1, R2, C = (0, 0, 87, 17), (0, 30, 87, 47), (0, 60, 87, 77), (0, 0, 23, 38), (0, 38, 23, 77), (64, 0, 87, 38), (64, 38, 87, 77), (32, 0, 55, 77)
tl, tr, bl, br = [(0, 0), (16, 0), (0, 16)], [(87, 0), (71, 0), (87, 16)], [(0, 77), (16, 77), (0, 61)], [(87, 77), (71, 77), (87, 61)]
mr = [(87, 28), (87, 50), (76, 39)]
G = {'A': ([L1, L2, R1, R2, T, M], [tl, tr]), 'B': ([L1, L2, R1, R2, T, M, B], [tr, br, mr]), 'C': ([T, B, L1, L2], [tl, bl]), 'D': ([T, B, L1, L2, R1, R2], [tr, br]), 'E': ([T, M, B, L1, L2], []),
 'F': ([T, M, L1, L2], []), 'G': ([T, B, L1, L2, R2, (44, 30, 87, 47)], [tl, bl]), 'H': ([L1, L2, R1, R2, M], []), 'I': ([C], []), 'L': ([L1, L2, B], []), 'O': ([T, B, L1, L2, R1, R2], [tl, tr, bl, br]), 'P': ([L1, L2, T, M, R1], [tr]),
 'R': ([L1, L2, T, M, R1, R2], [tr, mr]), 'S': ([T, L1, M, R2, B], [tl, br]), 'T': ([T, C], []), 'U': ([L1, L2, R1, R2, B], [bl, br]), 'Y': ([L1, R1, M, (32, 38, 55, 77)], []), '8': ([T, B, M, L1, L2, R1, R2], [tl, tr, bl, br, mr]), '5': ([T, L1, M, R2, B], [br]), '0': ([T, B, L1, L2, R1, R2], [tl, tr, bl, br])}
P = {'N': [[(0, 0), (28, 0), (87, 77), (59, 77)]], 'M': [[(0, 0), (22, 0), (43, 30), (65, 0), (87, 0), (87, 18), (54, 60), (33, 60), (0, 18)]], 'K': [[(20, 39), (58, 0), (87, 0), (50, 39), (87, 77), (58, 77)]], 'V': [[(0, 0), (26, 0), (43, 52), (61, 0), (87, 0), (58, 77), (29, 77)]]}
for k, s in (('N', [L1, L2, R1, R2]), ('M', [L1, L2, R1, R2]), ('K', [L1, L2]), ('V', [])): G[k] = (s, [])
def letter(g, x, y, c):
    s, cuts = G[c]
    for a in s: g.rectangle((x+a[0], y+a[1], x+a[2], y+a[3]), 255)
    for p in P.get(c, []): g.polygon([(x+a, y+b) for a, b in p], 255)
    for p in cuts: g.polygon([(x+a, y+b) for a, b in p], 0)
# message lines at the bottom of each scene, from the character ROM
MSG = ['', '312 LINES. 63 CYCLES.   ALL OF THEM ARE MINE NOW', 'BADLINE. ONE FILE. 8580.CODE MUSIC ART BY CLAUDE', 'YOU HAVE ALWAYS BEEN IN THE FRAME. LOOK OUTSIDE.', 'THE WALL IS ONE COMPARE.WE WERE NOT THERE FOR IT']
msg = []
for m in MSG:
    im, g = new(21)
    for i, ch in enumerate(m):
        k = ord(ch)-64 if 'A' <= ch <= 'Z' else ord(ch)
        for r in range(8):
            for b in range(8):
                if font[k*8+r] >> (7-b) & 1: x = (i % 24*8+b)*2; g.rectangle((x, 1+i//24*9+r, x+1, 1+i//24*9+r), 255)
    msg.append(cut(im)[0])
# words(): up to 3 lines of 4 big letters
def words(*w):
    im, g = new(252)
    for l, s in enumerate(w):
        for i, c in enumerate(s):
            if c != ' ': letter(g, (4-len(s))*48+i*96+4, l*84, c)
    return cut(im)
# the skull, with a jaw that can open
# scene = name, 12 rows x 8 cells + message row, 3 line colours, bar style, shutter kind, message
def add(name, rows, col, bars, shut, m=0, cm=3): scenes.append((name, sum(rows[:12], [])+msg[m], col, bars, shut, cm))
def skull(open_):
    im, g = new(252); cx = 192
    for r in range(1, 9): g.rectangle((0, r*21+9, 383, r*21+11), 255)
    g.ellipse((74, -2, 310, 184), 0); g.ellipse((82, 4, 302, 176), 255); g.polygon([(98, 118), (286, 118), (262, 188), (122, 188)], 255)
    for s in (-1, 1):
        g.ellipse((cx+s*46-32, 78, cx+s*46+32, 132), 0); g.polygon([(cx+s*86, 66), (cx+s*10, 94), (cx+s*12, 66)], 255)
        g.ellipse((cx+s*44-10, 98, cx+s*44+10, 115), 255); g.rectangle((cx+s*46-32, 106, cx+s*46+32, 107), 255)
    g.polygon([(cx, 126), (cx-18, 156), (cx+18, 156)], 0); g.rectangle((cx-2, 126, cx+1, 156), 255)
    g.polygon([(122, 189), (262, 189), (262, 208), (240, 225), (144, 225), (122, 208)], 255)
    for k in range(-3, 4): g.rectangle((cx+k*20-2, 167, cx+k*20+1, 212), 0)
    g.rectangle((122, 186, 262, 190), 0)
    for a, b in ((-40, 16), (-14, 8), (-62, 34)): g.line((cx+a, b, cx+a+26, b+24), 0, 5); g.line((cx+a+26, b+24, cx+a+14, b+38), 0, 4)
    t = cut(im)
    if open_:                                           # the jaw hangs one row lower: the same cells
        im, g = new(21); g.rectangle((122, 0, 133, 20), 255); g.rectangle((250, 0, 261, 20), 255); t[9:12] = [cut(im)[0], t[9], t[10]]
    return t
def rings(n): return [[F if min(min(r, 11-r)*2//3, min(c, 7-c)) == n else E for c in range(8)] for r in range(12)]
im, g = new(21); [g.polygon([(x, 0), (x+47, 0), (x, 20)], 255) for x in range(0, 384, 96)]; [g.polygon([(x+95, 0), (x+95, 20), (x+48, 20)], 255) for x in range(0, 384, 96)]; D = cut(im)[0]
SH = dict(black=0, blink=23, open=46, comb=69)
add('no', words('NO'), (3, 3, 3), 1, 'blink', 4); add('nobad', words('NO', 'BAD'), (3, 10, 3), 1, 'blink', 4); add('nobadline', words('NO', 'BAD', 'LINE'), (3, 10, 1), 1, 'blink', 4)
add('left', words('', 'LEFT'), (7, 7, 7), 2, 'open', 0); add('noedge', words('NO', 'EDGE'), (3, 7, 3), 3, 'blink', 4); add('noedgeleft', words('NO', 'EDGE', 'LEFT'), (3, 7, 1), 3, 'blink', 4)
for n in range(4): add('ring%d' % n, rings(n), (13, 3, 14) if n & 1 else (10, 4, 14), 4, 'open', 0)
for n in range(2): add('check%d' % n, [[F if (r//3+c//2+n) & 1 else E for c in range(8)] for r in range(12)], (14, 4, 14), 2, 'comb', 1, 1)
add('skull', skull(0), (13, 13, 13), 1, 'blink', 3, 1); add('scream', skull(1), (10, 10, 10), 2, 'open', 3, 7)
add('vic', words('VIC'), (13, 3, 14), 4, 'blink', 1); add('vicsid', words('VIC', 'SID'), (13, 3, 14), 4, 'blink', 1); add('viccpu', words('VIC', 'SID', 'CPU'), (13, 3, 14), 4, 'blink', 1); add('allmine', words('ALL', 'MINE'), (1, 7, 1), 2, 'open', 1)
add('out1', words('OUT'), (1, 1, 1), 3, 'blink', 2, 13); add('out2', words('', 'OUT'), (7, 7, 7), 3, 'blink', 2, 13); add('out3', words('', '', 'OUT'), (10, 10, 10), 3, 'blink', 2, 13); add('outs', words('OUT', 'OUT', 'OUT'), (1, 7, 10), 2, 'open', 2, 13)
add('kick', words('KICK'), (10, 10, 10), 2, 'blink', 2); add('acid', words('', 'ACID'), (13, 13, 13), 4, 'open', 2); add('clap', words('', '', 'CLAP'), (14, 14, 14), 1, 'comb', 2)
add('onefile', words('ONE', 'FILE'), (3, 13, 3), 1, 'comb', 2); add('onesid', words('ONE', 'SID', '8580'), (3, 13, 7), 1, 'comb', 2); add('nobyte', words('NO', 'BYTE', 'FREE'), (3, 14, 1), 5, 'blink', 1)
add('zig', [D if r & 1 else D[1:]+D[:1] for r in range(12)], (4, 6, 4), 5, 'open', 2); add('empty', [[E]*8]*12, (1, 1, 1), 5, 'open', 0); add('full', [[F]*8]*12, (6, 4, 14), 0, 'black', 0)
N = {s[0]: i for i, s in enumerate(scenes)}; assert len(N) <= 32
# O = the running order, one scene per half beat (128 entries)
O = '''no no nobad nobad nobadline nobadline nobadline nobadline | left left left left ring3 ring2 ring1 ring0 | no no noedge noedge noedgeleft noedgeleft noedgeleft noedgeleft | check0 check1 check0 check1 ring3 ring2 ring1 ring0
scream skull scream skull scream skull scream skull | scream skull scream skull scream scream skull scream | scream skull scream skull zig empty zig empty | vic vic vicsid vicsid viccpu viccpu allmine allmine
kick kick acid acid kick kick clap clap | no no nobyte nobyte nobyte nobyte check0 check1 | onefile onefile onefile onefile onesid onesid onesid onesid | ring3 ring2 ring1 ring0 ring1 ring2 full empty
out1 out1 out2 out2 out3 out3 outs outs | scream skull scream skull scream skull zig empty | out1 out2 out3 out2 out1 out2 out3 outs | outs outs full empty outs outs empty empty'''.replace('|', ' ').split(); assert len(O) == 128
print('scenes', len(N), 'cells', len(cell), 'of', len(BLOCKS)); assert len(cell) <= len(BLOCKS)
# tables: cells (sprite pointer per cell per scene), colours, shutter patterns for the idle byte,
# flash masks, bar colour tables
def t(n, v): return n+'\n'+'\n'.join(' .byte '+','.join(map(str, v[i:i+32])) for i in range(0, len(v), 32))+'\n'
pad = lambda v: (list(v)+[0]*32)[:32]; s = t('cells', sum([pad(BLOCKS[q[1][c]] for q in scenes) for c in range(104)], []))
s += t('order', [N[x] for x in O])+t('cola', pad(q[2][0] for q in scenes))+t('colb', pad(q[2][1] for q in scenes))+t('colc', pad(q[2][2] for q in scenes))+t('cold', pad(q[5] for q in scenes))
s += ' .align 256\n'+t('style', ['>bars%d' % x for x in pad(q[3] for q in scenes)])+t('styp', pad(SH[q[4]] for q in scenes))
f = range(23); s += t('shut', [255]*23+[0, 0, 0, 0x81, 0x81, 0xc3, 0xc3, 0xc3, 0xe7, 0xe7, 0xe7]+[255]*12+[0]*23+[255 ^ (0x101 >> (i % 8) & 255 | 0x80 >> (i % 8)) for i in f])
s += t('phase', [2*i for i in f])+t('shake', [x & 255 for x in [6, -5, 4, -4, 3, -2, 2, -1, 1]+[0]*14])+t('fm', [0]*3+[255]*20)+t('fo', [1]*3+[0]*20)
def bar(c): m = c+c[-2::-1]; k = [0]*46; o = (46-len(m))//2; k[o:o+len(m)] = m; return k
one = [bar([0]), bar([6]*4+[4]*3+[14]*3+[3, 3]), bar([9]*3+[2]*4+[8]*3+[10, 10]), bar([6]*3+[11]*2+[4]*4+[10, 15]), bar([9]*2+[11]*3+[5]*4+[13, 13, 7]), [c if i & 1 else 0 for i, c in enumerate(([6]*4+[14]*3+[4]*4)*5)][:46]]
for i, b in enumerate(one): s += ' .align 256\n'+t('bars%d' % i, (b*5)[:202])
s += 'POINTE = %d\n' % BLOCKS[E]; open(d+'/out.inc', 'w').write(s)
# the 16 KB of VIC bank 3 sprite data, split in three files around the screens
mem = bytearray(16384)
for k, i in cell.items(): mem[BLOCKS[i]*64:BLOCKS[i]*64+63] = k
last = max(BLOCKS[i] for i in cell.values()); open(d+'/out_lo.bin', 'wb').write(mem[:960]); open(d+'/out_mi.bin', 'wb').write(mem[1024:4032]); open(d+'/out_hi.bin', 'wb').write(mem[8192:(last+1)*64])
inv = {i: k for k, i in cell.items()}; sheet = Image.new('L', (8*200, 4*143))           # all scenes for the eye
for n, q in enumerate(scenes):
    im = Image.new('L', (192, 273))
    for c, k in enumerate(q[1]):
        for y in range(21):
            for x in range(24):
                if inv[k][y*3+x//8] >> (7-x % 8) & 1: im.putpixel((c % 8*24+x, c//8*21+y), 255)
    sheet.paste(im.resize((192, 137)), (n % 8*200+4, n//8*143+3))
sheet.save(d+'/out.png')
