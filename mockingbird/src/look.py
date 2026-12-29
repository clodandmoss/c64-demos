# look.py : spectrograms of teacher and result side by side, one row a sound.
"""Teacher and pupil next to each other: look.py out.png suffix names"""
import sys, numpy as np
from PIL import Image
from teachers import spec
names = sys.argv[3:] or 'voice phone camera alarm strike blip paper chime'.split(); o = Image.new('L', (1290, 150*len(names)), 70)
for i, n in enumerate(names):
    a = np.fromfile('build/%s.f32' % n, '<f4'); b = np.fromfile('build/%s%s.f32' % (n, sys.argv[2]), '<f4')
    for j, x in enumerate((a, b)): s = np.log10(spec(np.pad(x, (0, 2048)), 2048, 240)[:, :340]+.3); s = np.clip((s+.3)/2.6, 0, 1); o.paste(Image.fromarray((s*255).astype('u1').T[::-1]).resize((min(640, s.shape[0]*2), 145)), (j*645, i*150))
o.save(sys.argv[1])
