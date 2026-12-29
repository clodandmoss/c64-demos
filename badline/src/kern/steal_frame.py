"""steal_frame.py OUT: six colour columns on the odd lines, black where the VIC stops the CPU, a text panel between"""
# Part 2 generator ("63 cycles"). Writes build/steal_frame.asm and build/steal.inc.
# SIX COLUMNS OF COLOUR without any graphics: on chosen lines the CPU writes $d021 six times,
# 6 cycles apart = 48 pixels each. The colours are the immediate operands of the lda instructions:
# they are patched once a frame by the work items below (self modifying code).
import sys
from weave import *
d = sys.argv[1]; f = Frame(16, 'steal.asm'); ROW0 = 51; TOP, BOT = range(0, 9), range(16, 25)
for r in range(25): f.badline(ROW0+8*r)
samples(f, 14); cells = []
# rows 0-8 grow upward from the text panel, rows 16-24 downward. 3 lines per character row,
# none of them a badline.
for z, rows in ((0, TOP), (1, BOT)):
    lines = [ROW0+8*r+k for r in rows for k in (2, 4, 6)]
    for n, l in enumerate(lines):
        i = len(lines)-1-n if z == 0 else n             # distance from the panel
        f.at(l, 13, '\n'.join('c%d_%d_%d lda #0\n sta $d021' % (z, i, k) for k in range(6))+'\n lda #0\n sta $d021', 42); cells += [(z, i, k) for k in range(6)]
# white flash lines above and below the panel on the beat
for l in (122, 176): f.at(l, 50, ' lda tcol\n sta $d020\n sta $d021', 12)
for l in (124, 178): f.at(l, 50, ' lda #0\n sta $d020\n sta $d021', 10)
player(f)
# heights of columns 0 (kick) and 1 (bass) come from envelope tables over the beat
f.work(' ldx fib\n lda kt,x\n sta hh\n lda rt,x\n sta hh+1\n lda neon,x\n sta tcol', 3+4+3+4+3+4+4)
# NOTE: sng+2 is stream 1 = acid frequency LOW byte, not the filter cutoff (sng+8)
f.work(' ldy pos\n lda (sng+2),y\n lsr a\n lsr a\n lsr a\n sta hh+2', 3+5+6+3)
# NOTE: sng+16 is stream 8 = voice 3 attack/decay, not the acid pitch (sng+4)
f.work(' ldy pos\n lda (sng+16),y\n tax\n lda pitch,x\n sta hh+3', 3+5+2+4+3)
# NOTE: sng+8 is stream 4 = filter cutoff. The arp/hat tables test gate and waveform
# bits, so the voice 3 control stream (sng+14) looks intended. Columns 5 and 6 light from cutoff bits.
f.work(' ldy pos\n lda (sng+8),y\n and #$c1\n tax\n lda arp,x\n ldx hh+4\n ora down,x\n tax\n lda clip,x\n sta hh+4', 3+5+2+2+4+3+4+2+4+3)
f.work(' ldy pos\n lda (sng+8),y\n and #$81\n tax\n lda hat,x\n ldx hh+5\n ora down,x\n tax\n lda clip,x\n sta hh+5', 3+5+2+2+4+3+4+2+4+3)
# patch every column colour: colour = ramp[height - distance from the panel]
for z, i, k in cells: f.work(' ldx hh+%d\n lda %s+32-%d,x\n sta c%d_%d_%d+1' % (k, ('ramp', 'ramq')[z], i, z, i, k), 11)
# text panel: one row of 40 characters is copied per frame in the first frames of a bar
# text: one row a frame in the first frames of a bar
f.work(' ldx pos\n lda trow,x\n ldx bar\n clc\n adc tmsg,x\n tay\n lda txlo,y\n sta tp\n lda txhi,y\n sta tp+1', 3+4+3+2+4+2+4+3+4+3)
f.work(' ldx pos\n ldy trow,x\n lda sclo,y\n sta tg\n lda schi,y\n sta tg+1', 3+4+4+3+4+3)
for i in range(40): f.work(' ldy #%d\n lda (tp),y\n sta (tg),y' % i, 13)
open(d+'/steal_frame.asm', 'w').write(f.emit('frame'))
# tables: colour ramps (index = height - distance, offset 32), envelopes, pitch, the four texts
t = lambda n, v: n+'\n'+'\n'.join(' .byte '+','.join(map(str, v[i:i+32])) for i in range(0, len(v), 32))+'\n'
N = 27
up = [1, 1, 7, 13, 13, 3, 3, 3, 14, 14, 14, 4, 4, 4, 4, 6, 6, 6]; dn = [15, 14, 14, 14, 4, 4, 4, 6, 6, 6, 6, 11, 11, 11, 11]
def ramp(c): return [0 if v <= 0 else c[min(v-1, len(c)-1)] for v in range(-32, 96)]
kt = [27, 27, 25, 22, 19, 16, 13, 11, 9, 7, 6, 5, 4, 3, 3, 2, 2, 1, 1, 1, 1, 1, 1]; rt = [0, 0, 1, 2, 4, 7, 10, 13, 15, 16, 17, 17, 16, 16, 15, 14, 12, 11, 9, 8, 6, 4, 2]
arp = [0]*256; hat = [0]*256
for i in range(256):
    if i & 0x40 and i & 1: arp[i] = 24
    if i & 0x80 and i & 1: hat[i] = 26
M = [['there are 63 cycles in a line.', '', 'every eighth line', '', 'the vic takes 40 of them.'], ['the black lines you see', '', 'are not drawn. they are missing.', '', 'nobody ran there.'],
 ['the drums run in the gaps:', '', '29 cycles on every second line,', '', '8 bits, one voice.'], ['there is a place without badlines.', '', 'they call it', '', 'the border.']]
def code(c): return ord(c)-96 if 'a' <= c <= 'z' else ord(c)
rows = []
for m in M:
    for r in m: rows.append([code(c) for c in r.center(40)])
W = t('kt', kt)+t('rt', rt)+t('neon', [1, 1, 7, 13, 3, 3, 3, 14, 14, 4, 4, 4, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6])+t('trow', [min(4, i) for i in range(92)])
W += ' .align 256\n'+t('ramp', ramp(up))+t('ramq', ramp(dn))+t('pitch', [min(26, max(0, int(9*((i+.5)/9 if i < 9 else 1+(i-9)/16)))) for i in range(128)]+[26]*128)+t('arp', arp)+t('hat', hat)
W += t('down', [max(0, i-2) for i in range(32)])+t('clip', [min(27, i) for i in range(32)])+t('tmsg', [0 if b < 22 or b > 29 else (b-22)//2*5 for b in range(64)])
W += 'txlo .byte '+','.join('<(txt+%d)' % (256*(i//6)+40*(i%6)) for i in range(20))+'\ntxhi .byte '+','.join('>(txt+%d)' % (256*(i//6)+40*(i%6)) for i in range(20))+'\n'
W += 'sclo .byte '+','.join('<($cc00+%d)' % (40*(10+i)) for i in range(5))+'\nschi .byte '+','.join('>($cc00+%d)' % (40*(10+i)) for i in range(5))+'\n'+' .align 256\n'+t('txt', sum([r+([32]*16 if i % 6 == 5 else []) for i, r in enumerate(rows)], []))
open(d+'/steal.inc', 'w').write(W)
