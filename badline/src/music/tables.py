"""tables.py OUT: position tables of the player"""
# Player tables for core.asm / woven frames: next position, carry at bar end, bar wrap to the loop,
# frame in beat, and which bars end a part (BREAKS).
import sys, re, os
m = open(os.path.join(os.path.dirname(sys.argv[1]), 'music.inc')).read(); B = int(re.search(r'BARS = (\d+)', m)[1]); K = list(map(int, re.search(r'breaks ([\d ]+) loop', m)[1].split())); L = int(re.search(r'loop (\d+)', m)[1])
def tab(n, v): return n+'\n'+'\n'.join(' .byte '+','.join(map(str, v[i:i+24])) for i in range(0, len(v), 24))+'\n'
open(sys.argv[1], 'w').write(' .align 256\n'+tab('next', [(i+1) % 92 for i in range(92)])+tab('carry', [0]*91+[1])+tab('nbar', [i if i < B else L for i in range(B+1)])+' .align 256\n'+tab('beatpos', [i % 23 for i in range(92)])+tab('poszero', [1]+[0]*91)+tab('barend', [int(i in K) for i in range(B)]))
