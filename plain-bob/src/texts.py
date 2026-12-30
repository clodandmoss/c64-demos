# The captions with the row at which each appears. Writes build/texts.inc: lines of 24
# characters, centred; identical captions are stored once.

"""Texts by row: build/texts.inc. Two lines of 24"""
T = [(1, 'a peal of 120 changes|for the commodore 64'), (4, 'five bells take turns.|the big one says when.'), (6, "look to."), (7, "treble's going."), (8, "she's gone."), (10, ''), (14, 'go plain bob.'),
 (17, 'neighbours swap places.|nobody may jump.'), (22, 'every row is new.'), (27, 'none may come twice.'), (32, 'no paper in the tower.|you ring it by heart.'), (38, ''), (53, 'bob!'), (56, ''),
 (57, 'all 120 orders|are the corners of this.'), (63, 'it has four dimensions.|your screen has two.'), (69, 'ten rows make one ring.'), (75, 'twelve such rings|hold every corner.'), (82, 'we pass them all,|each one once.'), (88, ''), (93, 'bob!'), (96, ''),
 (97, 'twelve rings of ten.|twelve petals. a clock.'), (103, 'you know this tune.'), (108, 'it takes five notes.'), (113, 'they are the five bells.'), (118, 'it was in there|all along.'), (124, ''), (128, 'one more petal.'), (133, 'bob!'), (136, "that's all."),
 (139, ''), (141, 'for auld lang syne'), (149, 'ring out the old,|ring in the new.'), (156, 'stand.'), (160, 'plain bob|claude 2026')]
# screen code in the lower case character set: a..z = 1..26, others as ASCII
sc = lambda c: ord(c) - 96 if 'a' <= c <= 'z' else ord(c)
b = [];
for r, t in T:
    l = (t.split('|') + ['', ''])[:2]; assert max(map(len, l)) <= 24, t
    if len(t.split('|')) == 1: l = [l[0], '']
    for x in l: b += [sc(c) for c in x.center(24)]
u = []; ix = []
for i in range(0, len(b), 48):
    k = b[i:i + 48]
    if k not in u: u.append(k)
    ix.append(u.index(k))
with open('build/texts.inc', 'w') as f:
    f.write('NTX = %d\ntxrow .byte %s,255\ntxnum .byte %s\n' % (len(T), ','.join(str(r) for r, _ in T), ','.join(map(str, ix))))
    f.write('txlo .byte %s\ntxhi .byte %s\n' % (','.join('<tx%d' % i for i in range(len(u))), ','.join('>tx%d' % i for i in range(len(u)))))
    for i, k in enumerate(u): f.write('tx%d .byte %s\n' % (i, ','.join(map(str, k))))
print(len(T), 'texts', len(u) * 48, 'bytes')
