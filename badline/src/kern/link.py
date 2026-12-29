"""link.py OUT: core, boot, first part in place, the other parts packed into the holes, one program from $0801"""
# THE LINKER. Order: assemble core (dummy addresses) -> core.inc -> boot and parts -> check that
# indexed tables do not cross pages -> pack parts 2-4 into $8000-$a3ff (overflow of the last one to
# RAM under I/O at $d100) -> assemble core again with the real addresses -> overlay everything into
# one memory image and write all.prg (load address $0801).
import sys, os, re, subprocess
B = sys.argv[1]; BOOT = 0xa400; STORE = [(0x8000, 0xa400)]
PARTS = ['city']+[p for p in ('steal', 'ice', 'out') if os.path.exists(p+'.asm')]
def tass(src, out, *a): subprocess.check_call(['64tass', '-q', '-a', '-C', '-Wno-portable', *a, '-o', out, src])
# 64tass --nonlinear output: records of (length, address, data), ended by length 0
def segs(f):
    b = open(f, 'rb').read(); i = 0; o = []
    while True:
        n = b[i] | b[i+1] << 8
        if not n: return o
        o.append((b[i+2] | b[i+3] << 8, b[i+4:i+4+n])); i += 4+n
AT = int(os.environ.get('AT', 0))
def core(pk): tass('core.asm', B+'/core.seg', '--nonlinear', '-l', B+'/core.lbl', '-L', B+'/core.lst', '-D', 'BOOT=%d' % BOOT, '-D', 'AT=%d' % AT, *sum([['-D', 'PACK%d=%d' % (i+1, pk[i])] for i in range(4)], []))
core([0]*4)
# the labels other sources need from the core
keep = 'partend goon music play next carry nbar beatpos poszero barend seq'.split()
open(B+'/core.inc', 'w').write('BOOTAT = %d\n' % BOOT+''.join(l+'\n' for l in open(B+'/core.lbl').read().split('\n') if l.split('=')[0].strip() in keep))
tass('boot.asm', B+'/boot.seg', '--nonlinear', '-L', B+'/boot.lst', '-l', B+'/boot.lbl')
for p in PARTS: tass(p+'.asm', B+'/%s.seg' % p, '--nonlinear', '-L', B+'/%s.lst' % p, '-l', B+'/%s.lbl' % p)
# a table read with lda table,x that crosses a page costs 1 extra cycle and would shift the whole
# frame: warn about it
def tables(p):
    """Tables of a part and of the core: label, start, length up to the next label. Read with an index, so no page border inside"""
    lab = {}
    for f in ('core', p):
        for x in open(B+'/%s.lbl' % f):
            k = re.match(r'(\w+)\s*=\s*(\S+)', x)
            if k and re.fullmatch(r'\$[0-9a-f]+|\d+', k[2]): lab[k[1]] = int(k[2][1:], 16) if k[2][0] == '$' else int(k[2])
    used = set(re.findall(r'lda (\w+)[+\-\d]*,[xy]', open(B+'/%s.asm' % {'city': 'frame'}.get(p, p+'_frame')).read())) & set(lab); a = sorted(set(lab.values()))
    for n in sorted(used-{'seq'}):
        e = min([x for x in a if x > lab[n]]+[lab[n]+256]); e = min(e, lab[n]+256, *[q+len(y) for q, y in segs(B+'/%s.seg' % p)+segs(B+'/core.seg') if q <= lab[n] < q+len(y)])
        if lab[n] >> 8 != e-1 >> 8: print('WARNING', p, n, 'crosses a page: $%04x-$%04x' % (lab[n], e-1))
for p in PARTS: tables(p)
# each part: pack every segment; segments that do not fit go to the 'under' list
pk = [0]*4; put = []; free = list(STORE); UNDER = (0xd100, 0xe000, 0x81)     # below the chips, and the page it is copied to
for i, p in enumerate(PARTS[1:], 1):
    o = []
    for a, d in segs(B+'/%s.seg' % p):
        open(B+'/t.raw', 'wb').write(d); subprocess.check_call([B+'/pack', B+'/t.raw', B+'/t.pak'], stdout=subprocess.DEVNULL); o.append(bytes([a & 255, a >> 8])+open(B+'/t.pak', 'rb').read())
    a, b = free[0]; u = []
    while sum(map(len, o))+2 > b-a: u.append(o.pop(0))                      # what does not fit goes below the chips
    q = b''.join(o)+(bytes([UNDER[2], 0]) if u else b'\0\0'); free[0] = (a+len(q), b); pk[i] = a; put.append((a, q))
    if u:
        assert p == 'out'; w = b''.join(u)+b'\0\0'; assert len(w) <= UNDER[1]-UNDER[0], len(w); put.append((UNDER[0], w)); print('%-6s %6d bytes at $%04x' % (p, len(w), UNDER[0]))
    print('%-6s %6d bytes packed at $%04x' % (p, len(q), a))
core(pk); m = {}
# lay(): place segments in the image, abort on any overlap
def lay(name, l):
    for a, d in l:
        for i, x in enumerate(d):
            if a+i in m: raise SystemExit('%s overwrites $%04x' % (name, a+i))
            m[a+i] = x
lay('core', segs(B+'/core.seg')); lay('boot', segs(B+'/boot.seg')); lay('music', [(0x4000, open(B+'/pages.bin', 'rb').read())]); lay('city', segs(B+'/city.seg'))
for a, o in put: lay('pack', [(a, o)])
e = max(m); open(B+'/all.prg', 'wb').write(b'\x01\x08'+bytes(m.get(a, 0) for a in range(0x801, e+1))); print('all: $0801-$%04x, used %d bytes, store left %d' % (e, len(m), sum(b-a for a, b in free)))
