"""out_frame.py OUT: no border anywhere. 8 wide sprites x 13 rows, no badline at all, the side border opened in every line, samples as always.
Even lines: border back, sample, next bar colour, border trick. Odd lines: colour, border back, 30 cycles for the rest"""
# Part 4 generator. Writes build/out_frame.asm. 312 lines, no badline, 104 X-expanded sprites (13 rows
# of 8, 48 pixels each = 384 pixels), all four borders open.
import sys
from weave import *
d = sys.argv[1]; f = Frame(16, 'out.asm'); Y0 = 17; Y = [Y0+21*k for k in range(14)]
# all 8 sprites are on in all these lines: CPU stopped from cycle 55 to 73 (= cycle 10 of the next line)
for l in range(Y0, Y[13]): f.dma.setdefault(l, []).append((55, 73))
def trick(l):
    """asl reads until cycle 54 and writes in 55 and 56: the sprites stop reads only, so the VIC never meets its right border.
    $c8 becomes $90 (38 columns, scroll still 0) and lsr brings the 40 columns back. dec and inc would move the picture by 7 dots"""
    # SIDE BORDER: asl $d016 is read-modify-write. It starts at cycle 51, its reads are done by cycle 54;
    # the two write cycles 55/56 happen although BA is low (only reads stop). The new value arrives exactly
    # when the VIC tests for the right border. That is why the event is entered as 4 cycles only.
    if l in f.dma: f.ev.append((((l-16) % LINES)*CYC+50, ' asl $d016', 4))
    else: f.at(l, 51, ' asl $d016', 6)
samples(f, 17); even = [y for y in Y[1:13] if not y & 1]
# one asl and one lsr on EVERY line
for l in range(16, Y[13]): trick(l); f.at(l+1, 15 if l+1 & 1 else 11, ' lsr $d016', 6)
# even lines: background colour of the bar from (barp),y; some lines also switch $d018 to the
# second set of sprite pointers. 'sta $d018-n,y' is a 5 cycle way to write $d018.
for l in range(16, 289, 2):
    if l in even:                                       # pointers of the other screen: A is 1 after the sample, so screen $c000. The colour waits in X
        f.at(l, 46, ' sta $d018-%d,y' % ((l-16)//2), 5); f.at(l-1, 42, ' ldy #%d\n lda (barp),y\n tax' % ((l-16)//2), 9); f.at(l+1, 11, ' stx $d021', 4)
    else: f.at(l, 46, ' lda (barp),y', 5); f.at(l+1, 11, ' sta $d021', 4)
# DEN is off in line $30, so the VIC never starts a badline; the screen is switched on after that
f.at(49, 39, ' lda #$1b\n sta $d011', 6)                # screen on after line 48: no badline in the whole frame
f.at(249, 39, ' lda #$13\n sta $d011', 6); f.at(259, 21, ' lda #$0b\n sta $d011', 6)
# sprite pointers of one row from the scene's cell list
def ptr(k, n, m):                                       # rows 1, 3, 5 ... on screen $c000, the others on $cc00
    return '\n'.join(' lda cells+%d,y\n sta $%04x' % (32*(8*k+i), (0xc3f8 if k & 1 else 0xcff8)+i) for i in range(n, m))
# sprite colours
def col(c, n, m): return ' lda '+c+'\n'+'\n'.join(' sta $%04x' % (0xd027+i) for i in range(n, m))
# multiplexer: new Y, pointers and colours for the next row while the current one is displayed
for k in range(13):                                     # while row k is shown, get row k+1 ready
    o = [l for l in range(Y[k]+1, Y[k+1]) if l & 1]; n = (k+1) % 13; y = Y[n] & 255
    f.at(o[0], 21, ' lda #%d\n' % y+'\n'.join(' sta $%04x' % (0xd001+2*i) for i in range(4)), 18); f.at(o[1], 21, ' lda #%d\n' % y+'\n'.join(' sta $%04x' % (0xd001+2*i) for i in range(4, 8)), 18)
    if n:
        for q, (a, b) in enumerate(((0, 3), (3, 6), (6, 8))): f.at(o[2+q], 21, ' ldy sc\n'+ptr(n, a, b), 3+8*(b-a))
        if Y[n] & 1: f.at(Y[n], 21, ' lda #$31\n sta $d018', 6)
        if n % 4 == 0:
            e = [l for l in o if l < Y[n]][-2:]; f.at(e[0], 21, col('c%d' % (n//4+1), 0, 4), 19); f.at(e[1], 21, col('c%d' % (n//4+1), 4, 8), 19)
# line 291-307 (below the picture): choose the scene (bar*8 + half beat), colours, bar style,
# idle pattern ($ffff), sprite pointers of row 0, sprite X with shake
f.at(291, 1, ' lda bar\n asl a\n asl a\n asl a\n clc\n ldx pos\n adc half,x\n tax\n lda order,x\n sta sc', 27)
f.at(291, 30, ' ldy sc\n lda style,y\n sta barp+1\n ldx fib\n lda phase,x\n sta barp', 20)
f.at(293, 1, ' ldy sc\n ldx fib\n'+'\n'.join(' lda col%s,y\n and fm,x\n ora fo,x\n sta c%d' % (c, i+1) for i, c in enumerate('abc')), 51)
f.at(295, 1, ' ldy sc\n lda cold,y\n sta c4\n lda styp,y\n clc\n adc fib\n tax\n lda shut,x\n sta $ffff', 10+19)
f.at(297, 1, ' lda #$31\n sta $d018\n'+col('c1', 0, 8), 41); f.at(299, 1, ' ldy sc\n'+ptr(0, 0, 7), 59); f.at(301, 1, ' ldy sc\n'+ptr(0, 7, 8), 11)
# X positions; sprite 0 = 496 starts left of the screen edge (in the left border)
X = [496, 40, 88, 136, 184, 232, 280, 328]
for l, a, b in ((303, 0, 4), (305, 4, 8)): f.at(l, 1, ' ldx fib\n'+'\n'.join(' lda shake,x\n clc\n adc #%d\n sta $%04x' % (X[i] & 255, 0xd000+2*i) for i in range(a, b)), 51)
player(f)
open(d+'/out_frame.asm', 'w').write(f.emit('frame'))
