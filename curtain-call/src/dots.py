# dots.py : finds single off-colour pixels at the left border of a VICE
# screenshot (colour writes landing in the visible line).
"""Lonely pixels in the first two columns of a VICE picture: colour changes in the open. dots.py png ..."""
import sys
from PIL import Image
for fn in sys.argv[1:]:
    p = Image.open(fn).convert('RGB').load(); print(fn, [(x, y, p[x, y]) for y in range(36, 236) for x in range(32, 60) if p[x, y] != p[x+1, y] and p[x, y] != p[x, y-1] and p[x, y] != p[x, y+1] and p[x, y] != p[x-1, y]][:9])
