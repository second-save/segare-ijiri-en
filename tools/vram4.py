"""Render a VRAM rectangle as 4bpp grayscale (each 16-bit word = 4 pixels). Usage: vram4.py VRAM.bin X Y W H OUT.png [ZOOM]
X and W are in VRAM 16-bit units."""
import sys
from PIL import Image
v = open(sys.argv[1], 'rb').read()
x0, y0, w, h = map(int, sys.argv[2:6])
im = Image.new('L', (w * 4, h))
px = im.load()
for y in range(h):
    for x in range(w):
        c = v[(y0 + y) * 2048 + (x0 + x) * 2] | v[(y0 + y) * 2048 + (x0 + x) * 2 + 1] << 8
        for k in range(4):
            px[x * 4 + k, y] = (c >> (4 * k) & 15) * 17
z = int(sys.argv[7]) if len(sys.argv) > 7 else 1
im.resize((w * 4 * z, h * z), Image.NEAREST).save(sys.argv[6])
