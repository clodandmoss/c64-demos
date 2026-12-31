# Sim: Python wrapper around build/sim6502.so. Loads a PRG at $0801 and starts
# at 2061. frame() runs one PAL frame (19656 cycles). pic() renders a text
# screen with a given character set; this tool is shared with other pieces that
# use text mode (First Light itself shows no characters).
"""Picture of the text screen from the simulator: see.py prg pictures,pictures out.png"""
import sys, ctypes, re, numpy as np
from PIL import Image
PAL = [(0, 0, 0), (255, 255, 255), (136, 57, 50), (103, 182, 189), (139, 63, 150), (85, 160, 73), (64, 49, 141), (191, 206, 114), (139, 84, 41), (87, 66, 0), (184, 105, 98), (80, 80, 80), (120, 120, 120), (148, 224, 137), (120, 105, 196), (159, 159, 159)]
class Sim:
    def __init__(s, prg):
        c = s.c = ctypes.CDLL('./build/sim6502.so'); c.frame.argtypes = [ctypes.c_long]; c.frame.restype = ctypes.c_long; s.M = (ctypes.c_ubyte*65536).in_dll(c, 'M'); s.IO = (ctypes.c_ubyte*4096).in_dll(c, 'IO'); s.PC = ctypes.c_uint16.in_dll(c, 'PC'); s.P = ctypes.c_ubyte.in_dll(c, 'P'); s.BAD = ctypes.c_int.in_dll(c, 'BAD')
        ctypes.memset(s.M, 0, 65536); d = prg if isinstance(prg, bytes) else open(prg, 'rb').read(); s.M[1] = 0x37; s.IO[0x11] = 0x1b; ctypes.memmove(ctypes.addressof(s.M)+0x801, d[2:], len(d)-2); s.P.value = 0x24; s.PC.value = 2061
    def frame(s):
        s.c.frame(19656)
        if s.BAD.value: raise SystemExit('illegal code %02x at %04x' % (s.BAD.value, s.PC.value))
    def pic(s, ch):
        o = np.zeros((200, 320, 3), 'u1'); bg = PAL[s.IO[0x21] & 15]
        for i in range(1000): y, x = divmod(i, 40); g = np.unpackbits(ch[s.M[0x400+i]][:, None], 1); o[y*8:y*8+8, x*8:x*8+8] = np.where(g[..., None], PAL[s.IO[0x800+i] & 15], bg)
        return Image.fromarray(o)
