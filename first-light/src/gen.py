# Run by mk.sh before assembling. Writes into build/:
#   ladder.bin  6 tables of 1536 bytes for sound.asm
#   speed.bin   speed of the rise, 384 bytes
#   size.inc    H (lines of sky) and RISE (frames)
#   look.inc    colour ramp, waves, gradient and gap tables for main.asm
#   sun.bin     8 sprites forming the sun
"""Tables for First Light: the ladder of the endless rise, the speed of the rise, the sky, the sun"""
import numpy as np, math
# CLK = PAL CPU clock. N = 1536 steps = 48 half tones x 32.
CLK = 985248; N = 1536                                  # 48 half tones, 32 steps each
p = np.arange(N)/32; hz = 65.406*2**(p/12)  # 65.406 Hz = C2, the bottom of the ladder
# f = SID frequency words. w = pulse width per step: a bell shaped curve from 0
# (silent) to 2048 (square, loudest) and back to 0.
f = np.round(hz*16777216/CLK).astype(int); w = np.round(2048*np.sin(np.pi*p/48)**1.6).astype(int)      # a thin pulse is a soft one: loudness without the envelope
# fm: frequency in Hz to OPL (fnum low, key on | block | fnum high). 49716 Hz is
# the OPL sample rate.
def fm(h):
    b = 0
    while h*2**(20-b)/49716 > 1023: b += 1
    n = round(h*2**(20-b)/49716); return n & 255, 0x20 | b << 2 | n >> 8
q = np.array([fm(min(6000, 8*h)) for h in hz])          # bells sound three octaves above, or one  # FM plays 3 octaves above the ladder, at most 6 kHz
# Speed per 16 frames: rises from 0.8 to 1.3 (arbitrary units), then drops to 0
# in the last 9 percent. It is scaled so the total is exactly 5 octaves (in 1/256
# step), and rounded so that no rounding error builds up.
SPEED = 384; T = 16*SPEED; x = np.linspace(0, 1, SPEED); v = .8+.5*x; v *= np.clip((1-x)/.09, 0, 1)**.7; v[-1] = 0      # faster and faster, then it slows down and stands
want = 5*384*256/16; s = np.floor(np.cumsum(v)/v.sum()*want+.5); s = np.diff(np.r_[0, s]).astype(int); assert s.sum() == want and s.max() < 256 and s.min() >= 0, (s.sum(), s.max())
# ladder.bin: the six tables one after another, each 1536 bytes (6 pages).
pages = [f & 255, f >> 8, w & 255, w >> 8, q[:, 0], q[:, 1]]
open('build/ladder.bin', 'wb').write(b''.join(np.pad(a, (0, 0)).astype('u1').tobytes() for a in pages)); open('build/speed.bin', 'wb').write(s.astype('u1').tobytes())
# Sky: brightness per line (grad), dithered by adding half a colour step on odd
# lines; moving light bands (band); 16 colour ramp stretched to 256 entries;
# darker colour per colour (for the water); ripple offsets; sun colour per sun
# line; duty = extra gap width lower in the sun; stripe = the sinking gap pattern.
# sky: 140 lines, brighter to the horizon, every second line half a step further
H = 140; STEP = 16
RAMP = [0, 0, 6, 6, 11, 4, 4, 8, 8, 10, 10, 15, 7, 7, 1, 1]
g = 102*(np.arange(H)/(H-1))**1.7; g = g+(np.arange(H) % 2)*STEP
band = np.array([11*(1+math.sin(2*math.pi*i/32))*(.6+.4*math.sin(2*math.pi*i/64)) for i in range(64)])
ramp = [RAMP[min(15, i//STEP)] for i in range(256)]
DARK = {0: 0, 6: 0, 11: 6, 4: 6, 8: 4, 10: 4, 15: 14, 7: 10, 1: 15, 2: 9}; dark = [DARK.get(i, i) for i in range(16)]
rip = [int(5*math.sin(2*math.pi*i/16)+4*math.sin(2*math.pi*i/64*5+1)+9) for i in range(64)]     # 0..18
sc = np.arange(84)/83*5+(np.arange(84) % 2)*.5; SUN = [1, 7, 7, 7, 8, 8, 2]; suncol = [SUN[min(6, int(a))] for a in sc]
duty = [max(0, int((i-16)/84*15)) for i in range(84)]
st = [31-i % 16 for i in range(256)]
# Format a list as a label plus .byte lines.
b = lambda n, l: '%s\n%s\n' % (n, '\n'.join('        .byte '+','.join(str(int(z)) for z in l[i:i+32]) for i in range(0, len(l), 32)))
o = 'H = %d\nRISE = %d\n' % (H, T)
open('build/size.inc', 'w').write(o)
# look.inc starts with 256 zeros: heaven reads there when the sky is dimmed.
# band and rip are repeated 5 times so an index never needs wrapping.
open('build/look.inc', 'w').write('        .fill 256,0\n'+b('ramp', ramp)+'        .align 256\n'+b('band', list(np.round(band).astype(int))*5)+'        .align 256\n'+b('rip', rip*5)+'        .align 256\n'+b('grad', list(np.round(g).astype(int)))+b('dark', dark)+b('suncol', suncol)+b('duty', duty)+'        .align 256\n'+b('stripe', st))
# The sun: a circle on 48 x 42 multicolour pixels = 4 x 2 sprites of 12 x 21.
# Only pixel pair %01 is set, which shows the shared colour $d025.
# the sun: 48 x 42 wide points, eight sprites
S = bytearray(512); R = 20.8
for y in range(42):
    for x_ in range(48):
        if ((x_-23.5)**2+(y-20.5)**2) < R*R*1.0+4:
            n = (y//21)*4+x_//12; X = x_ % 12; S[n*64+(y % 21)*3+X//4] |= 1 << (6-2*(X % 4))
open('build/sun.bin', 'wb').write(S)
